# Diálogos no estúdio (opção 13)

São as cenas em que o Core e o Cyber conversam na sala de servidores: abertura, explicações de conceito e encerramento. O Core fica no centro do cenário e o Cyber, ao lado (540×540 px, na posição 95,295). Cada um mexe o bico e gesticula na sua própria fala.

## 1. O arquivo do diálogo (`roteiros/dupla/<nome>.txt`)

Uma fala por linha:

```
personagem|tipo|conteúdo
```

| Campo | Valores |
|---|---|
| personagem | `core` ou `cyber` |
| tipo | `audio` (um WAV já gerado) ou `texto` (gera a voz na hora pelo Edge-TTS) |
| conteúdo | o caminho do WAV ou o texto da fala |

Nos vídeos, use sempre **`audio`** com os WAVs de `projetos/<vídeo>/vozes/`. Assim a voz é a mesma conferida pelo Whisper, e a montagem consegue calcular onde cada fala está (documento 06).

```
# VoidBR • pkgmake • Cena 1 — O que é o pkgmake
# Cyber: Core, antes de começar: como o pkgmake sabe o que fazer com um programa?
cyber|audio|projetos/pkgmake/vozes/D0101_cyber.wav
# Core: Por uma receita, Cyber. É um arquivo chamado PKGFILE. …
core|audio|projetos/pkgmake/vozes/D0102_core.wav
core|audio|projetos/pkgmake/vozes/D0103_core.wav
cyber|audio|projetos/pkgmake/vozes/D0104_cyber.wav
```

O diálogo precisa ter **os dois personagens**. As linhas com `#` são comentários; vale a pena repetir neles o texto da fala, para ler o arquivo sem abrir o roteiro.

## 2. Gerar

1. Gere as vozes (`gerar_vozes.sh`, documento 03).
2. Abra o menu e escolha **13**.
3. Responda às perguntas:

   | Pergunta | Resposta |
   |---|---|
   | `Enter selecionar diálogo \| N criar` | Enter |
   | `Diálogos` | o número do arquivo da lista |
   | `Enter servidores \| R reuniões` | Enter (sala de servidores) |

4. O resultado sai em `exportados/episodios/Dupla_<data>_<hora>.mp4`.
5. **Renomeie** o arquivo para o nome que a montagem espera, igual ao do roteiro:

   ```sh
   cd ~/VoidBR-Studio/exportados/episodios
   mv "$(ls -t Dupla_*.mp4 | head -1)" pkgmake_01_conceito.mp4
   ```

## 3. Ritmo e volume

- A primeira fala começa no quadro 16 (0,67 s). Entre uma fala e a seguinte há 13 quadros (0,54 s). Depois da última ficam mais 28 quadros (1,17 s).
- As falas dos dois personagens são niveladas em −18 LUFS. Na montagem, o vídeo inteiro vai para −14 LUFS.
- A animação de cada personagem acompanha só as falas dele: o bico mexe com a intensidade da voz.

Por causa desse ritmo fixo, a duração do vídeo é exatamente previsível a partir dos WAVs. A montagem usa isso para encaixar os slides. Se a duração não bater, ela avisa (documento 08).

## 4. Quando refazer

Refaça o diálogo pela opção 13 sempre que:

- mudar o texto de uma fala do diálogo (e gerar a voz de novo);
- acrescentar ou tirar falas do arquivo `.txt`.

Depois de renomear o arquivo novo, a montagem percebe a mudança e prepara de novo só esse trecho.
