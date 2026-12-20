#!/usr/bin/env python3
"""VoidBR Studio • Cyber falando, com fundo transparente, para aparecer no canto das cenas.

    .venv/bin/python scripts/cyber_canto.py fala.wav saida.webm

Usa o mesmo desenho do scripts/cyber_v6/animar.py (bico, asas, piscadas, gestos), sem
alterá-lo: cada quadro é desenhado duas vezes, sobre fundo preto e sobre fundo branco,
e a transparência sai da diferença entre os dois. O resultado é recortado no corpo do
Cyber e gravado em WebM VP9 com alfa (poucos MB por fala). Para ler a transparência,
o ffmpeg precisa do decodificador libvpx-vp9 (-c:v libvpx-vp9 antes do -i).
Antes e depois da fala ficam 0,4 s do Cyber parado, para a entrada e a saída.
"""
import os, subprocess as sp, sys, tempfile
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]   # pasta do projeto, com qualquer nome
ANIMAR = ROOT / 'scripts/cyber_v6/animar.py'
FOLGA = 0.4          # segundos de Cyber parado antes e depois da fala
ALTURA = 440         # altura final no vídeo (px)


def carregar_desenho(wav, tmp):
    """Executa a parte de desenho do animar.py (até o render), com a fala dada."""
    fonte = ANIMAR.read_text(encoding='utf-8')
    corte = fonte.find('def render(hw):')
    if corte < 0 or 'def pose(' not in fonte or 'def frames(' not in fonte:
        sys.exit(f'{ANIMAR} mudou de estrutura; o cyber_canto.py precisa ser revisto.')
    os.environ['VOIDBR_INTER'] = str(tmp)          # o animar.py não cria nada em exportados/
    argv = sys.argv
    sys.argv = [str(ANIMAR), 'servidores', '--audio', str(wav)]
    ns = {'__file__': str(ANIMAR), '__name__': 'cyber_canto_desenho'}
    try:
        exec(compile(fonte[:corte], str(ANIMAR), 'exec'), ns)
    finally:
        sys.argv = argv
    return ns


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    wav, saida = Path(sys.argv[1]), Path(sys.argv[2])
    if not wav.is_file():
        sys.exit(f'Não encontrei {wav}')
    with tempfile.TemporaryDirectory(prefix='voidbr-cyber-') as tmp:
        tmp = Path(tmp)
        # fala com folga de silêncio antes e depois: nesses trechos o Cyber fica parado
        com_folga = tmp / 'fala.wav'
        sp.run(['ffmpeg', '-v', 'error', '-y', '-i', str(wav), '-af',
                f'aresample=48000,adelay={int(FOLGA * 1000)}:all=1,apad=pad_dur={FOLGA}', '-ac', '1', str(com_folga)], check=True)
        ns = carregar_desenho(com_folga, tmp)
        preto = np.zeros_like(ns['bg'])
        branco = np.full_like(ns['bg'], 255)
        pose_original = ns['pose']

        def pose_dupla(i, k, f):
            ns['bg'] = preto
            a = pose_original(i, k, f)
            ns['bg'] = branco
            b = pose_original(i, k, f)
            return a, b
        ns['pose'] = pose_dupla

        quadros = []
        for p, b in ns['frames']():
            p = p.astype(np.int16); b = b.astype(np.int16)
            alfa = 255 - (b - p).mean(axis=2)                      # 255 = Cyber, 0 = fundo
            alfa = np.clip(alfa, 0, 255).astype(np.uint8)
            quadros.append((p.astype(np.uint8), alfa))
        # recorte: a área que o Cyber ocupa em algum momento, com margem
        uniao = np.zeros(quadros[0][1].shape, bool)
        for _, a in quadros:
            uniao |= a > 8
        ys, xs = np.nonzero(uniao)
        y0, y1 = max(0, ys.min() - 6), min(uniao.shape[0], ys.max() + 7)
        x0, x1 = max(0, xs.min() - 6), min(uniao.shape[1], xs.max() + 7)
        h, w = y1 - y0, x1 - x0
        w -= w % 2; h -= h % 2
        saida.parent.mkdir(parents=True, exist_ok=True)
        cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{w}x{h}', '-r', '24',
               '-i', 'pipe:0', '-vf', f'scale=-2:{ALTURA}:flags=lanczos', '-c:v', 'libvpx-vp9', '-pix_fmt', 'yuva420p',
               '-b:v', '0', '-crf', '22', '-row-mt', '1', '-deadline', 'good', '-cpu-used', '4', '-auto-alt-ref', '0', str(saida)]
        with sp.Popen(cmd, stdin=sp.PIPE) as proc:
            for rgb, a in quadros:
                a = a[y0:y0 + h, x0:x0 + w]
                cor = rgb[y0:y0 + h, x0:x0 + w].astype(np.float32)
                # o quadro sobre preto é a cor já multiplicada pelo alfa: desfaz a multiplicação
                cor = np.clip(cor * 255 / np.maximum(a, 1)[:, :, None], 0, 255).astype(np.uint8)
                proc.stdin.write(np.dstack([cor, a]).tobytes())
            proc.stdin.close()
            if proc.wait():
                sys.exit('Falha ao gravar o vídeo do Cyber.')
    print(f'Cyber: {saida} ({len(quadros) / 24:.1f} s, recorte {w}×{h})')


if __name__ == '__main__':
    main()
