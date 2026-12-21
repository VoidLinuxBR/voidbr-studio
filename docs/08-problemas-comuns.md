# Problemas comuns

Erros que já apareceram durante a produção do vídeo do pkgmake, e o que fazer em cada caso.

## Vozes

**`gerar_vozes.sh`: `printf: 14.088000: número inválido`**
O sistema em português usa vírgula decimal, e o `printf` do bash não aceita o ponto. A versão atual formata os números com o `awk`. Se o erro aparecer, o script é antigo: aplique o zip mais recente.

**Uma palavra técnica sai errada na voz**
Ajuste a grafia no `narracao.txt` (documento 03, "Grafia fonética"), teste a frase na opção 01 ou 02 do menu e gere de novo só essa fala com `gerar_vozes.sh CÓDIGO`. Depois, renderize de novo a cena ou o diálogo onde ela aparece.

**O `conferir_vozes.py` aponta uma fala que soa certa**
O Whisper também erra, principalmente com o modelo `small`. Rode com `--modelo medium` e, na dúvida, ouça com `ffplay -autoexit projetos/<vídeo>/vozes/CÓDIGO_personagem.wav`.

**O `conferir_vozes.py` não baixa o modelo**
O download vem de `huggingface.co` e `*.hf.co`. Libere esses domínios se a rede filtrar sites.

**`TypeError … metadata_errors` no `conferir_vozes.py`**
É uma incompatibilidade entre o PyAV 19 e o faster-whisper. A versão atual do script decodifica o áudio pelo FFmpeg e não usa o PyAV. Atualize o script.

## Cenas de terminal

**A gravação para com "O comando não terminou em 900 s"**
O comando ficou esperando algo. Quase sempre é uma pergunta que a resposta automática não reconheceu, como a senha da chave no `ssh-keygen`. Veja o fim do `.cast` (`tail capturas/<vídeo>/cenaXX.cast`) para descobrir qual pergunta e acrescente um `responder` antes do comando. Se for uma compilação longa de verdade, use `tempo 1800`.

**O SSH pede senha**
A gravação precisa de chave. Teste `ssh voidbr true`: se pedir senha, rode `ssh-copy-id voidbr` (documento 01, seção 6.3). Se mesmo assim pedir, confira as permissões na VM (`chmod 700 ~/.ssh; chmod 600 ~/.ssh/authorized_keys`) e a porta no `~/.ssh/config`.

**`sudo` pede senha durante a gravação**
Falta o arquivo `/etc/sudoers.d/gravacao` na VM. Teste com `ssh voidbr sudo -n true`.

**O texto do comando sai embaralhado no vídeo**
Isso acontecia com blocos colados de uma vez. Use `colar … fim`, que envia linha por linha. Para conteúdo de arquivo, use heredoc dentro do `colar`.

**O build da cena falha com "John Doe" ou erro de assinatura**
O `/etc/pkgmake.conf` voltou ao modelo do pacote, porque a cena 4 reinstala o pkgmake. Grave a cena 5 de novo antes das cenas de build.

**Um download longo deixa o vídeo parado**
O renderizador limita a saída de cada comando a 8 s, acelerando o resto. Para um limite diferente numa cena, use `encurtar N` antes dos comandos.

**Silêncio longo numa cena**
Um `mostrar` ou um comando rápido entre duas falas deixa a tela parada. Coloque uma fala do Cyber logo depois de um `depois`.

**Logo ou tabela quebrando a linha**
O terminal tem 80 colunas. Use opções compactas, como `fastfetch --logo none`.

**A cena foi regravada mas o vídeo não mudou**
Confira se o zip aplicado é o mais novo. Na pasta de downloads pode haver várias versões com o mesmo nome:

```sh
unzip -o "$(ls -t ~/Downloads/VoidBR_*.zip | head -1)" -d ~/VoidBR-Studio
```

## Montagem

**`aviso: pkgmake_01_conceito.mp4 tem 31.92 s, mas o roteiro … dá 34.58 s`**
O diálogo foi renderizado com outras vozes ou outro número de falas. Os slides entrariam fora do lugar. Refaça o diálogo na opção 13, renomeie o arquivo e monte de novo.

**`Faltam arquivos para a montagem`**
O script lista o que falta: um diálogo que não foi renomeado, uma cena não gravada ou uma voz não gerada.

**`não achei a fala N0203 para o slide`**
A fala indicada em `TRECHOS` não está na cena: a marca `narra` não existe no `cenaXX.txt` ou o WAV faltou na hora de renderizar. Confira a cena e renderize de novo com `terminal_cast.py`.

**Uma mudança não entrou no vídeo final**
A montagem decide o que refazer pelas datas dos arquivos. Force o trecho com `--so NN`, ou todos com `--refazer`.

**O vídeo está baixo ou alto demais**
O padrão é −14 LUFS. Use `--lufs` para outro valor. Os trechos não são refeitos; só a junção roda de novo.

## Instalação

**`Não encontrei uma fonte monoespaçada`**
Instale `dejavu-fonts-ttf` e `fontconfig`.

**`Falta pyte` ou `No module named PIL`**
Instale na `.venv`: `uv pip install --python .venv/bin/python pyte pillow`.

**Erro do `g++` ao animar o Core ou o Cyber**
Falta o compilador C++: `vinstall -S base-devel`.

**Erro do `libvpx-vp9` ao desenhar os avatares das cenas**
O FFmpeg instalado não tem o VP9. Confira com `ffmpeg -hide_banner -encoders | grep vpx` e instale o pacote `ffmpeg` dos repositórios do Void.

**Os scripts não acham os arquivos depois de mudar a pasta de nome ou de lugar**
Os scripts atuais descobrem sozinhos onde o projeto está. Se o erro citar `~/VoidBR`, os scripts são de uma versão antiga (documento 01, seção 3.1). Se a `.venv` parou de funcionar depois da mudança, recrie a `.venv` (documento 01, seção 8).
