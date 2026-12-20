# Vozes

Todas as falas dos vídeos são geradas pelo **Edge-TTS** (voz `pt-BR-AntonioNeural`, online). Os filtros do FFmpeg dão a cada personagem o seu timbre.

## 1. Como uma fala vira voz (`scripts/voz.sh`)

```sh
bash scripts/voz.sh cyber "Texto da fala"
bash scripts/voz.sh core  "Texto da fala"
```

| Personagem | Edge-TTS | Filtros (FFmpeg) |
|---|---|---|
| Cyber | ritmo +0%, tom +0 Hz | tremolo 35 Hz (profundidade 0,25), eco de 24 ms, **loudnorm −18 LUFS** |
| Core | ritmo +10%, tom +25 Hz | passa-altas de 180 Hz, tremolo 45 Hz (0,7), eco de 35 ms |

A saída é um WAV de **48 kHz, mono, 16 bits**. O script imprime o caminho do arquivo na última linha.

Você raramente chama o `voz.sh` direto: o `gerar_vozes.sh` e o menu fazem isso.

## 2. O arquivo de falas (`projetos/<vídeo>/narracao.txt`)

Uma fala por linha, no formato:

```
código|personagem|texto
```

Por exemplo:

```
# Cena 4
N0401|cyber|Agora sim. O jeito recomendado é com o vê instól, pelo repositório do Void bê erre, porque assim o pê cá gê meique se atualiza junto com o sistema.
C0401|core|Repare: não tem súdo na frente! O vê instól chama o súdo sozinho, só na hora de mexer no sistema.
```

- As linhas que começam com `#` são comentários.
- O personagem é `cyber` ou `core`.
- O código segue as regras do documento 00: `D`, `N` ou `C`, mais quatro dígitos.

O texto aqui **não é o do roteiro**: é a versão escrita para o Edge-TTS pronunciar certo. O roteiro `.md` guarda a forma correta de ler. Ao mudar uma fala, mude nos dois lugares.

### Grafia fonética

O Edge-TTS lê nomes técnicos do jeito errado. Estas grafias resolveram os casos do vídeo do pkgmake:

| No roteiro | No `narracao.txt` |
|---|---|
| pkgmake | pê cá gê meique |
| xbps | xis bê pê esse |
| vinstall | vê instól |
| /etc | barra é tê cê |
| .conf | ponto cônfi |
| `-s` | traço ésse |
| pkgdir | pê cá gê dírr |
| PKGDEST | pê cá gê désti |
| AUR | á u érre |
| GNU Hello | Guinu Rélou |
| sudo | súdo |
| Cyber (na voz do Core) | Sáiber |

Regras práticas:

- **Siglas:** escreva letra por letra, como se fala.
- **Opções de comando:** use "traço", como em "traço ésse traço í".
- **Caminhos longos:** evite na fala. Diga "o arquivo de configuração" e mostre o caminho na tela.
- **Teste antes:** experimente a frase na opção 01 ou 02 do menu antes de gerar o vídeo.

## 3. Gerar as vozes (`gerar_vozes.sh`)

```sh
cd ~/VoidBR-Studio
bash projetos/pkgmake/gerar_vozes.sh               # gera só as falas novas ou alteradas
bash projetos/pkgmake/gerar_vozes.sh N0401 C0301   # refaz só essas
bash projetos/pkgmake/gerar_vozes.sh --lista       # só mostra as durações, sem gerar
```

- Cada fala vira `projetos/<vídeo>/vozes/<código>_<personagem>.wav`, com um `.txt` ao lado que guarda o texto usado.
- Na execução seguinte, o script compara o `.txt` com o `narracao.txt` e só reenvia ao Edge-TTS as falas que mudaram.
- No fim, mostra uma tabela com a duração de cada fala e o total.
- Depois de mudar uma fala, **renderize de novo a cena** em que ela aparece. Veja os documentos 04 e 05.

Se uma fala sair do roteiro, o WAV dela fica sobrando em `vozes/`. Pode apagar.

## 4. Conferir a pronúncia (`conferir_vozes.py`)

Ouvir 80 falas a cada ajuste é inviável. O `conferir_vozes.py` faz isso por você:

1. transcreve cada WAV com o **Whisper** (faster-whisper, local);
2. compara a transcrição com o texto do roteiro `.md`;
3. lista o que ficou diferente.

```sh
.venv/bin/python projetos/pkgmake/conferir_vozes.py --modelo medium   # todas as falas
.venv/bin/python projetos/pkgmake/conferir_vozes.py N0503 D0001       # só essas
```

| Opção | Padrão | Efeito |
|---|---|---|
| `--modelo` | `small` | `tiny`, `base`, `small`, `medium` ou `large-v3`. O **medium** separa melhor os erros do Edge-TTS dos erros do próprio Whisper |
| `--limite` | 0,85 | semelhança mínima para a fala não ser apontada |

O relatório aparece na tela e é salvo em `projetos/<vídeo>/conferencia.txt`:

- **VERIFICAR**: falas com diferença grande, que é bom ouvir.
- **conferir**: diferenças pequenas, quase sempre do Whisper, por exemplo um nome técnico escrito de outro jeito.

O script ignora diferenças só de grafia: compara as palavras por uma chave fonética e usa um glossário de termos técnicos. Mesmo assim, a decisão final é de ouvido. Toque a fala apontada:

```sh
ffplay -autoexit projetos/pkgmake/vozes/N0503_cyber.wav
```

Se estiver errada, ajuste a grafia no `narracao.txt` e gere de novo só ela.

## 5. Volume

- Cada fala do Cyber sai em −18 LUFS do `voz.sh`.
- O diálogo do estúdio (opção 13) nivela de novo as falas dos dois personagens em −18 LUFS.
- No fim, a montagem mede o vídeo inteiro e leva tudo para **−14 LUFS**, o nível do YouTube, com picos até −1,5 dBTP (documento 06).
