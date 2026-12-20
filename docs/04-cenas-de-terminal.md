# Cenas de terminal

Nas cenas de terminal, os comandos **rodam de verdade** numa VM VoidBR. O `gravar_cena.py` digita tudo sozinho, num ritmo parecido com o de uma pessoa, e espera cada comando terminar. Ele responde às perguntas de sim/não e grava a sessão. Depois o `terminal_cast.py` transforma a gravação num vídeo no visual do Studio, com as falas e os dois avatares.

```
cenaXX.txt ──► gravar_cena.py ──(SSH)──► VM VoidBR
                     │
                     ▼
               cenaXX.cast ──► terminal_cast.py ──► cenaXX.mp4 (1920×1080, 24 fps, com vozes e avatares)
```

Antes de gravar, a VM precisa estar pronta, com SSH por chave e sudo sem senha (documento 01, seção 6).

## 1. Gravar

```sh
cd ~/VoidBR-Studio
.venv/bin/python scripts/gravar_cena.py projetos/pkgmake/cenas/cena06.txt --ssh voidbr
```

Para gravar todas as cenas na ordem:

```sh
for c in projetos/pkgmake/cenas/cena*.txt; do
  .venv/bin/python scripts/gravar_cena.py "$c" --ssh voidbr || break
done
```

O `|| break` interrompe o laço na primeira cena que der erro, para você não perder tempo com as seguintes.

| Opção | Padrão | Efeito |
|---|---|---|
| `--ssh HOST` | (local) | grava na VM (o alias do `~/.ssh/config`, ou `usuario@ip`). Sem ela, usa o bash da própria estação |
| `--simular` | | só mostra o que seria feito, sem rodar nada |
| `--sem-video` | | só grava o `.cast`, sem renderizar |
| `--tamanho` | `80x20` | colunas×linhas do terminal. Com 80×20 a letra sai grande (34 px) |
| `--usuario` | o real | texto do prompt no vídeo, por exemplo `anon@voidbr` |
| `--max-pausa` | 1,5 | encurta qualquer espera maior que isso |
| `--velocidade` | 1,0 | acelera o vídeo inteiro |
| `--saida` | `capturas/<vídeo>/cenaXX.cast` | onde salvar a gravação |

O prompt da gravação segue o visual do VoidBR (`● ➜ usuário@host pasta` / `╰─➜`). O histórico da VM fica desligado durante a gravação.

### Ordem das cenas

Algumas cenas dependem do que as anteriores deixaram na VM. No pkgmake:

- a **cena 16** usa a pasta `~/local-hello`, criada na **cena 6**;
- a **cena 4** remove e reinstala o pkgmake, e isso faz o `/etc/pkgmake.conf` voltar ao modelo do pacote. A **cena 5** grava a configuração e cria a chave de assinatura. Quem regravar a cena 4 precisa regravar a cena 5 **antes** das cenas que fazem build (6, 7, 8 e as de importação).

Na dúvida, volte o snapshot da VM e grave todas na ordem.

## 2. A linguagem das cenas (`cenaXX.txt`)

Uma instrução por linha. As linhas vazias e as que começam com `#` são ignoradas.

### Comandos

| Instrução | O que faz |
|---|---|
| `$ comando` | digita, aperta Enter e **espera o prompt voltar** |
| `> comando` | digita e aperta Enter **sem esperar** (para `nano`, `less` e afins) |
| `? comando` | digita e **não executa**: o texto aparece e depois é apagado |
| `colar` … `fim` | cola o bloco entre as duas palavras, linha por linha, e aperta Enter. Para heredocs (`cat > PKGFILE <<'EOF'`) e blocos longos |
| `mostrar` … `fim` | exibe cada linha como se fosse um comando, sem executar e sem digitar letra a letra. Para comparar com outra ferramenta sem instalá-la |
| `preparar` … `fim` | comandos rodados **antes** de gravar, que não aparecem no vídeo. Deixam a VM no estado certo para a cena (apagar pastas, remover pacotes, gravar um arquivo de configuração) |

### Teclado e espera

| Instrução | O que faz |
|---|---|
| `teclas Down PageDown Ctrl+X "texto"` | aperta teclas: `Enter`, `Tab`, `Esc`, `Backspace`, `Espaco`, setas, `Home`, `End`, `PageUp`, `PageDown`, `Delete`, `Ctrl+letra` ou um texto entre aspas. `Backspace*7` repete 7 vezes |
| `aguardar` | espera o prompt voltar, por exemplo depois de sair do `nano` |
| `pausa 2` | tela parada por 2 segundos |
| `limpar` | limpa a tela (Ctrl+L) |
| `tempo 1800` | tempo máximo de espera dos próximos comandos (padrão 900 s). Aumente para compilações longas |
| `encurtar 12` | no vídeo, a saída de cada comando seguinte dura no máximo 12 s (padrão 8 s; `encurtar 0` desliga). Um download de 55 s vira 8 s de tela, acelerado |

### Respostas automáticas

Perguntas de sim/não terminadas em `[S/n]`, `[Y/n]`, `(s/N)`, `[s/N]:` e parecidas são **respondidas com sim, sozinhas**:

- se a letra do sim for maiúscula (padrão sim), a gravação aperta Enter;
- se for minúscula, ela digita a letra e depois Enter.

Assim, o pkgmake e o "Ativar? [s/N]:" do vinstall funcionam sem nenhuma instrução extra.

Para outras perguntas, use `responder`:

```
responder "passphrase[^:]*:\s*$" Enter
$ pkgmake --gen-key
```

O primeiro argumento é uma expressão regular testada contra o fim da saída. Os seguintes são as teclas. Coloque o `responder` **antes** do comando que faz a pergunta.

### Falas e avatares

| Instrução | O que faz |
|---|---|
| `narra N0601` | a fala N0601 do Cyber começa aqui |
| `narra N0603 cyber` | o mesmo, com o Cyber aparecendo no canto inferior esquerdo |
| `core C0601` | o Core entra no canto inferior direito com a fala C0601 |
| `core C0601 esquerda` | o Core no canto esquerdo |
| `depois` | o que vem a seguir só aparece **depois que a fala atual terminar** |

Como as falas se encaixam no vídeo:

- O Cyber **sempre aparece na primeira fala** de cada cena. Nas outras, só com `cyber`.
- Uma fala nunca atropela a anterior: se o terminal chegar a uma fala antes de a anterior acabar, o vídeo segura a tela até ela terminar (com folga de 0,4 s).
- O Core entra 11 quadros antes de começar a falar e sai 14 quadros depois.
- Para preencher silêncios (por exemplo, enquanto um bloco `mostrar` aparece), ponha uma fala do Core logo depois de um `depois`.

### Exemplo (cena 5, resumida)

```
preparar
printf '%s\n' 'PKGDEST=$HOME/repodir' … | sudo tee /etc/pkgmake.conf >/dev/null
mkdir -p ~/.ssh; [ -f ~/.ssh/privkey.pem ] && mv ~/.ssh/privkey.pem ~/.ssh/privkey.pem.bak; true
fim
narra N0501
> sudo nano /etc/pkgmake.conf
narra N0502
pausa 2
teclas PageDown
core C0501
teclas Ctrl+X
aguardar
narra N0505
responder "passphrase[^:]*:\s*$" Enter
$ pkgmake --gen-key
narra N0506
$ pkgmake -p
pausa 2
```

## 3. Renderizar de novo sem regravar (`terminal_cast.py`)

O `gravar_cena.py` renderiza o vídeo assim que termina de gravar. Para refazer **só o vídeo**, sem voltar à VM, rode o `terminal_cast.py` sobre o `.cast`. Faça isso depois de mudar uma voz, por exemplo:

```sh
.venv/bin/python scripts/terminal_cast.py capturas/pkgmake/cena06.cast
```

| Opção | Padrão | Efeito |
|---|---|---|
| `--max-pausa` | 1,5 | encurta esperas maiores que isso |
| `--max-comando` | 8 | duração máxima da saída de um comando (o `encurtar` da cena tem prioridade) |
| `--velocidade` | 1,0 | acelera tudo |
| `--final` | 2 | segundos parados no fim |
| `--fonte` | automática | tamanho da letra em pixels |
| `--quadro 12` | | salva só a imagem do segundo 12 (`.png`), para conferir o visual rapidamente |
| `--sem-cyber` | | não mostra o Cyber no canto, só a voz |
| `--vozes` | `projetos/<vídeo>/vozes` | pasta dos WAVs |

> Se mudar uma **fala** (o texto), refaça só o vídeo. Se mudar um **comando** da cena, precisa gravar de novo na VM.

### Como o vídeo é desenhado

- A gravação passa por um emulador de terminal de verdade (pyte), com cores, barras de progresso e programas de tela cheia como o `nano`.
- O visual é o do Studio: fundo `#0d151e`, barra superior "VoidBR / Terminal", fonte DejaVu Sans Mono e cursor verde.
- Símbolos que a fonte não tem são buscados em outra fonte do sistema pelo `fc-match`.
- Os avatares de cada fala viram vídeos transparentes (VP9) guardados em `capturas/<vídeo>/cyber/` e `capturas/<vídeo>/core/`. Eles só são desenhados de novo quando o WAV da fala muda.
- O Cyber do canto sai do mesmo desenho da animação principal, recortado com transparência (`cyber_canto.py`). O Core vem do `core_v3/animar.py`.

## 4. Dicas

- **Programas que mostram muito texto:** em 80 colunas, logos e tabelas largas quebram a linha. Prefira opções compactas, como `fastfetch --logo none`.
- **Tempo:** compilações grandes podem passar dos 900 s padrão. Use `tempo` antes delas.
- **Saída longa no vídeo:** use `encurtar` com um valor maior quando a saída importa (por exemplo, para mostrar os passos de um build) e menor quando é só espera.
- **Conferir antes de gravar:** rode com `--simular` para ver a lista de ações.
- **Conferir o visual:** use `terminal_cast.py … --quadro N` para ver um quadro sem renderizar o vídeo inteiro.
