# Menu do Studio (`voidbr`)

O menu reúne as ferramentas avulsas do Studio: vozes, animações isoladas, diálogo no estúdio e lupa. As cenas de terminal e a montagem do vídeo completo são feitas pelos scripts da linha de comando (documentos 04 e 06).

```sh
~/VoidBR-Studio/voidbr                 # ou só "voidbr", com o atalho do documento 01
~/VoidBR-Studio/voidbr --diagnostico   # só o diagnóstico, sem abrir o menu
```

```
  VoidBR Studio 1.6
  01  Voz Core             02  Voz Cyber (Robot 03)
  03  Core servidores      04  Core reuniões
  05  Cyber transparente   07  Montar episódio
  08  Ver exportações      09  Limpar temporários
  10  Diagnóstico          13  Diálogo Core e Cyber
  14  Lupa no terminal
  00  Sair
```

Os números que faltam (06, 11 e 12) pertenciam a ferramentas antigas, removidas na limpeza. Os outros números continuam iguais.

## Opções

### 01 Voz Core · 02 Voz Cyber

Pede um texto, envia ao Edge-TTS com o perfil do personagem e toca o resultado. O WAV fica numa pasta nova com a data e a hora, dentro de `audio/core/` ou `audio/cyber/`, ao lado do MP3 original e do texto. No Cyber, Enter toca a voz de referência e **N** gera uma fala nova.

Serve para testar a pronúncia de uma frase antes de colocá-la no `narracao.txt`.

### 03 Core servidores · 04 Core reuniões

Anima o Core falando, em tela cheia, na sala de servidores ou na de reuniões. A fala pode ser:

| Tecla | Fala usada |
|---|---|
| Enter | voz de referência |
| A | um arquivo WAV qualquer |
| N | texto novo (Edge-TTS) |
| L | lista as falas de `audio/core/` |

Sai um MP4 em `exportados/core/`.

### 05 Cyber transparente

Anima o Cyber com fundo transparente (MOV qtrle, 768×768). Sai em `exportados/cyber/` e serve para colocar o Cyber por cima de outro vídeo no Kdenlive. As cenas de terminal já fazem isso sozinhas.

### 07 Montar episódio

Junta três vídeos escolhidos à mão (abertura, demonstração e encerramento) num MP4 em `exportados/episodios/`. É a montagem simples, para vídeos curtos. Para vídeos de várias cenas, use o `montar_video.py` (documento 06).

### 08 Ver exportações

Lista os vídeos de `exportados/`, do mais novo para o mais antigo, e toca o escolhido com o `ffplay`.

### 09 Limpar temporários

Arquiva textos intermediários de capturas antigas do Kdenlive (`capturas/kdenlive_*`) numa pasta fora do projeto. Não mexe nas cenas de terminal.

### 10 Diagnóstico

Confere programas, arquivos essenciais, a `.venv` e os pacotes Python. Use depois de instalar ou migrar (documento 01).

### 13 Diálogo Core e Cyber

Gera uma cena de estúdio com os dois personagens conversando, a partir de um arquivo de `roteiros/dupla/`. Veja o documento 05.

### 14 Lupa no terminal

Amplia uma faixa de um vídeo existente: 860×64 pixels mostrados em dobro na parte de baixo da tela, para destacar uma linha do terminal. Você informa:

- o trecho (início e fim em mm:ss);
- a posição da faixa, em coordenadas de 1920×1080.

Pode haver várias lupas, em ordem. O resultado sai em `exportados/episodios/Lupa_<data>.mp4`.
