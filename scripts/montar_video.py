#!/usr/bin/env python3
"""VoidBR Studio • montagem final do vídeo do pkgmake.

Junta os 4 diálogos do estúdio e as 13 cenas de terminal na ordem do roteiro, gera a
cena 9 (tabela de opções com a narração do Cyber), põe os slides por cima no momento
certo e calcula os capítulos do YouTube com os tempos reais.

    .venv/bin/python scripts/montar_video.py              monta tudo
    .venv/bin/python scripts/montar_video.py --slides     só salva os slides (PNG) para conferir
    .venv/bin/python scripts/montar_video.py --so 02 09   refaz só esses trechos (e monta)

O som final é ajustado para -14 LUFS, o nível do YouTube (--lufs muda o alvo; --sem-ajuste desliga).

Saídas em exportados/episodios/:
    pkgmake_completo.mp4      o vídeo, com os capítulos embutidos
    pkgmake_capitulos.txt     os capítulos, prontos para colar na descrição do YouTube

Cada trecho já preparado fica em capturas/pkgmake/montagem/ e só é refeito quando a
cena, o diálogo ou uma voz mudam. A junção final não recodifica o vídeo.
"""
import argparse, json, os, re, subprocess as sp, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import terminal_cast as tc                      # visual do Studio, Cyber no canto, leitura do .cast
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]   # pasta do projeto, com qualquer nome
PROJ = 'pkgmake'
W, H, FPS, SR = 1920, 1080, 24, 48000
FUNDO, BARRA, VERDE, TITULO, TEXTO = tc.FUNDO, tc.BARRA, tc.VERDE, tc.TITULO, tc.TEXTO
LINHA, CINZA, CODIGO = '#22323f', '#8ea3b4', '#7ff5c0'
FADE = 0.25           # escurece e clareia entre um trecho e outro (s)
FADE_SLIDE = 0.35     # entrada e saída dos slides (s)
LUFS = -14            # volume final (o YouTube nivela por -14 LUFS)
PICO = -1.5           # pico máximo do som final (dBTP)

# ─────────────────────────── ordem do vídeo ───────────────────────────
# tipo: dupla (opção 13), cena (terminal), slide (gerado aqui)
# slide: (nome do slide, fala em que entra, fala em que sai | None = até o fim do trecho)
TRECHOS = [
    ('00', 'Abertura',                         'dupla', 'pkgmake_00_abertura',    None),
    ('01', 'O que é o pkgmake',                'dupla', 'pkgmake_01_conceito',    ('diagrama', 'D0103', 'D0103')),
    ('02', 'pkgmake ou xbps-src?',             'cena',  'cena02',                 ('xbps_src', 'N0203', None)),
    ('03', 'Repositórios do VoidBR',           'cena',  'cena03',                 None),
    ('04', 'Instalando o pkgmake',             'cena',  'cena04',                 None),
    ('05', 'Configurando o /etc/pkgmake.conf', 'cena',  'cena05',                 None),
    ('06', 'Primeiro pacote: GNU Hello',       'cena',  'cena06',                 None),
    ('07', 'Pacote do GitHub: fastfetch',      'cena',  'cena07',                 None),
    ('08', 'Empacotando arquivos seus',        'cena',  'cena08',                 None),
    ('09', 'Opções do dia a dia',              'slide', ['N0901', 'N0902'],       ('opcoes', None, None)),
    ('10', 'Importando de outras distros',     'dupla', 'pkgmake_10_importar',    ('importar', 'D1004', 'D1004')),
    ('11', 'Arch e AUR',                       'cena',  'cena11',                 None),
    ('12', 'Void e Venom',                     'cena',  'cena12',                 None),
    ('13', 'Alpine',                           'cena',  'cena13',                 None),
    ('14', 'Fedora',                           'cena',  'cena14',                 None),
    ('15', 'Debian',                           'cena',  'cena15',                 None),
    ('16', 'Bônus: build limpo com Docker',    'cena',  'cena16',                 None),
    ('17', 'Encerramento',                     'dupla', 'pkgmake_17_encerramento', None),
]

# ─────────────────────────── conteúdo dos slides ───────────────────────────
# `texto` entre crases sai em fonte monoespaçada verde
SLIDES = {
    'diagrama': {
        'titulo': 'Do PKGFILE ao sistema',
        'fluxo': [('PKGFILE', 'a receita'), ('pkgmake', 'baixa, compila,\nempacota e assina'),
                  ('pacote.xbps', 'o pacote pronto'), ('repositório\nlocal', 'a pasta do PKGDEST'),
                  ('vinstall', 'instala no sistema')],
    },
    'xbps_src': {
        'titulo': 'xbps-src × pkgmake',
        'colunas': [0.26, 0.37, 0.37],
        'cabecalho': ['', 'xbps-src', 'pkgmake'],
        'linhas': [
            ['Instalação', 'clonar o void-packages + bootstrap', 'um pacote: `voidbr-pkgmake`'],
            ['Onde trabalha', 'dentro da árvore do void-packages', 'em qualquer pasta'],
            ['Receita', '`template` (formato do Void)', '`PKGFILE` (parecido com o PKGBUILD do Arch)'],
            ['Importar de outras distros', 'não', 'Arch/AUR, Void, VoidLinuxBR, Venom, Alpine, Fedora, Debian'],
            ['Repositório local e assinatura', 'à parte', 'já no fluxo (`PKGDEST` + `SIGNPKG`)'],
            ['Build isolado', 'sim (chroot do masterdir)', 'opcional, com o `pkgmake-docker`'],
        ],
    },
    'opcoes': {
        'titulo': 'Opções do dia a dia',
        'colunas': [0.40, 0.60],
        'cabecalho': ['Comando', 'O que faz'],
        'linhas': [
            ['`pkgmake`', 'build simples'],
            ['`pkgmake -s`', 'instala as dependências antes do build'],
            ['`pkgmake -i`', 'instala o pacote depois do build'],
            ['`pkgmake -f -i`', 'força a reinstalação (mesma versão)'],
            ['`pkgmake -v`', 'mostra a saída completa dos comandos'],
            ['`pkgmake --checkdeps`', 'confere as dependências e para se faltar alguma'],
            ['`pkgmake --sign`', 'assina o pacote'],
            ['`pkgmake -k ~/outro-repo`', 'gera o pacote em outro diretório'],
            ['`pkgmake -c`', 'limpa as pastas de trabalho (src/ e pkg/)'],
            ['`pkgmake --reindex-only`', 'recria o índice do repositório local'],
            ['`pkgmake --dedup-repo`', 'remove versões repetidas, mantendo a mais nova'],
        ],
    },
    'importar': {
        'titulo': 'Importando receitas de outras distros',
        'colunas': [0.55, 0.19, 0.26],
        'px': 31,
        'cabecalho': ['Comando', 'Origem', 'Pasta criada'],
        'linhas': [
            ['`pkgmake new --from-arch <pacote>`', 'Arch Linux / AUR', '`arch-` ou `aur-<pacote>`'],
            ['`pkgmake new --from-void <pacote>`', 'Void Linux', '`void-<pacote>`'],
            ['`pkgmake new --from-voidlinuxbr <pacote>`', 'VoidLinuxBR', '`voidlinuxbr-<pacote>`'],
            ['`pkgmake new --from-venom <pacote>`', 'Venom Linux', '`venom-<pacote>`'],
            ['`pkgmake new --from-alpine <pacote>`', 'Alpine Linux', '`alpine-<pacote>`'],
            ['`pkgmake new --from-fedora <pacote>`', 'Fedora', '`fedora-<pacote>`'],
            ['`pkgmake new --from-debian <pacote>`', 'Debian', '`debian-<pacote>`'],
        ],
        'rodape': 'Todo PKGFILE importado precisa ser revisado antes do build.',
    },
}


# ─────────────────────────── utilidades ───────────────────────────
def run(cmd):
    sp.run([str(c) for c in cmd], check=True)


def duracao(p):
    return float(sp.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                                  '-of', 'csv=p=0', str(p)]))


def amostras(wav):
    """Número de amostras do áudio em 48 kHz mono (o mesmo cálculo do duo.py)."""
    pcm = sp.check_output(['ffmpeg', '-nostdin', '-v', 'error', '-i', str(wav), '-map', '0:a:0',
                           '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'])
    return len(pcm) // 2


def fonte(nome, px):
    arq = sp.check_output(['fc-match', '-f', '%{file}', nome], text=True).strip()
    return ImageFont.truetype(arq, px)


# ─────────────────────────── tempos das falas ───────────────────────────
def tempos_dupla(roteiro):
    """Início e fim de cada fala num diálogo da opção 13, pela mesma conta do duo.py:
    começa no quadro 16, cada fala ocupa ceil(amostras/2000) quadros e há 13 quadros entre elas."""
    pos, falas = 16, {}
    for linha in roteiro.read_text(encoding='utf-8-sig').splitlines():
        if not linha.strip() or linha.lstrip().startswith('#'):
            continue
        papel, tipo, valor = [s.strip() for s in linha.split('|', 2)]
        if tipo != 'audio':
            sys.exit(f'{roteiro.name}: a montagem precisa das falas como áudio (linha "{linha}")')
        wav = (ROOT / valor).resolve() if not valor.startswith(('/', '~')) else Path(valor).expanduser()
        fim = pos + (amostras(wav) + 1999) // 2000
        falas[wav.stem.split('_')[0]] = (pos / FPS, fim / FPS)
        pos = fim + 13
    return falas, (pos + 15) / FPS


def tempos_cena(cast):
    """Instante de cada narração numa cena de terminal, refazendo a conta do terminal_cast.py
    (com os mesmos padrões que o gravar_cena.py usa)."""
    _, _, eventos = tc.ler_cast(cast)
    eventos = tc.espremer(tc.comprimir(eventos, 1.5, 1.0), 8.0)
    _, falas, cores, _ = tc.encaixar_vozes(eventos, ROOT / 'projetos' / PROJ / 'vozes')
    out = {}
    for t, wav, _ in falas:
        out[wav.stem.split('_')[0]] = (t, t + tc.duracao(wav))
    for t, wav, _ in cores:
        out[wav.stem.split('_')[0]] = (t + tc.CORE_LEAD, t + tc.CORE_LEAD + tc.duracao(wav))
    return out


# ─────────────────────────── slides ───────────────────────────
class Slide:
    def __init__(self):
        self.sans = lambda px: fonte('DejaVu Sans', px)
        self.bold = lambda px: fonte('DejaVu Sans:style=Bold', px)
        self.mono = lambda px: fonte('DejaVu Sans Mono', px)

    def base(self, titulo):
        img = Image.new('RGB', (W, H), FUNDO)
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, W, 86), fill=BARRA)
        d.rectangle((58, 36, 72, 50), fill=VERDE)
        d.text((94, 27), f'VoidBR   /   {PROJ}', font=self.mono(32), fill=TITULO)
        d.text((120, 140), titulo, font=self.bold(56), fill=TITULO)
        d.rectangle((120, 222, 220, 228), fill=VERDE)
        return img, d

    @staticmethod
    def pedacos(texto):
        """'abc `x y` def' → palavras marcadas como código ou não."""
        out = []
        for i, parte in enumerate(texto.split('`')):
            if out and parte[:1].isspace():          # espaço logo depois de um trecho de código
                out[-1] = (out[-1][0] + ' ', out[-1][1])
            for p in re.findall(r'\S+\s*', parte):
                out.append((p, i % 2 == 1))
        return out

    def quebrar(self, texto, largura, px):
        fs, fm = self.sans(px), self.mono(px)
        linhas, atual, w = [], [], 0
        for p, cod in self.pedacos(texto):
            pw = (fm if cod else fs).getlength(p)
            if atual and w + (fm if cod else fs).getlength(p.rstrip()) > largura:
                linhas.append(atual); atual, w = [], 0
            atual.append((p, cod)); w += pw
        if atual:
            linhas.append(atual)
        return linhas or [[]]

    def escrever(self, d, x, y, linha, px, cor, negrito=False):
        fs = self.bold(px) if negrito else self.sans(px)
        fm = self.mono(px)
        for p, cod in linha:
            f = fm if cod else fs
            d.text((x, y), p, font=f, fill=CODIGO if cod else cor)
            x += f.getlength(p)

    def tabela(self, s):
        img, d = self.base(s['titulo'])
        x0, x1, y = 120, W - 120, 270
        larg = [(x1 - x0) * c for c in s['colunas']]
        n = len(s['linhas'])
        px = s.get('px') or (34 if n <= 7 else 30)
        lh, pad = round(px * 1.3), 16 if n <= 7 else 11
        # cabeçalho
        d.rectangle((x0, y, x1, y + lh + 2 * pad), fill=BARRA)
        x = x0
        for i, c in enumerate(s['cabecalho']):
            self.escrever(d, x + 22, y + pad, self.pedacos(c), px, VERDE if i else TITULO, True)
            x += larg[i]
        y += lh + 2 * pad
        for k, linha in enumerate(s['linhas']):
            celulas = [self.quebrar(c, larg[i] - 44, px) for i, c in enumerate(linha)]
            alt = max(len(c) for c in celulas) * lh + 2 * pad
            if k % 2:
                d.rectangle((x0, y, x1, y + alt), fill='#101b26')
            x = x0
            for i, cel in enumerate(celulas):
                for j, l in enumerate(cel):
                    self.escrever(d, x + 22, y + pad + j * lh, l, px, TITULO if i == 0 and len(s['colunas']) == 3 else TEXTO,
                                  negrito=(i == 0 and len(s['colunas']) == 3))
                x += larg[i]
            y += alt
            d.line((x0, y, x1, y), fill=LINHA, width=2)
        if s.get('rodape'):
            f = self.bold(34)
            d.rectangle((x0, y + 40, x0 + 10, y + 40 + 46), fill=VERDE)
            d.text((x0 + 34, y + 44), s['rodape'], font=f, fill=TITULO)
        return img

    def fluxo(self, s):
        img, d = self.base(s['titulo'])
        etapas = s['fluxo']
        seta, x0, x1 = 78, 120, W - 120
        bw = (x1 - x0 - seta * (len(etapas) - 1)) / len(etapas)
        y0, bh = 420, 170
        for i, (nome, legenda) in enumerate(etapas):
            x = x0 + i * (bw + seta)
            destaque = nome == 'pkgmake'
            d.rounded_rectangle((x, y0, x + bw, y0 + bh), radius=18, fill=BARRA,
                                outline=VERDE if destaque else LINHA, width=4)
            f = self.mono(38)
            partes = nome.split('\n')
            for j, l in enumerate(partes):
                tw = f.getlength(l)
                d.text((x + (bw - tw) / 2, y0 + bh / 2 - 24 - (len(partes) - 1) * 24 + j * 48), l, font=f,
                       fill=CODIGO if destaque else TITULO)
            fl = self.sans(28)
            for j, l in enumerate(legenda.split('\n')):
                lw = fl.getlength(l)
                d.text((x + (bw - lw) / 2, y0 + bh + 34 + j * 38), l, font=fl, fill=CINZA)
            if i < len(etapas) - 1:
                ax, bx, ay = x + bw + 12, x + bw + seta - 12, y0 + bh / 2
                d.line((ax, ay, bx - 18, ay), fill=VERDE, width=6)
                d.polygon([(bx - 20, ay - 14), (bx - 20, ay + 14), (bx, ay)], fill=VERDE)
        return img

    def gerar(self, nome, destino):
        s = SLIDES[nome]
        img = self.fluxo(s) if 'fluxo' in s else self.tabela(s)
        img.save(destino, compress_level=1)
        return destino


# ─────────────────────────── trechos ───────────────────────────
def entradas(tipo, fonte_, slide):
    """Arquivos de que o trecho depende (para saber se precisa refazer)."""
    vozes = ROOT / 'projetos' / PROJ / 'vozes'
    if tipo == 'dupla':
        rot = ROOT / 'roteiros/dupla' / f'{fonte_}.txt'
        return [ROOT / 'exportados/episodios' / f'{fonte_}.mp4', rot, Path(__file__)]
    if tipo == 'cena':
        cena = ROOT / 'capturas' / PROJ / f'{fonte_}.mp4'
        return [cena] + ([cena.with_suffix('.cast')] if slide else []) + [Path(__file__)]
    return [vozes / f'{c}_cyber.wav' for c in fonte_] + [Path(__file__)]


def finalizar(cmd_entradas, filtro_v, filtro_a, dur, saida):
    """Grava o trecho: vídeo H.264 sem som (NN.mp4) + som WAV com o tamanho exato do vídeo (NN.wav)."""
    quadros = round(dur * FPS)
    dur = quadros / FPS
    fv = f'{filtro_v},fade=t=in:st=0:d={FADE},fade=t=out:st={dur - FADE:.4f}:d={FADE},format=yuv420p[v]'
    fa = (f'{filtro_a},aresample={SR},aformat=sample_fmts=s16:channel_layouts=stereo,apad,'
          f'atrim=end_sample={quadros * SR // FPS},afade=t=in:d=0.05,afade=t=out:st={dur - 0.15:.4f}:d=0.15[a]')
    tmp_v, tmp_a = saida.with_suffix('.tmp.mp4'), saida.with_suffix('.tmp.wav')
    run(['ffmpeg', '-nostdin', '-v', 'error', '-y', *cmd_entradas, '-filter_complex', f'{fv};{fa}',
         '-map', '[v]', '-frames:v', quadros, '-r', FPS, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18',
         '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-level', '4.1', '-g', FPS * 2, '-an', tmp_v,
         '-map', '[a]', '-c:a', 'pcm_s16le', tmp_a])
    os.replace(tmp_v, saida)
    os.replace(tmp_a, saida.with_suffix('.wav'))
    return dur


def overlay_slide(png, ini, fim, rot_in, rot_out, idx):
    d = fim - ini
    return (f'[{idx}:v]format=rgba,fade=t=in:st=0:d={FADE_SLIDE}:alpha=1,'
            f'fade=t=out:st={max(d - FADE_SLIDE, 0):.3f}:d={FADE_SLIDE}:alpha=1,'
            f'setpts=PTS+{ini:.3f}/TB[sl];[{rot_in}][sl]overlay=0:0:eof_action=pass[{rot_out}]')


def trecho_video(num, tipo, fonte_, slide, pasta, slides):
    """Diálogo ou cena de terminal, com o slide por cima se houver."""
    if tipo == 'dupla':
        mp4 = ROOT / 'exportados/episodios' / f'{fonte_}.mp4'
        falas, previsto = tempos_dupla(ROOT / 'roteiros/dupla' / f'{fonte_}.txt')
    else:
        mp4 = ROOT / 'capturas' / PROJ / f'{fonte_}.mp4'
        falas = tempos_cena(ROOT / 'capturas' / PROJ / f'{fonte_}.cast') if slide else {}
        previsto = None
    dur = duracao(mp4)
    if previsto and abs(previsto - dur) > 0.3:
        print(f'  aviso: {mp4.name} tem {dur:.2f} s, mas o roteiro {fonte_}.txt dá {previsto:.2f} s.'
              f' O vídeo foi renderizado com outras vozes? Refaça-o na opção 13.', flush=True)
    ent = ['-i', mp4]
    fv = f'[0:v]fps={FPS},scale={W}:{H},setsar=1,settb=1/{FPS * 1000},setpts=PTS-STARTPTS'
    if slide:
        nome, de, ate = slide
        if de not in falas or (ate and ate not in falas):
            sys.exit(f'{fonte_}: não achei a fala {de if de not in falas else ate} para o slide "{nome}"')
        ini = max(falas[de][0] - 0.3, 0)
        fim = falas[ate][1] + 0.4 if ate else dur
        ent += ['-loop', '1', '-framerate', FPS, '-t', f'{fim - ini:.3f}', '-i', slides[nome]]
        fv += '[b0];' + overlay_slide(slides[nome], ini, fim, 'b0', 'b1', 1) + ';[b1]null'
        print(f'  slide "{nome}" de {ini:.1f} s a {fim:.1f} s', flush=True)
    return finalizar(ent, fv, '[0:a]asetpts=PTS-STARTPTS', dur, pasta / f'{num}.mp4')


def trecho_slide(num, codigos, slide, pasta, slides):
    """Cena 9: o slide inteiro, com as falas em sequência e o Cyber no canto na primeira."""
    vozes = ROOT / 'projetos' / PROJ / 'vozes'
    wavs = [vozes / f'{c}_cyber.wav' for c in codigos]
    t, inicios = 0.8, []
    for w in wavs:
        inicios.append(t)
        t += tc.duracao(w) + 0.6
    dur = t + 1.4
    ent = ['-loop', '1', '-framerate', FPS, '-t', f'{dur:.3f}', '-i', slides[slide[0]]]
    mov = tc.cyber_mov(wavs[0], ROOT / 'capturas' / PROJ / 'cyber')
    ent += ['-c:v', 'libvpx-vp9', '-i', mov]
    for w in wavs:
        ent += ['-i', w]
    ini = inicios[0] - tc.FOLGA_CYBER
    dm = duracao(mov)
    fv = (f'[0:v]fps={FPS},format=rgba[b0];[1:v]format=rgba,setpts=PTS-STARTPTS,fade=t=in:st=0:d=0.3:alpha=1,'
          f'fade=t=out:st={max(dm - 0.35, 0):.3f}:d=0.3:alpha=1,setpts=PTS+{ini:.3f}/TB[cy];'
          f'[b0][cy]overlay=40:H-h:eof_action=pass,settb=1/{FPS * 1000},setpts=PTS-STARTPTS')
    fa = ''.join(f'[{2 + k}:a]aresample={SR},aformat=channel_layouts=stereo,adelay={round(t0 * 1000)}:all=1[f{k}];'
                 for k, t0 in enumerate(inicios))
    fa += ''.join(f'[f{k}]' for k in range(len(wavs))) + f'amix=inputs={len(wavs)}:normalize=0'
    return finalizar(ent, fv, fa, dur, pasta / f'{num}.mp4')


# ─────────────────────────── junção e capítulos ───────────────────────────
def hms(s):
    s = int(s)
    return f'{s // 3600}:{s // 60 % 60:02d}:{s % 60:02d}' if s >= 3600 else f'{s // 60:02d}:{s % 60:02d}'


def ganho_final(lista, alvo):
    """Mede o volume do vídeo inteiro (EBU R128) e devolve o ganho até o alvo em LUFS."""
    rel = sp.run(['ffmpeg', '-nostdin', '-hide_banner', '-nostats', '-f', 'concat', '-safe', '0', '-i', str(lista),
                  '-af', 'loudnorm=print_format=json', '-f', 'null', '-'], stderr=sp.PIPE, text=True, check=True).stderr
    medida = float(json.loads(rel[rel.rindex('{'):rel.rindex('}') + 1])['input_i'])
    print(f'Volume: {medida:.1f} LUFS → {alvo:g} LUFS (ganho {alvo - medida:+.1f} dB, pico até {PICO:g} dBTP)', flush=True)
    return alvo - medida


def juntar(pasta, partes, saida, alvo):
    lv, la, meta = pasta / 'video.txt', pasta / 'audio.txt', pasta / 'capitulos.ffmeta'
    lv.write_text(''.join(f"file '{pasta / f'{n}.mp4'}'\n" for n, *_ in partes))
    la.write_text(''.join(f"file '{pasta / f'{n}.wav'}'\n" for n, *_ in partes))
    t, linhas, caps = 0.0, [], [';FFMETADATA1', f'title=pkgmake: crie seus próprios pacotes no VoidBR']
    for n, titulo, dur in partes:
        linhas.append(f'{hms(t)} {titulo}')
        caps += ['[CHAPTER]', 'TIMEBASE=1/1000', f'START={round(t * 1000)}', f'END={round((t + dur) * 1000)}',
                 f'title={titulo}']
        t += dur
    meta.write_text('\n'.join(caps) + '\n', encoding='utf-8')
    tmp = saida.with_suffix('.tmp.mp4')
    som = []
    if alvo is not None:   # ganho fixo + limitador: não muda a dinâmica das falas, só o volume geral
        g = ganho_final(la, alvo)
        som = ['-af', f'volume={g:.2f}dB,alimiter=limit={10 ** (PICO / 20):.4f}:level=false:latency=1']
    run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lv,
         '-f', 'concat', '-safe', '0', '-i', la, '-i', meta,
         '-map', '0:v', '-map', '1:a', '-map_metadata', 2, '-map_chapters', 2, *som,
         '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', tmp])
    os.replace(tmp, saida)
    return linhas, t


def main():
    ap = argparse.ArgumentParser(description='Monta o vídeo completo do pkgmake.')
    ap.add_argument('--slides', action='store_true', help='só salva os slides em capturas/pkgmake/montagem/')
    ap.add_argument('--so', nargs='+', metavar='NN', help='refaz só esses trechos (ex.: --so 02 09)')
    ap.add_argument('--refazer', action='store_true', help='refaz todos os trechos')
    ap.add_argument('--lufs', type=float, default=LUFS, help='volume final em LUFS (padrão -14)')
    ap.add_argument('--sem-ajuste', action='store_true', help='mantém o volume original das falas (-18 LUFS)')
    a = ap.parse_args()
    os.chdir(ROOT)
    pasta = ROOT / 'capturas' / PROJ / 'montagem'
    pasta.mkdir(parents=True, exist_ok=True)

    sl = Slide()
    slides = {n: sl.gerar(n, pasta / f'slide_{n}.png') for n in SLIDES}
    if a.slides:
        for p in slides.values():
            print('Slide:', p)
        return

    faltam = [p for num, _, tipo, f, s in TRECHOS for p in entradas(tipo, f, s)[:-1] if not p.is_file()]
    if faltam:
        print('Faltam arquivos para a montagem:')
        for p in faltam:
            print('  ', p.relative_to(ROOT) if p.is_relative_to(ROOT) else p)
        sys.exit(1)

    partes = []
    for num, titulo, tipo, f, slide in TRECHOS:
        saida = pasta / f'{num}.mp4'
        refaz = (a.refazer or (a.so and num in a.so) or not saida.is_file() or not saida.with_suffix('.wav').is_file()
                 or any(p.stat().st_mtime > saida.stat().st_mtime for p in entradas(tipo, f, slide)))
        if refaz:
            print(f'{num}  {titulo}: preparando...', flush=True)
            if tipo == 'slide':
                dur = trecho_slide(num, f, slide, pasta, slides)
            else:
                dur = trecho_video(num, tipo, f, slide, pasta, slides)
        else:
            dur = round(duracao(saida) * FPS) / FPS
            print(f'{num}  {titulo}: pronto ({dur:.1f} s)', flush=True)
        partes.append((num, titulo, dur))

    destino = ROOT / 'exportados/episodios' / f'{PROJ}_completo.mp4'
    print('Juntando os trechos...', flush=True)
    capitulos, total = juntar(pasta, partes, destino, None if a.sem_ajuste else a.lufs)
    txt = destino.with_name(f'{PROJ}_capitulos.txt')
    txt.write_text('\n'.join(capitulos) + '\n', encoding='utf-8')
    print('\n'.join(capitulos))
    print(f'\nVídeo: {destino}  ({hms(total)})\nCapítulos: {txt}')


if __name__ == '__main__':
    main()
