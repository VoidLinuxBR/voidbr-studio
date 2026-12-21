#!/usr/bin/env python3
"""VoidBR Studio • grava uma cena de terminal sozinho, a partir de um roteiro de comandos.

Abre um bash (local ou na VM, por SSH), digita os comandos da cena com ritmo de
pessoa, espera cada um terminar de verdade, grava tudo em .cast (asciinema v2) e
renderiza o vídeo no visual do Studio com o scripts/terminal_cast.py.

    .venv/bin/python scripts/gravar_cena.py projetos/pkgmake/cenas/cena06.txt --ssh voidbr@192.168.0.50
    .venv/bin/python scripts/gravar_cena.py projetos/pkgmake/cenas/cena06.txt --simular

Arquivo de cena (uma instrução por linha):
    # comentário                linha ignorada
    $ comando                   digita, aperta Enter e espera o prompt voltar
    > comando                   digita e aperta Enter sem esperar (nano, less...)
    ? comando                   digita e NÃO executa (mostra e cancela, sem aparecer ^C)
    colar  …  fim               cola o bloco de linhas entre "colar" e "fim" e aperta Enter
    mostrar  …  fim             mostra cada linha do bloco como comando, sem executar, sem digitar letra a letra
    depois                      o que vem a seguir só aparece quando a fala atual terminar
    preparar  …  fim            comandos rodados ANTES de gravar (não aparecem no vídeo)
    teclas Down PageDown Ctrl+X "texto"   aperta teclas (nomes ou texto entre aspas; Backspace*7 repete)
    narra N0603 [core]         a fala N0603 do Core começa aqui (o vídeo espera a fala anterior acabar);
                                com "core", ele aparece no canto inferior esquerdo enquanto fala
                                (na primeira fala de cada cena ele já aparece sozinho)
    cyber C0601 [esquerda]       o Cyber entra aqui com a fala C0601 (canto inferior direito, ou esquerdo)
    responder "regex" teclas…   responde sozinho quando a saída terminar com esse padrão
                                (perguntas de sim/não, como [S/n] ou "Ativar? [s/N]:", são respondidas com sim)
    aguardar                    espera o prompt voltar (por exemplo, depois de sair do nano)
    pausa 2                     espera 2 segundos com a tela parada
    limpar                      limpa a tela (Ctrl+L)
    tempo 1800                  tempo máximo de espera dos próximos comandos (padrão 900 s)
    encurtar 12                 no vídeo, a saída de cada comando seguinte dura no máximo 12 s
                                (padrão do renderizador: 8 s; "encurtar 0" desliga)

Para SSH, use chave (sem senha) e, na VM, sudo sem senha para o usuário da gravação.
"""
import argparse, json, os, pty, random, re, select, shlex, signal, struct, subprocess as sp, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]   # pasta do projeto, com qualquer nome
MARCA = '\x1b]777;voidbr\x07'                     # invisível; avisa que o prompt voltou
TECLAS = {
    'Enter': '\r', 'Tab': '\t', 'Esc': '\x1b', 'Backspace': '\x7f', 'Espaco': ' ',
    'Up': '\x1b[A', 'Down': '\x1b[B', 'Right': '\x1b[C', 'Left': '\x1b[D',
    'Home': '\x1b[H', 'End': '\x1b[F', 'PageUp': '\x1b[5~', 'PageDown': '\x1b[6~', 'Delete': '\x1b[3~',
}


def ler_cena(path):
    acoes, bloco, linhas = None, [], path.read_text(encoding='utf-8').splitlines()
    acoes = []
    for n, l in enumerate(linhas, 1):
        if bloco and bloco[0] in ('colar', 'preparar', 'mostrar'):
            if l.strip() == 'fim':
                acoes.append((bloco[0], '\n'.join(bloco[1:]), n)); bloco = []
            else:
                bloco.append(l)
            continue
        s = l.strip()
        if not s or s.startswith('#'):
            continue
        if s in ('colar', 'preparar', 'mostrar'):
            bloco = [s]; continue
        if s[:2] in ('$ ', '> ', '? '):
            acoes.append((s[0], s[2:], n)); continue
        cmd, _, arg = s.partition(' ')
        if cmd == 'teclas':
            acoes.append(('teclas', shlex.split(arg), n))
        elif cmd in ('pausa', 'tempo', 'encurtar'):
            acoes.append((cmd, float(arg), n))
        elif cmd in ('narra', 'cyber'):
            partes = arg.split()
            extra = ('direita', 'esquerda') if cmd == 'cyber' else ('core',)
            if not partes or not re.fullmatch(r'[DNC]\d{4}', partes[0]) or len(partes) > 2 or (len(partes) == 2 and partes[1] not in extra):
                sys.exit(f'{path.name}, linha {n}: use "{cmd} N0603" [{"|".join(extra)}]')
            acoes.append((cmd, ':'.join(partes), n))
        elif cmd == 'responder':
            partes = shlex.split(arg)
            if len(partes) < 2:
                sys.exit(f'{path.name}, linha {n}: use responder "padrão" Tecla…')
            acoes.append((cmd, (re.compile(partes[0]), partes[1:]), n))
        elif cmd in ('aguardar', 'limpar', 'depois') and not arg:
            acoes.append((cmd, None, n))
        else:
            sys.exit(f'{path.name}, linha {n}: instrução desconhecida: {s}')
    if bloco:
        sys.exit(f'{path.name}: faltou "fim" no bloco "{bloco[0]}"')
    return acoes


def tecla(nome):
    if nome in TECLAS:
        return TECLAS[nome]
    m = re.fullmatch(r'Ctrl\+([A-Za-z@\[\\\]^_])', nome)
    if m:
        return chr(ord(m.group(1).upper()) & 31)
    if nome.startswith('F') and nome[1:].isdigit():
        return {1: '\x1bOP', 2: '\x1bOQ', 3: '\x1bOR', 4: '\x1bOS'}.get(int(nome[1:]), '')
    return None   # texto comum: digitado letra a letra


class Sessao:
    def __init__(self, cmd, cols, rows, cwd):
        self.pid, self.fd = pty.fork()
        if self.pid == 0:
            os.environ['TERM'] = 'xterm-256color'
            os.environ.pop('PROMPT_COMMAND', None)
            os.chdir(cwd)
            os.execvp(cmd[0], cmd)
        import fcntl, termios
        fcntl.ioctl(self.fd, termios.TIOCSWINSZ, struct.pack('HHHH', rows, cols, 0, 0))
        self.eventos, self.t0, self.gravando, self.resto, self.prompts = [], 0.0, False, '', 0
        self.cauda = ''                                   # fim da saída, sem cores, para as respostas
        # perguntas de sim/não: [Y/n] e [S/n] (sim é o padrão) → Enter; [s/N] e [y/N] → "s"/"y" + Enter
        self.respostas = [(re.compile(r'[\[(]([YySs])/[Nn][\])][:?]?\s*$'), None)]

    def ler(self, ate):
        """Lê a saída até o instante 'ate'. Remove a marca do prompt e conta quantos prompts vieram."""
        while True:
            falta = ate - time.monotonic()
            if falta <= 0:
                return
            r, _, _ = select.select([self.fd], [], [], falta)
            if not r:
                return
            try:
                dado = os.read(self.fd, 65536).decode('utf-8', errors='replace')
            except OSError:
                raise RuntimeError('O terminal fechou antes do fim da cena.')
            texto = self.resto + dado
            self.prompts += texto.count(MARCA)
            texto = texto.replace(MARCA, '')
            # guarda um pedaço que pode ser o começo da marca, para não cortá-la ao meio
            self.resto = ''
            for k in range(len(MARCA) - 1, 0, -1):
                if texto.endswith(MARCA[:k]):
                    self.resto, texto = texto[-k:], texto[:-k]; break
            if self.gravando and texto:
                self.eventos.append([round(time.monotonic() - self.t0, 4), 'o', texto])
            self.cauda = (self.cauda + re.sub(r'\x1b\[[0-9;?]*[A-Za-z]|\x1b\][^\x07]*\x07', '', texto))[-400:]

    def esperar_prompt(self, marco, limite):
        """Espera aparecer um prompt depois do momento 'marco' (contagem de prompts antes do comando)."""
        fim = time.monotonic() + limite
        while self.prompts <= marco:
            if time.monotonic() > fim:
                raise RuntimeError(f'O comando não terminou em {limite:.0f} s (use "tempo" na cena para aumentar).')
            self.ler(min(fim, time.monotonic() + 0.2))
            for padrao, teclas in self.respostas:
                if self.prompts <= marco and padrao.search(self.cauda):
                    self.ler(time.monotonic() + 0.8)          # deixa a pergunta aparecer na tela
                    achou = padrao.search(self.cauda)
                    if achou:
                        self.cauda = ''
                        if teclas is None:    # resposta padrão: sim
                            letra = achou.group(1)
                            teclas = ['Enter'] if letra.isupper() else [letra, 'Enter']
                        self.apertar(teclas)

    def apertar(self, teclas):
        for t in teclas:
            nome, _, vezes = t.rpartition('*') if re.search(r'\*\d+$', t) else (t, '', '1')
            for _ in range(int(vezes)):
                k = tecla(nome)
                if k is None:
                    self.digitar(nome)
                else:
                    self.enviar(k)
                self.ler(time.monotonic() + (0.3 if int(vezes) == 1 else 0.08))

    def enviar(self, s, espera=0.0):
        os.write(self.fd, s.encode())
        self.ler(time.monotonic() + espera)

    def digitar(self, texto):
        for c in texto:
            self.enviar(c, random.uniform(0.035, 0.085) + (0.05 if c == ' ' else 0))

    def ocioso(self, quieto=1.0, maximo=20):
        """Espera a saída parar (banner do login etc.)."""
        fim = time.monotonic() + maximo
        while time.monotonic() < fim:
            r, _, _ = select.select([self.fd], [], [], quieto)
            if not r:
                return
            self.ler(time.monotonic() + 0.05)

    def fechar(self):
        try:
            os.write(self.fd, b'exit\r')
            time.sleep(0.3)
            os.kill(self.pid, signal.SIGHUP)
        except OSError:
            pass
        try:
            os.waitpid(self.pid, 0)
        except ChildProcessError:
            pass


def ps1(usuario):
    cor = lambda c, t: f'\\[\\e[{c}m\\]{t}\\[\\e[0m\\]'
    pasta = '\\\\w'                       # vira \\w no $'...' e \w no PS1
    marca = '\\[\\e]777;voidbr\\a\\]'
    return (marca + cor('1;32', '●') + ' ' + cor('1;34', '➜') + ' ' + cor('33', usuario) + ' '
            + cor('36', pasta) + '\\n' + cor('1;34', '╰─➜') + ' ')


def main():
    ap = argparse.ArgumentParser(description='Grava uma cena de terminal a partir de um roteiro de comandos.')
    ap.add_argument('cena', type=Path)
    ap.add_argument('--ssh', help='usuario@host da VM (sem isso, roda no bash local)')
    ap.add_argument('--pasta', default='~', help='pasta inicial no modo local (padrão: ~)')
    ap.add_argument('--usuario', help='texto do prompt (padrão: usuário@máquina reais)')
    ap.add_argument('--tamanho', default='80x20', help='colunas x linhas do terminal (padrão 80x20)')
    ap.add_argument('--saida', type=Path, help='arquivo .cast (padrão: capturas/<pasta da cena>/<cena>.cast)')
    ap.add_argument('--sem-video', action='store_true', help='só grava o .cast, sem renderizar')
    ap.add_argument('--simular', action='store_true', help='só mostra o que seria feito')
    ap.add_argument('--max-pausa', default='1.5'); ap.add_argument('--velocidade', default='1.0')
    a = ap.parse_args()

    acoes = ler_cena(a.cena)
    if a.simular:
        for tipo, arg, n in acoes:
            mostra = arg if not isinstance(arg, str) else arg.replace('\n', '⏎')
            print(f'{n:4}  {tipo:9} {mostra}')
        return
    cols, rows = (int(x) for x in a.tamanho.lower().split('x'))
    saida = a.saida or ROOT / 'capturas' / a.cena.parent.parent.name / (a.cena.stem + '.cast')
    saida.parent.mkdir(parents=True, exist_ok=True)
    cmd = ['ssh', '-tt', '-o', 'BatchMode=yes', a.ssh] if a.ssh else ['bash', '--noprofile', '--norc', '-i']
    usuario = a.usuario or '\\\\u@\\\\h'

    s = Sessao(cmd, cols, rows, os.path.expanduser(a.pasta))
    erro = None
    try:
        s.ocioso()
        s.enviar("unset PROMPT_COMMAND; HISTFILE=/dev/null; stty -echoctl; PS2=''; "
                 f"PS1=$'{ps1(usuario).replace(chr(39), chr(92) + chr(39))}'\r")
        s.esperar_prompt(0, 20)
        for tipo, arg, n in acoes:                       # preparação invisível
            if tipo == 'preparar':
                for linha in arg.splitlines():
                    if linha.strip():
                        m = s.prompts; s.enviar(linha + '\r'); s.esperar_prompt(m, 900)
        limite, interativo, encurtar = 900.0, None, None
        marca = lambda texto: s.eventos.append([round(time.monotonic() - s.t0, 4), 'm', texto])
        s.gravando, s.t0 = True, time.monotonic()
        s.enviar('\x0c', 0.6)                            # Ctrl+L: tela limpa, só o prompt
        for tipo, arg, n in acoes:
            print(f'  linha {n}: {tipo} {arg if isinstance(arg, (str, float)) and tipo != "colar" else ""}'[:100], flush=True)
            if tipo == 'preparar':
                continue
            if tipo == 'tempo':
                limite = arg
            elif tipo == 'encurtar':
                encurtar = arg
            elif tipo == 'pausa':
                s.ler(time.monotonic() + arg)
            elif tipo == 'limpar':
                s.enviar('\x0c', 0.4)
            elif tipo == 'aguardar':
                if interativo is None:
                    raise RuntimeError(f'linha {n}: "aguardar" sem um comando ">" antes')
                s.esperar_prompt(interativo, limite); interativo = None
            elif tipo == 'teclas':
                s.apertar(arg)
            elif tipo == 'depois':
                s.eventos.append([round(time.monotonic() - s.t0, 4), 'm', 'espera:'])
            elif tipo == 'mostrar':
                for linha in arg.split('\n'):
                    if not linha.strip():
                        continue
                    s.ler(time.monotonic() + 0.35)
                    m = s.prompts
                    s.enviar(linha, 0.5)                  # aparece de uma vez, como colado
                    s.enviar('\x03'); s.esperar_prompt(m, 10)
            elif tipo in ('narra', 'cyber'):
                s.eventos.append([round(time.monotonic() - s.t0, 4), 'm', f'{tipo}:{arg}'])
            elif tipo == 'responder':
                s.respostas.insert(0, arg)
            elif tipo in ('$', '>', '?'):
                s.ler(time.monotonic() + 0.5)
                s.digitar(arg)
                s.ler(time.monotonic() + 0.4)
                m = s.prompts
                if tipo == '?':
                    s.ler(time.monotonic() + 0.8)
                    s.enviar('\x03'); s.esperar_prompt(m, 10)
                else:
                    s.enviar('\r')
                    if tipo == '$':
                        marca('cmd:' + ('' if encurtar is None else f'{encurtar:g}'))
                        s.esperar_prompt(m, limite)
                        marca('fimcmd:')
                    else:
                        interativo = m
                        s.ler(time.monotonic() + 1.0)
            elif tipo == 'colar':
                s.ler(time.monotonic() + 0.5)
                # linha a linha, rápido, com PS2 vazio: aparece limpo como uma colagem e
                # não depende do redesenho do readline (que embaralha blocos maiores que a tela)
                m = s.prompts
                for linha in arg.split('\n'):
                    s.enviar(linha + '\r', 0.04)
                    if not linha and s.gravando:   # o bash não pula linha vazia com PS2 vazio
                        s.eventos.append([round(time.monotonic() - s.t0, 4), 'o', '\r\n'])
                marca('cmd:' + ('' if encurtar is None else f'{encurtar:g}'))
                s.esperar_prompt(m, limite)
                marca('fimcmd:')
        s.ler(time.monotonic() + 1.0)
    except RuntimeError as e:
        erro = e
    finally:
        s.gravando = False
        s.fechar()
        with saida.open('w', encoding='utf-8') as f:
            f.write(json.dumps({'version': 2, 'width': cols, 'height': rows}) + '\n')
            for ev in s.eventos:
                f.write(json.dumps(ev, ensure_ascii=False) + '\n')
    print('Gravação:', saida)
    if erro:
        sys.exit(f'Parou antes do fim: {erro} (o que foi gravado ficou no .cast)')
    if not a.sem_video:
        sp.run([sys.executable, str(Path(__file__).with_name('terminal_cast.py')), str(saida),
                '--max-pausa', a.max_pausa, '--velocidade', a.velocidade], check=True)


if __name__ == '__main__':
    main()
