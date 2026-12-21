#!/usr/bin/env python3
"""VoidBR Studio • terminal gravado (.cast) → vídeo no visual do Studio.

Grave a cena no seu terminal com o asciinema e renderize aqui:

    asciinema rec capturas/pkgmake/cena06.cast
    .venv/bin/python scripts/terminal_cast.py capturas/pkgmake/cena06.cast

Sai capturas/pkgmake/cena06.mp4 (1920×1080, 24 fps), com a narração do Core e o Cyber, pronto para a
montagem final (Core e Cyber já entram no vídeo). Funciona com programas de tela cheia
(nano, less), cores e barras de progresso, porque a gravação passa por um
emulador de terminal de verdade (pyte).

Opções úteis:
    --max-pausa 1.5     encurta qualquer espera maior que isso (padrão 1,5 s)
    --velocidade 1.2    acelera o vídeo inteiro
    --quadro 12         só salva uma imagem do segundo 12, para conferir o visual
Dica: grave com o terminal em 80×20 para a fonte sair grande (o tamanho se ajusta
ao que foi gravado; terminais maiores ficam com letra menor).
"""
import argparse, copy, json, os, shutil, subprocess as sp, sys, tempfile
from pathlib import Path

try:
    import pyte
    from PIL import Image, ImageDraw, ImageFont
except ImportError as e:
    sys.exit(f'Falta {e.name}. Instale com: uv pip install --python .venv/bin/python pyte pillow')

W, H, FPS = 1920, 1080, 24
FUNDO, BARRA, VERDE, TITULO, TEXTO = '#0d151e', '#182531', '#48ed9c', '#d7e6ee', '#e5edf4'
AREA = (60, 125, 1860, 1040)          # x0, y0, x1, y1 da área do terminal (mesma margem do Studio)
CORES = {                              # 16 cores ANSI ajustadas ao fundo escuro do Studio
    'black': '#1c2733', 'red': '#ff6b6b', 'green': '#49efa6', 'brown': '#f5c46b', 'yellow': '#f5c46b',
    'blue': '#5fb3ff', 'magenta': '#c792ea', 'cyan': '#4fd6e0', 'white': '#d7e6ee',
    'brightblack': '#5c6e80', 'brightred': '#ff8f8f', 'brightgreen': '#7ff5c0', 'brightbrown': '#ffd98f',
    'brightyellow': '#ffd98f', 'brightblue': '#8cc9ff', 'brightmagenta': '#dcb3f5', 'brightcyan': '#8ae8ee',
    'brightwhite': '#ffffff',
}


ALTERNATIVA = (47, 1047, 1049)


def criar_tela(cols, rows):
    """Tela do pyte com 'tela alternativa' (nano, less, vim): ao sair, volta o que estava antes."""
    class Tela(pyte.Screen):
        guardada = None

        def set_mode(self, *modes, **kw):
            if kw.get('private') and any(m in ALTERNATIVA for m in modes) and self.guardada is None:
                self.guardada = (copy.deepcopy(self.buffer), copy.copy(self.cursor))
                self.erase_in_display(2)
            super().set_mode(*modes, **kw)

        def reset_mode(self, *modes, **kw):
            super().reset_mode(*modes, **kw)
            if kw.get('private') and any(m in ALTERNATIVA for m in modes) and self.guardada is not None:
                buf, cur = self.guardada
                self.buffer.clear(); self.buffer.update(buf)
                if 1049 in modes:
                    self.cursor = cur
                self.guardada = None
                self.dirty.update(range(self.lines))
    return Tela(cols, rows)


def fonte(estilo):
    try:
        f = sp.check_output(['fc-match', '-f', '%{file}', f'DejaVu Sans Mono:style={estilo}'], text=True).strip()
        if f:
            return f
    except (OSError, sp.CalledProcessError):
        pass
    sys.exit('Não encontrei uma fonte monoespaçada (instale dejavu-fonts-ttf).')


def ler_cast(path):
    """Lê asciinema v2 (tempos absolutos) ou v3 (intervalos). Devolve (cols, rows, eventos)."""
    linhas = path.read_text(encoding='utf-8').splitlines()
    cab = json.loads(linhas[0])
    v = cab.get('version')
    if v == 2:
        cols, rows = cab['width'], cab['height']
    elif v == 3:
        cols, rows = cab['term']['cols'], cab['term']['rows']
    else:
        sys.exit(f'Formato de gravação não suportado (version={v}).')
    eventos, t = [], 0.0
    for l in linhas[1:]:
        if not l.strip() or l.startswith('#'):
            continue
        tempo, tipo, dado = json.loads(l)
        t = tempo if v == 2 else t + tempo
        if tipo in ('o', 'r', 'm'):
            eventos.append((t, tipo, dado))
    return cols, rows, eventos


def espremer(eventos, max_comando):
    """A saída de um comando longo (download, compilação) é acelerada para durar no
    máximo max_comando segundos no vídeo (ou o valor de "encurtar" na cena)."""
    out, atraso, i = [], 0.0, 0
    while i < len(eventos):
        t, tipo, dado = eventos[i]
        if tipo == 'm' and dado.startswith('cmd:'):
            limite = float(dado[4:]) if dado[4:] else max_comando
            j = i + 1
            while j < len(eventos) and not (eventos[j][1] == 'm' and eventos[j][2].startswith('fimcmd:')):
                j += 1
            fim = eventos[j][0] if j < len(eventos) else eventos[-1][0]
            dur = fim - t
            fator = limite / dur if limite > 0 and dur > limite else 1.0
            for k in range(i + 1, min(j + 1, len(eventos))):
                tk, tp, dk = eventos[k]
                out.append((t - atraso + (tk - t) * fator, tp, dk))
            atraso += dur - dur * fator
            i = j + 1
            continue
        out.append((t - atraso, tipo, dado))
        i += 1
    return out


def comprimir(eventos, max_pausa, velocidade):
    """Encurta esperas longas (compilação, digitação parada) e aplica a velocidade."""
    out, anterior, novo = [], 0.0, 0.0
    for t, tipo, dado in eventos:
        novo += min(t - anterior, max_pausa) / velocidade
        anterior = t
        out.append((novo, tipo, dado))
    return out


ROOT = Path(__file__).resolve().parents[1]   # pasta do projeto, com qualquer nome
CYBER_EXTRA = 25 / 24      # o Cyber entra 0,46 s antes da fala e sai 0,58 s depois (opção 11)


FOLGA_CORE = 0.4         # o vídeo do Core começa 0,4 s antes da fala (core_canto.py)


def core_mov(wav, pasta):
    """Vídeo transparente (VP9) do Core para esta fala; refeito só se a fala mudou."""
    mov = pasta / (wav.stem + '.webm')
    if not mov.is_file() or mov.stat().st_mtime < wav.stat().st_mtime:
        pasta.mkdir(parents=True, exist_ok=True)
        print(f'  Core no canto: desenhando {wav.stem}...', flush=True)
        sp.run([sys.executable, str(Path(__file__).with_name('core_canto.py')), str(wav), str(mov)],
               check=True, stdout=sp.DEVNULL)
    return mov


CYBER_LEAD = 11 / 24       # o Cyber entra 11 quadros antes de começar a falar (cyber_v3/animar.py)


def cyber_mov(wav, pasta):
    """Vídeo transparente (VP9, 410 px) do Cyber para esta fala, desenhado pelo cyber_v3/animar.py."""
    mov = pasta / (wav.stem + '.webm')
    if not mov.is_file() or mov.stat().st_mtime < wav.stat().st_mtime:
        pasta.mkdir(parents=True, exist_ok=True)
        print(f'  Cyber: desenhando {wav.stem}...', flush=True)
        with tempfile.TemporaryDirectory(prefix='voidbr-cyber-') as tmp:
            sp.run([sys.executable, str(ROOT / 'scripts/cyber_v3/animar.py'), '--audio', str(wav)], check=True,
                   env=dict(os.environ, VOIDBR_INTER=tmp), stdout=sp.DEVNULL)
            sp.run(['ffmpeg', '-v', 'error', '-y', '-i', str(Path(tmp) / 'Cyber.mov'), '-an',
                    '-vf', 'scale=410:410:flags=lanczos', '-c:v', 'libvpx-vp9', '-pix_fmt', 'yuva420p', '-b:v', '0',
                    '-crf', '22', '-row-mt', '1', '-deadline', 'good', '-cpu-used', '4', '-auto-alt-ref', '0', str(mov)],
                   check=True)
    return mov


def duracao(wav):
    return float(sp.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(wav)]))


def encaixar_vozes(eventos, vozes):
    """Marcas 'narra:N0603' e 'cyber:C0601[:lado]' gravadas na cena: segura a tela até a fala
    anterior terminar, para nenhuma voz atropelar a outra. Devolve eventos, falas do Core,
    entradas do Cyber e o instante em que a última voz acaba."""
    out, falas, cybers, livre, atraso = [], [], [], 0.0, 0.0
    for t, tipo, dado in eventos:
        t += atraso
        if tipo != 'm':
            out.append((t, tipo, dado)); continue
        quem, _, resto = dado.partition(':')
        cod, _, lado = resto.partition(':')
        if quem == 'espera':          # "depois" na cena: segura a tela até a fala atual acabar
            if t < livre:
                atraso += livre - t
            continue
        if quem not in ('narra', 'cyber'):
            continue
        wav = vozes / f'{cod}_{"core" if quem == "narra" else "cyber"}.wav'
        if not wav.is_file():
            print(f'  aviso: falta {wav.name}; a marca {cod} foi ignorada', flush=True); continue
        if t < livre:
            atraso += livre - t; t = livre
        d = duracao(wav)
        if quem == 'narra':
            falas.append((t, wav, lado == 'core')); livre = t + d + 0.4
        else:
            t = round(t, 2)
            cybers.append((t, wav, lado or 'direita')); livre = t + CYBER_EXTRA + d + 0.4
    return out, falas, cybers, livre


class Desenho:
    def __init__(self, cols, rows, fonte_px=None):
        x0, y0, x1, y1 = AREA
        self.fn, self.fb = fonte('Book'), fonte('Bold')
        px = fonte_px or int(min(36, (x1 - x0) / (cols * 0.602), (y1 - y0) / (rows * 1.32)))
        self.f = ImageFont.truetype(self.fn, px)
        self.b = ImageFont.truetype(self.fb, px)
        self.cw = self.f.getlength('M')
        self.lh = round(px * 1.32)
        self.px = px
        self.reserva = {}  # fonte de reserva para símbolos que a mono não tem
        self.base = Image.new('RGB', (W, H), FUNDO)
        d = ImageDraw.Draw(self.base)
        d.rectangle((0, 0, W, 86), fill=BARRA)
        d.rectangle((58, 36, 72, 50), fill=VERDE)
        d.text((94, 27), 'VoidBR   /   Terminal', font=ImageFont.truetype(self.fn, 32), fill=TITULO)
        vazio = self.f.getmask('\U0010fffd')
        self._vazio = (vazio.size, bytes(vazio))

    def tem_glifo(self, ch, f):
        m = f.getmask(ch)
        return (m.size, bytes(m)) != self._vazio

    def fonte_de(self, ch, negrito):
        f = self.b if negrito else self.f
        if ch.isascii():
            return f
        if ch not in self.reserva:
            self.reserva[ch] = None if self.tem_glifo(ch, self.f) else self._buscar(ch)
        return self.reserva[ch] or f

    def _buscar(self, ch):
        try:
            arq = sp.check_output(['fc-match', '-f', '%{file}', f':charset={ord(ch):x}'], text=True).strip()
            return ImageFont.truetype(arq, self.px) if arq else None
        except (OSError, sp.CalledProcessError):
            return None

    @staticmethod
    def cor(nome, padrao, negrito=False):
        if nome == 'default':
            return padrao
        if len(nome) == 6 and all(c in '0123456789abcdefABCDEF' for c in nome):
            return '#' + nome
        if negrito and not nome.startswith('bright') and 'bright' + nome in CORES:
            nome = 'bright' + nome
        return CORES.get(nome, padrao)

    def quadro(self, tela):
        img = self.base.copy()
        d = ImageDraw.Draw(img)
        x0, y0 = AREA[0], AREA[1]
        for y in range(tela.lines):
            linha = tela.buffer[y]
            for x in range(tela.columns):
                c = linha[x]
                fg = self.cor(c.fg, TEXTO, c.bold)
                bg = self.cor(c.bg, None)
                if c.reverse:
                    fg, bg = (bg or FUNDO), fg
                px, py = x0 + x * self.cw, y0 + y * self.lh
                if bg:
                    d.rectangle((px, py, px + self.cw, py + self.lh - 1), fill=bg)
                if c.data and c.data != ' ':
                    d.text((px, py), c.data, font=self.fonte_de(c.data, c.bold), fill=fg)
                if c.underscore:
                    d.line((px, py + self.lh - 4, px + self.cw, py + self.lh - 4), fill=fg, width=2)
        if not tela.cursor.hidden:
            cx, cy = x0 + tela.cursor.x * self.cw, y0 + tela.cursor.y * self.lh
            d.rectangle((cx, cy, cx + self.cw, cy + self.lh - 1), fill=VERDE)
            ch = tela.buffer[tela.cursor.y][tela.cursor.x].data if tela.cursor.y < tela.lines and tela.cursor.x < tela.columns else ' '
            if ch.strip():
                d.text((cx, cy), ch, font=self.fonte_de(ch, False), fill=FUNDO)
        return img


def main():
    ap = argparse.ArgumentParser(description='Renderiza uma gravação do asciinema no visual do VoidBR Studio.')
    ap.add_argument('cast', type=Path)
    ap.add_argument('--saida', type=Path, help='vídeo de saída (padrão: mesmo nome, .mp4)')
    ap.add_argument('--max-pausa', type=float, default=1.5)
    ap.add_argument('--velocidade', type=float, default=1.0)
    ap.add_argument('--max-comando', type=float, default=8.0, help='duração máxima da saída de um comando (padrão 8 s)')
    ap.add_argument('--final', type=float, default=2.0, help='segundos parados no fim (padrão 2)')
    ap.add_argument('--fonte', type=int, help='tamanho da fonte em pixels (padrão: automático)')
    ap.add_argument('--quadro', type=float, help='só salva a imagem deste segundo (.png)')
    ap.add_argument('--vozes', type=Path, help='pasta dos WAVs das marcas narra/cyber (padrão: projetos/<projeto>/vozes)')
    ap.add_argument('--sem-core', action='store_true', help='não mostra o Core no canto (só a voz)')
    a = ap.parse_args()
    if not a.cast.is_file():
        sys.exit(f'Não encontrei {a.cast}')
    if not shutil.which('ffmpeg'):
        sys.exit('Falta o ffmpeg.')

    cols, rows, eventos = ler_cast(a.cast)
    eventos = espremer(comprimir(eventos, a.max_pausa, a.velocidade), a.max_comando)
    projeto = a.cast.resolve().parent.name
    vozes = a.vozes or ROOT / 'projetos' / projeto / 'vozes'
    eventos, falas, cybers, livre = encaixar_vozes(eventos, vozes)
    if falas and not a.sem_core:   # o Core aparece sempre na primeira fala da cena
        falas[0] = (falas[0][0], falas[0][1], True)
    if a.sem_core:
        falas = [(t, w, False) for t, w, _ in falas]
    tela = criar_tela(cols, rows)
    fluxo = pyte.Stream(tela)
    desenho = Desenho(cols, rows, a.fonte)
    fim = max((eventos[-1][0] if eventos else 0) + a.final, livre + 0.5)
    print(f'Terminal {cols}×{rows} • fonte {desenho.px}px • {len(eventos)} eventos • vídeo de {fim:.1f} s'
          f' • {len(falas)} falas do Core ({sum(c for *_, c in falas)} com ele no canto) • {len(cybers)} do Cyber', flush=True)

    def aplicar(ev):
        _, tipo, dado = ev
        if tipo == 'm':
            return
        if tipo == 'o':
            fluxo.feed(dado)
        else:
            c, r = (int(n) for n in dado.split('x'))
            tela.resize(r, c)

    if a.quadro is not None:
        for ev in eventos:
            if ev[0] > a.quadro:
                break
            aplicar(ev)
        out = a.saida or a.cast.with_suffix(f'.{a.quadro:g}s.png')
        desenho.quadro(tela).save(out, compress_level=1)
        print('Imagem:', out); return

    saida = a.saida or a.cast.with_suffix('.mp4')
    with tempfile.TemporaryDirectory(prefix='voidbr-cast-') as tmp:
        tmp = Path(tmp)
        quadros = []          # (índice do quadro de vídeo, arquivo)
        i, n = 0, len(eventos)
        while True:
            frame = int(eventos[i][0] * FPS) if i < n else None
            if frame is None:
                break
            while i < n and int(eventos[i][0] * FPS) == frame:   # junta o que cai no mesmo quadro
                aplicar(eventos[i]); i += 1
            arq = tmp / f'{len(quadros):06d}.png'
            desenho.quadro(tela).save(arq, compress_level=1)
            quadros.append((frame, arq))
            if len(quadros) % 200 == 0:
                print(f'  {len(quadros)} quadros • {frame / FPS:.0f}/{fim:.0f} s', flush=True)
        if not quadros or quadros[0][0] > 0:          # início antes do primeiro evento
            arq = tmp / 'inicio.png'
            desenho.base.save(arq, compress_level=1)
            quadros.insert(0, (0, arq))
        total = round(fim * FPS)
        lista = tmp / 'lista.txt'
        with lista.open('w') as f:
            for k, (fr, arq) in enumerate(quadros):
                prox = quadros[k + 1][0] if k + 1 < len(quadros) else total
                f.write(f"file '{arq}'\nduration {max(prox - fr, 1) / FPS:.6f}\n")
            f.write(f"file '{quadros[-1][1]}'\n")
        cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(lista)]
        cache = a.cast.resolve().parent
        n_in = 1
        filtro = f'[0:v]fps={FPS},format=rgba[v0]'
        v = 0
        # Core no canto inferior esquerdo (vídeo transparente do core_canto.py, guardado para reaproveitar)
        for t, wav, com in falas:
            if not com:
                continue
            mov = core_mov(wav, cache / 'core')
            cmd += ['-c:v', 'libvpx-vp9', '-i', str(mov)]   # libvpx lê o canal alfa do VP9
            d = duracao(mov)
            ini = t - FOLGA_CORE
            corte = f'trim=start={-ini:.3f},' if ini < 0 else ''
            filtro += (f';[{n_in}:v]{corte}format=rgba,setpts=PTS-STARTPTS,fade=t=in:st=0:d=0.3:alpha=1,'
                       f'fade=t=out:st={max(d - 0.35 - max(0, -ini), 0):.3f}:d=0.3:alpha=1,setpts=PTS+{max(ini, 0):.3f}/TB[cy{v}];'
                       f'[v{v}][cy{v}]overlay=40:H-h:eof_action=pass[v{v + 1}]')
            n_in += 1; v += 1
        # Cyber no canto inferior direito, como a opção 11 (410 px, entra 11 quadros antes da fala)
        for t, wav, lado in cybers:
            mov = cyber_mov(wav, cache / 'cyber')
            cmd += ['-c:v', 'libvpx-vp9', '-i', str(mov)]
            x = '40' if lado == 'esquerda' else 'W-w-40'
            filtro += (f';[{n_in}:v]format=rgba,setpts=PTS-STARTPTS+{t:.3f}/TB[co{v}];'
                       f'[v{v}][co{v}]overlay={x}:H-h-36:eof_action=pass[v{v + 1}]')
            n_in += 1; v += 1
        filtro += f';[v{v}]format=yuv420p[v]'
        mapa = ['-map', '[v]']
        # vozes: narração do Core e falas do Cyber, cada uma no seu instante
        vozes_audio = [(t, wav) for t, wav, _ in falas] + [(t + CYBER_LEAD, wav) for t, wav, _ in cybers]
        if vozes_audio:
            rotulos = []
            for k, (t, wav) in enumerate(vozes_audio):
                cmd += ['-i', str(wav)]
                filtro += (f';[{n_in}:a]aresample=48000,aformat=channel_layouts=stereo,'
                           f'adelay={round(t * 1000)}:all=1[f{k}]')
                rotulos.append(f'[f{k}]'); n_in += 1
            filtro += ';' + ''.join(rotulos) + f'amix=inputs={len(rotulos)}:normalize=0,apad[a]'
            mapa += ['-map', '[a]', '-c:a', 'aac', '-b:a', '192k']
        sp.run(cmd + ['-filter_complex', filtro] + mapa + ['-t', f'{fim:.3f}', '-c:v', 'libx264', '-preset', 'veryfast',
               '-crf', '16', '-tune', 'stillimage', '-movflags', '+faststart', str(saida)], check=True)
    print('Vídeo:', saida)

if __name__ == '__main__':
    main()
