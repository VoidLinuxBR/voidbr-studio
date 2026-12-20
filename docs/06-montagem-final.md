# Montagem final (`montar_video.py`)

O `montar_video.py` junta os diálogos do estúdio e as cenas de terminal na ordem do roteiro. Ele também:

- gera as cenas que são só slide;
- põe os slides por cima das outras cenas, no momento exato das falas;
- ajusta o volume para o YouTube;
- calcula os capítulos.

Tudo isso num comando só.

```sh
cd ~/VoidBR-Studio
.venv/bin/python scripts/montar_video.py --slides     # 1. só gera os slides (PNG) para conferir
.venv/bin/python scripts/montar_video.py              # 2. monta o vídeo
```

## 1. Saídas

| Arquivo | Conteúdo |
|---|---|
| `exportados/episodios/pkgmake_completo.mp4` | o vídeo final: 1920×1080, 24 fps, H.264, AAC 192 kbps, **−14 LUFS**, com os **capítulos embutidos** |
| `exportados/episodios/pkgmake_capitulos.txt` | os capítulos com os tempos reais, prontos para colar na descrição do YouTube |
| `capturas/pkgmake/montagem/` | os slides (`slide_*.png`) e os trechos preparados (`NN.mp4` + `NN.wav`), guardados para as próximas montagens |

## 2. Opções

| Opção | Efeito |
|---|---|
| `--slides` | só gera os slides em `capturas/pkgmake/montagem/` e para |
| `--so 02 09` | prepara de novo só esses trechos, mesmo sem mudança, e monta |
| `--refazer` | prepara de novo todos os trechos |
| `--lufs -16` | outro volume final (padrão −14) |
| `--sem-ajuste` | mantém o volume original das falas (−18 LUFS) |

## 3. Como funciona

### 3.1 Os trechos

Cada trecho do vídeo é preparado separadamente:

1. o vídeo da cena ou do diálogo é padronizado (1920×1080, 24 fps);
2. o slide entra por cima, se houver, com 0,35 s de entrada e saída suaves;
3. o vídeo ganha 0,25 s de escurecimento no começo e no fim, que é a transição entre os trechos;
4. o som é gravado num WAV à parte, com **exatamente** a duração do vídeo, para não haver nenhum descompasso acumulado na junção.

Um trecho só é preparado de novo quando muda algum arquivo de que ele depende:

- o MP4 da cena ou do diálogo;
- o `.txt` do diálogo;
- o `.cast` da cena com slide;
- as vozes da cena 9;
- o próprio `montar_video.py`.

Na prática, depois de regravar uma cena, só ela é refeita e a montagem leva segundos.

### 3.2 A junção

Os trechos são unidos sem recodificar o vídeo. Em seguida:

1. o som do vídeo inteiro é medido (EBU R128);
2. recebe um **ganho fixo** até −14 LUFS, com um limitador que segura os picos em −1,5 dBTP;
3. os capítulos são gravados nos metadados do MP4 e no `.txt`.

Como o ganho é o mesmo do começo ao fim, a diferença de volume entre as falas não muda.

### 3.3 Onde os slides entram

O script calcula sozinho o instante de cada fala:

- **Nos diálogos**, refaz a conta da opção 13 com as durações dos WAVs: 16 quadros de início e 13 entre as falas.
- **Nas cenas de terminal**, relê o `.cast` e refaz o encaixe das vozes do `terminal_cast.py`.

O slide entra 0,3 s antes da fala indicada e sai 0,4 s depois da fala final (ou no fim do trecho).

## 4. A ordem do vídeo (`TRECHOS`)

A lista fica no começo do `scripts/montar_video.py`:

```python
TRECHOS = [
    ('00', 'Abertura',             'dupla', 'pkgmake_00_abertura', None),
    ('01', 'O que é o pkgmake',    'dupla', 'pkgmake_01_conceito', ('diagrama', 'D0103', 'D0103')),
    ('02', 'pkgmake ou xbps-src?', 'cena',  'cena02',              ('xbps_src', 'N0203', None)),
    …
    ('09', 'Opções do dia a dia',  'slide', ['N0901', 'N0902'],    ('opcoes', None, None)),
    …
]
```

| Campo | Significado |
|---|---|
| número | ordem e nome do trecho na pasta `montagem/` |
| título | **título do capítulo** no YouTube |
| tipo | `dupla` (diálogo da opção 13), `cena` (terminal) ou `slide` (gerado aqui) |
| fonte | `dupla`: nome do `.txt` de `roteiros/dupla/` e do `.mp4` de `exportados/episodios/`. `cena`: nome da cena em `capturas/<vídeo>/`. `slide`: lista das narrações do Cyber |
| slide | `None` ou (nome do slide, fala em que entra, fala em que sai; `None` = até o fim) |

Nos trechos do tipo `slide`, as narrações tocam em sequência, com 0,6 s entre elas. O Cyber aparece no canto durante a primeira.

## 5. Os slides (`SLIDES`)

Os slides também são definidos no começo do script e desenhados no visual do Studio: fundo escuro, barra "VoidBR / pkgmake", título com sublinhado verde. Há dois formatos.

**Tabela:**

```python
'opcoes': {
    'titulo': 'Opções do dia a dia',
    'colunas': [0.40, 0.60],                 # largura de cada coluna (frações)
    'cabecalho': ['Comando', 'O que faz'],
    'linhas': [
        ['`pkgmake -s`', 'instala as dependências antes do build'],
        …
    ],
    'rodape': 'Frase destacada embaixo da tabela (opcional).',
    'px': 31,                                # tamanho da letra (opcional)
},
```

- O texto entre crases sai em fonte monoespaçada verde, como código.
- As linhas que não cabem quebram sozinhas.
- Em tabelas de três colunas, a primeira coluna sai em negrito.

**Fluxo** (caixas ligadas por setas):

```python
'diagrama': {
    'titulo': 'Do PKGFILE ao sistema',
    'fluxo': [('PKGFILE', 'a receita'), ('pkgmake', 'baixa, compila,\nempacota e assina'), …],
},
```

A caixa `pkgmake` sai destacada em verde. `\n` quebra a linha, no nome e na legenda.

Depois de mudar um slide, confira com `--slides` antes de montar.

## 6. Publicar no YouTube

1. Assista ao `pkgmake_completo.mp4` inteiro. Pare nas transições e nos slides.
2. Envie o MP4.
3. Cole o conteúdo de `pkgmake_capitulos.txt` na descrição. O YouTube só cria os capítulos se:
   - o primeiro começar em `00:00`;
   - houver pelo menos 3 capítulos;
   - cada um tiver no mínimo 10 s.

   O script já gera nesse formato.
