# Produzindo um vídeo novo

Passo a passo para criar a próxima videoaula, usando o vídeo do pkgmake como modelo. Nos exemplos, o vídeo novo se chama **`vinstall`**. Troque pelo nome do seu.

## 1. Roteiro

Crie `roteiros/roteiro-vinstall.md` no mesmo formato do `roteiro-pkgmake.md`:

~~~markdown
## CENA 0 — Abertura · `ESTÚDIO` · ~1 min

**Core** `D0001` — Fala, pessoal! Hoje no VoidBR …

**Cyber** `D0002` — …

## CENA 2 — Instalando · `TERMINAL + CYBER` · ~2 min

**Core** `N0201` — …

💻 **TELA**
```sh
vinstall -S pacote
```
~~~

- Cada cena tem um tipo: `ESTÚDIO`, `TERMINAL`, `TERMINAL + CYBER` ou `SLIDE`.
- Cada fala tem o formato `**Core|Cyber** \`CÓDIGO\` — texto`. O `conferir_vozes.py` lê esse formato.
- Os blocos **TELA** dizem o que aparece no terminal.

Dicas de escrita que funcionaram no pkgmake:

- falas do Cyber **curtas** (uma frase), de pergunta ou reação;
- uma fala do Cyber no fim de cada diálogo, para ele não sumir de repente;
- comandos de instalação sempre com o **vinstall**, sem `sudo` na frente (ele chama o sudo sozinho).

## 2. Pasta do projeto

```sh
cd ~/VoidBR-Studio
mkdir -p projetos/vinstall/cenas projetos/vinstall/vozes
cp projetos/pkgmake/gerar_vozes.sh projetos/pkgmake/conferir_vozes.py projetos/vinstall/
```

Os dois scripts descobrem sozinhos a pasta em que estão. Assim, o `gerar_vozes.sh` usa o `narracao.txt` e a pasta `vozes/` do vídeo novo, e o `conferir_vozes.py` compara com `roteiros/roteiro-vinstall.md`. O nome do roteiro vem do nome da pasta do projeto.

No `conferir_vozes.py`, revise o **`GLOSSARIO`** e acrescente os termos técnicos do vídeo novo. Ele ajuda o Whisper a reconhecê-los. Os títulos que ainda citam o pkgmake nos dois arquivos são só texto e não afetam nada.

## 3. Falas e vozes

1. Escreva `projetos/vinstall/narracao.txt` com todas as falas do roteiro, na grafia fonética (documento 03).
2. Gere e confira:

   ```sh
   bash projetos/vinstall/gerar_vozes.sh
   .venv/bin/python projetos/vinstall/conferir_vozes.py --modelo medium
   ```

3. Corrija as grafias apontadas, gere de novo só essas falas e repita até o relatório ficar limpo.

## 4. Diálogos do estúdio

Para cada cena `ESTÚDIO`, crie `roteiros/dupla/vinstall_NN_<nome>.txt` com as falas em `audio` (documento 05). Gere pela opção 13 e renomeie o resultado:

```sh
mv "$(ls -t exportados/episodios/Dupla_*.mp4 | head -1)" exportados/episodios/vinstall_00_abertura.mp4
```

## 5. Cenas de terminal

1. Para cada cena `TERMINAL`, crie `projetos/vinstall/cenas/cenaNN.txt` (documento 04). As gravações vão para `capturas/vinstall/`, pelo nome da pasta do projeto.
2. Volte a VM ao snapshot limpo.
3. Simule e grave:

   ```sh
   .venv/bin/python scripts/gravar_cena.py projetos/vinstall/cenas/cena02.txt --simular
   for c in projetos/vinstall/cenas/cena*.txt; do
     .venv/bin/python scripts/gravar_cena.py "$c" --ssh voidbr || break
   done
   ```

4. Assista a cada `capturas/vinstall/cenaNN.mp4` e procure:
   - silêncios longos (preencha com uma fala do Cyber depois de um `depois`);
   - saídas cortadas demais (aumente o `encurtar`);
   - linhas quebradas (use opções mais compactas dos programas).

## 6. Montagem

O `montar_video.py` está escrito para o pkgmake: o nome do projeto, a ordem dos trechos e os slides ficam no começo do arquivo. Para o vídeo novo, faça uma cópia:

```sh
cp scripts/montar_video.py scripts/montar_vinstall.py
```

No `montar_vinstall.py`, ajuste:

1. `PROJ = 'vinstall'`;
2. a lista **`TRECHOS`**, com a ordem, os títulos dos capítulos, o tipo de cada trecho e os slides;
3. o dicionário **`SLIDES`**, com o conteúdo das tabelas e dos fluxos do vídeo novo;
4. o título do vídeo na função `juntar` (linha `title=…`, gravado nos metadados do MP4).

Depois:

```sh
.venv/bin/python scripts/montar_vinstall.py --slides
.venv/bin/python scripts/montar_vinstall.py
```

## 7. Checklist

- [ ] Roteiro com os códigos de todas as falas
- [ ] `narracao.txt` igual ao roteiro, com a grafia fonética
- [ ] Relatório do Whisper (`--modelo medium`) sem nada em VERIFICAR
- [ ] Diálogos renderizados e renomeados `vinstall_NN_<nome>.mp4`
- [ ] VM no snapshot limpo antes de gravar
- [ ] Cenas gravadas na ordem e assistidas
- [ ] Slides conferidos com `--slides`
- [ ] Montagem sem nenhuma linha "aviso:"
- [ ] Vídeo final assistido inteiro
- [ ] Capítulos colados na descrição do YouTube
