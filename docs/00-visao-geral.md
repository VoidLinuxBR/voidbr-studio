# VoidBR Studio — Visão geral

O **VoidBR Studio** é o estúdio caseiro que produz as videoaulas do canal **VoidBR** no YouTube. Ele gera tudo a partir de arquivos de texto:

- as **vozes** dos personagens, com o Edge-TTS;
- a **animação** dos dois mascotes, desenhada em Python e C++;
- as **cenas de terminal**, gravadas sozinhas numa VM, sem digitar nada à mão;
- os **slides**;
- a **montagem final**, com capítulos e volume no padrão do YouTube.

O primeiro vídeo produzido assim é o do **pkgmake** (16:32, 18 capítulos). Este conjunto de documentos descreve o que cada parte faz e como usá-la.

## Os personagens

| Personagem | Papel | Voz (Edge-TTS, `pt-BR-AntonioNeural`) | Onde aparece |
|---|---|---|---|
| **Sudo Cyber** | apresentador | perfil "Hybrid V2": ritmo normal, tremolo de 35 Hz, eco de 24 ms | no centro do estúdio e no canto inferior esquerdo das cenas de terminal |
| **Sudo Core** | ajudante, faz perguntas e reações curtas | perfil "Robot 03": 10% mais rápido, tom +25 Hz, filtro robótico | ao lado do Cyber no estúdio e no canto inferior direito das cenas de terminal |

As artes originais ficam em `avatar/personagens/` e as fichas em `avatar/referencias/`. As amostras de voz ficam em `audio/referencias/`.

## Tipos de cena

Um vídeo é uma sequência de **trechos**, e cada trecho é de um destes tipos:

| Tipo | O que é | Como é feito |
|---|---|---|
| **Estúdio (diálogo)** | Cyber e Core conversando na sala de servidores | opção **13** do menu, a partir de `roteiros/dupla/<nome>.txt` |
| **Terminal** | comandos rodando de verdade, com narração e os avatares nos cantos | `scripts/gravar_cena.py`, a partir de `projetos/<vídeo>/cenas/cenaXX.txt` |
| **Slide** | uma tabela ou diagrama no visual do Studio, com narração | gerado na montagem pelo `scripts/montar_video.py` |

Um slide também pode entrar **por cima** de um diálogo ou de uma cena de terminal, durante falas específicas.

## Do roteiro ao vídeo

```
roteiro-<vídeo>.md ──► narracao.txt ──► gerar_vozes.sh ──► vozes/*.wav
                                                              │
        roteiros/dupla/*.txt ──► opção 13 ────────────────────┤──► exportados/episodios/<vídeo>_XX.mp4
        cenas/cenaXX.txt ──► gravar_cena.py (VM por SSH) ─────┤──► capturas/<vídeo>/cenaXX.mp4
                                                              ▼
                                  montar_video.py ──► <vídeo>_completo.mp4 + <vídeo>_capitulos.txt
```

1. **Roteiro** (`roteiros/roteiro-<vídeo>.md`): texto de referência, com cenas, falas codificadas e o que aparece na tela.
2. **Falas** (`projetos/<vídeo>/narracao.txt`): uma fala por linha, com a grafia ajustada para a pronúncia do Edge-TTS.
3. **Vozes**: o `gerar_vozes.sh` gera um WAV por fala. O `conferir_vozes.py` usa o Whisper para encontrar pronúncias erradas.
4. **Diálogos do estúdio**: opção 13 do menu.
5. **Cenas de terminal**: o `gravar_cena.py` digita os comandos numa VM VoidBR, grava e renderiza a cena já com as vozes e os avatares.
6. **Montagem**: o `montar_video.py` junta tudo, põe os slides, ajusta o volume para −14 LUFS e calcula os capítulos.

## Códigos das falas

Cada fala tem um código de 5 caracteres: **letra + número da cena (2 dígitos) + ordem (2 dígitos)**.

| Letra | Significado | Exemplo |
|---|---|---|
| `D` | fala de um **diálogo** no estúdio (Cyber ou Core) | `D0103` — cena 1, 3ª fala |
| `N` | **narração** do Cyber numa cena de terminal ou slide | `N0601` — cena 6, 1ª narração |
| `C` | dica ou reação do **Core** numa cena de terminal | `C0201` — cena 2, 1ª fala do Core |

O WAV de cada fala se chama `<código>_<personagem>.wav`, por exemplo `N0601_cyber.wav` e `C0201_core.wav`.

## Estrutura de pastas

```
~/VoidBR-Studio/
├── voidbr                    menu do Studio (Python, sem dependências)
├── requirements.txt          pacotes Python da .venv
├── .venv/                    ambiente Python 3.12 (criado pelo uv; não vai na migração)
├── audio/
│   ├── referencias/          amostras oficiais das vozes (Cyber_Hybrid_V2.wav, Core_Robot_03.wav)
│   ├── cyber/  core/         falas avulsas geradas pelo menu (opções 01 e 02)
├── avatar/
│   ├── personagens/          Sudo_Cyber_C1.png, Sudo_Core.png (artes usadas na animação)
│   └── referencias/          fichas dos personagens
├── cenarios/
│   ├── servidores/           sala de servidores (cenário principal)
│   └── reunioes/             sala de reuniões (alternativo)
├── roteiros/
│   ├── roteiro-<vídeo>.md    roteiro completo do vídeo
│   └── dupla/                diálogos do estúdio (opção 13)
├── projetos/<vídeo>/
│   ├── narracao.txt          todas as falas, com grafia fonética
│   ├── gerar_vozes.sh        gera os WAVs
│   ├── conferir_vozes.py     confere a pronúncia com o Whisper
│   ├── vozes/                um WAV (+ .txt com o texto usado) por fala
│   └── cenas/cenaXX.txt      roteiros das cenas de terminal
├── capturas/<vídeo>/
│   ├── cenaXX.cast           gravação bruta do terminal (asciinema v2)
│   ├── cenaXX.mp4            cena renderizada, com vozes e avatares
│   ├── cyber/  core/         avatares de cada fala em vídeo transparente (cache)
│   └── montagem/             trechos preparados e slides (cache da montagem)
├── exportados/
│   ├── episodios/            diálogos do estúdio e o vídeo final
│   └── cyber/  core/         animações avulsas do menu
├── docs/                     documentação
└── scripts/
    ├── voz.sh                texto → WAV com o perfil do Cyber ou do Core
    ├── cyber_v6/             animação do Cyber (Python + cyber.cpp)
    ├── core_v3/              animação do Core (Python + core.cpp)
    ├── studio15/             diálogo no estúdio e lupa (opções 13 e 14)
    ├── cyber_canto.py        Cyber com fundo transparente para as cenas de terminal
    ├── gravar_cena.py        grava uma cena de terminal sozinho
    ├── terminal_cast.py      .cast → vídeo no visual do Studio
    └── montar_video.py       montagem final
```

> O nome padrão da pasta é **`~/VoidBR-Studio`**, mas o projeto funciona em qualquer pasta e com qualquer nome: cada script descobre sozinho onde o projeto está. Projetos instalados antes de dezembro de 2026 podem estar em `~/VoidBR`. Nos documentos, troque o caminho pelo da sua estação.

## Documentos deste conjunto

| Arquivo | Assunto |
|---|---|
| `00-visao-geral.md` | este documento |
| `01-instalacao-e-migracao.md` | instalar numa máquina nova e migrar o projeto |
| `02-menu-do-studio.md` | as opções do menu `voidbr` |
| `03-vozes.md` | falas, grafia fonética, geração e conferência das vozes |
| `04-cenas-de-terminal.md` | VM de gravação, linguagem das cenas, gravação e renderização |
| `05-dialogos-no-estudio.md` | diálogos do Cyber e do Core (opção 13) |
| `06-montagem-final.md` | junção, slides, volume e capítulos |
| `07-novo-video.md` | passo a passo para produzir um vídeo novo |
| `08-problemas-comuns.md` | erros já vistos e como resolver |
