#!/usr/bin/env python3
"""VoidBR • pkgmake — confere a pronúncia das vozes geradas.

Transcreve cada fala de projetos/pkgmake/vozes/ com o Whisper (faster-whisper)
e compara com o texto do roteiro (roteiros/roteiro-pkgmake.md). Mostra só as
falas suspeitas, com o trecho esperado e o que foi ouvido.

Uso, dentro da pasta do projeto (~/VoidBR-Studio):
    .venv/bin/python projetos/pkgmake/conferir_vozes.py              todas as falas
    .venv/bin/python projetos/pkgmake/conferir_vozes.py N0503 D0001  só essas
    .venv/bin/python projetos/pkgmake/conferir_vozes.py --modelo medium

Na primeira vez, o modelo é baixado do Hugging Face (small: ~500 MB).
O relatório também é salvo em projetos/pkgmake/conferencia.txt.
"""
import argparse, difflib, re, subprocess, sys, time, unicodedata
from pathlib import Path

P = Path(__file__).resolve().parent              # projetos/<vídeo>
ROOT = P.parents[1]                                # pasta do projeto, com qualquer nome
ROTEIRO = ROOT / 'roteiros' / f'roteiro-{P.name}.md'
VOZES = P / 'vozes'
SAIDA = P / 'conferencia.txt'

# Termos técnicos do vídeo. Vão no prompt do Whisper, para que uma pronúncia
# certa seja escrita do jeito certo, e são sempre conferidos um a um.
GLOSSARIO = ('pkgmake pkgmake-docker PKGFILE PKGBUILD makepkg xbps xbps-src xbps-install '
             'vinstall VoidBR VoidLinuxBR void-packages GitHub tarball PKGDEST PACKAGER '
             'SYNCDEPS CLEANUP SIGNPKG PRIVKEY REINDEX_FORCE VERBOSE pkgname pkgver pkgrel '
             'pkgdir makedepends depends build package prepare backup source fastfetch '
             'figlet nyancat GNU Hello Docker cmake ninja shfmt Makefile Arch AUR Alpine '
             'Venom Fedora Debian APKBUILDs xlocate pkgconfig checkdeps dedup-repo '
             'reindex-only build-image gtk3 libx11 libX11 ncurses-dev ncurses-devel py3 '
             'python3 Telegram RSA John Doe').split()


def falas_do_roteiro():
    md = ROTEIRO.read_text(encoding='utf-8')
    pat = re.compile(r'^\*\*(Cyber|Core)\*\* `([DNC]\d{4})`(?: \([^)]*\))? — (.+)$', re.M)
    return [(i, r.lower(), t.replace('**', '').strip()) for r, i, t in pat.findall(md)]


def carregar(wav):
    """Áudio em 16 kHz mono, decodificado pelo ffmpeg (evita o PyAV, que muda de API)."""
    import numpy as np
    pcm = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(wav), '-f', 'f32le', '-ac', '1', '-ar', '16000', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(pcm, np.float32)


def sem_acento(s):
    return ''.join(c for c in unicodedata.normalize('NFKD', s) if not unicodedata.combining(c))


def palavras(s):
    s = sem_acento(s.lower())
    s = re.sub(r'[-_/.,;:!?()"\'“”…]+', ' ', s)
    return s.split()


def chave(w):
    """Forma aproximada da palavra, para não acusar diferenças só de grafia."""
    w = re.sub(r'(.)\1+', r'\1', w)
    for a, b in (('ph', 'f'), ('qu', 'c'), ('k', 'c'), ('y', 'i'), ('w', 'u'), ('z', 's'), ('x', 's'), ('h', '')):
        w = w.replace(a, b)
    return w


def comparar(esperado, ouvido):
    e, o = palavras(esperado), palavras(ouvido)
    m = difflib.SequenceMatcher(None, [chave(w) for w in e], [chave(w) for w in o], autojunk=False)
    gloss = {chave(w) for g in GLOSSARIO for w in palavras(g)}
    trechos, tecnico = [], False
    for op, a1, a2, b1, b2 in m.get_opcodes():
        if op == 'equal':
            continue
        exp, ouv = ' '.join(e[a1:a2]), ' '.join(o[b1:b2])
        if exp.isdigit() or ouv.isdigit():  # "755" escrito por extenso ou em números
            continue
        if chave(exp.replace(' ', '')) == chave(ouv.replace(' ', '')):  # "pkgname" × "PKG Name"
            continue
        if not ouv and set(e[a1:a2]) <= {'ponto', 'barra', 'traco'}:  # Whisper escreve ".conf", "/etc", "-s"
            continue
        trechos.append((exp or '—', ouv or '—'))
        tecnico |= any(chave(w) in gloss for w in e[a1:a2])
    return m.ratio(), trechos, tecnico


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('codigos', nargs='*', help='só estas falas (ex.: N0503)')
    ap.add_argument('--modelo', default='small', help='tiny, base, small (padrão), medium ou large-v3')
    ap.add_argument('--limite', type=float, default=0.85, help='semelhança mínima para não acusar (padrão 0,85)')
    a = ap.parse_args()

    falas = falas_do_roteiro()
    if a.codigos:
        pedidos = {c.upper() for c in a.codigos}
        falas = [f for f in falas if f[0] in pedidos]
        faltam = pedidos - {f[0] for f in falas}
        if faltam:
            sys.exit('Códigos não encontrados no roteiro: ' + ', '.join(sorted(faltam)))
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        sys.exit('Falta o faster-whisper. Instale com:\n  uv pip install --python .venv/bin/python faster-whisper')

    print(f'Carregando o modelo {a.modelo} (na primeira vez ele é baixado)...', flush=True)
    modelo = WhisperModel(a.modelo, device='cpu', compute_type='int8')
    prompt = 'Vídeo do canal VoidBR sobre Void Linux. Termos: ' + ', '.join(GLOSSARIO) + '.'

    relatorio, leves, suspeitas, t0 = [], [], 0, time.time()
    for n, (cod, papel, texto) in enumerate(falas, 1):
        wav = VOZES / f'{cod}_{papel}.wav'
        if not wav.is_file():
            relatorio.append(f'{cod} {papel}: falta {wav.name}')
            print(relatorio[-1]); continue
        segs, _ = modelo.transcribe(carregar(wav), language='pt', beam_size=5, initial_prompt=prompt,
                                    condition_on_previous_text=False, vad_filter=False)
        ouvido = ' '.join(s.text.strip() for s in segs)
        sim, trechos, tecnico = comparar(texto, ouvido)
        grave = sim < a.limite or tecnico
        situacao = 'VERIFICAR' if grave else ('conferir' if trechos else 'ok')
        print(f'[{n}/{len(falas)}] {cod} {papel:5} {sim:6.0%}  {situacao}', flush=True)
        if not grave:
            if trechos:
                leves.append(f'{cod}: ' + '; '.join(f'"{e}" → "{o}"' for e, o in trechos))
            continue
        suspeitas += 1
        bloco = [f'{cod} ({papel}) — semelhança {sim:.0%}']
        bloco += [f'   esperado: {e}\n   ouvido:   {o}' for e, o in trechos]
        bloco += [f'   texto completo ouvido: {ouvido}', '']
        relatorio += bloco

    cab = [f'VoidBR • pkgmake • conferência de pronúncia ({time.strftime("%d/%m/%Y %H:%M")})',
           f'Modelo {a.modelo} • {len(falas)} falas • {suspeitas} para verificar • {len(leves)} para conferir'
           f' • {time.time() - t0:.0f} s', '',
           'VERIFICAR: termo técnico diferente do esperado, ou fala muito diferente. Escute estas.',
           'conferir: diferenças pequenas em palavras comuns; muitas são só erros do Whisper.', '']
    corpo = ['== VERIFICAR', ''] + (relatorio or ['Nenhuma.', '']) + ['== conferir', ''] + (leves or ['Nenhuma.'])
    texto_final = '\n'.join(cab + corpo) + '\n'
    SAIDA.write_text(texto_final, encoding='utf-8')
    print('\n' + texto_final + f'Relatório salvo em {SAIDA}')


if __name__ == '__main__':
    main()
