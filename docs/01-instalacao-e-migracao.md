# Instalação e migração para uma nova estação

Este guia prepara uma máquina nova para o VoidBR Studio e leva o projeto da estação antiga para ela. Ele foi escrito para **VoidBR** (Void Linux), usando o **vinstall**.

Na estação nova, o projeto fica em **`~/VoidBR-Studio`**. Na estação antiga, ele pode estar em `~/VoidBR`, o nome usado até dezembro de 2026. A cópia da seção 3 já faz a troca de nome.

## 1. O que o Studio precisa

| Componente | Para quê |
|---|---|
| **Python 3** do sistema | roda o menu `voidbr` (só biblioteca padrão) |
| **uv** | instala o Python 3.12 e cria a `.venv` do projeto |
| **Python 3.12 na `.venv`** | todos os scripts: NumPy, Pillow, pyte, edge-tts e, opcionalmente, faster-whisper |
| **FFmpeg** (com `ffprobe`, `ffplay`, libx264 e libvpx) | áudio, vídeo e os avatares transparentes (VP9) |
| **g++** (C++17) | as animações compilam `cyber.cpp` e `core.cpp` a cada execução |
| **fontconfig + DejaVu** | fontes do terminal e dos slides (`DejaVu Sans` e `DejaVu Sans Mono`) |
| **OpenSSH** | acesso à VM de gravação das cenas de terminal |
| **Internet** | o Edge-TTS gera as vozes online; o Whisper baixa o modelo na primeira vez |
| **Kdenlive** (Flatpak, opcional) | edição manual; a montagem automática não precisa dele |

## 2. Pacotes do sistema

```sh
vinstall -S python3 uv ffmpeg base-devel fontconfig dejavu-fonts-ttf openssh rsync unzip
```

- O `base-devel` traz o `gcc` e o `g++`.
- Se o pacote `uv` não estiver disponível, instale pelo instalador oficial: `curl -LsSf https://astral.sh/uv/install.sh | sh`.
- O Kdenlive, se quiser: `flatpak install flathub org.kde.kdenlive`.

Confira se o FFmpeg tem os codificadores usados pelo Studio:

```sh
ffmpeg -hide_banner -encoders | grep -E 'libx264|libvpx-vp9'
```

As duas linhas precisam aparecer.

## 3. Antes de migrar: na estação antiga

### 3.1 Scripts atualizados

A estação antiga precisa ter os scripts que descobrem sozinhos a pasta do projeto. Os scripts antigos procuram tudo em `~/VoidBR` e não funcionam com outro nome. Para conferir:

```sh
grep -c 'resolve()' ~/VoidBR/scripts/gravar_cena.py   # 1 ou mais: atualizado
```

Se mostrar `0`, aplique o pacote de scripts mais recente antes de migrar.

### 3.2 Congelar os pacotes Python

Garanta que o `requirements.txt` tenha tudo o que a `.venv` usa, inclusive pacotes instalados depois da última atualização (como o `faster-whisper`):

```sh
cd ~/VoidBR
uv pip freeze --python .venv/bin/python > requirements.txt
```

### 3.3 O que levar

| Item | Onde fica | Observação |
|---|---|---|
| Projeto inteiro | `~/VoidBR/` | **sem** a `.venv/` e os `__pycache__/`, que são recriados |
| Configuração SSH da VM | `~/.ssh/config` (bloco `Host voidbr`) e a chave (`~/.ssh/id_ed25519` ou a que você usa) | sem isso, as cenas de terminal não gravam |
| VM de gravação | VirtualBox: exporte como `.ova` (Arquivo → Exportar appliance) | ou crie uma nova (seção 6) |
| Modelos do Whisper (opcional) | `~/.cache/huggingface/` | evita baixar de novo (o `medium` tem ~1,5 GB) |

> **Não use o git para migrar.** O `.gitignore` deixa de fora a pasta `exportados/`, onde ficam os diálogos do estúdio que a montagem usa.

### 3.4 Copiar

Com as duas máquinas na rede, a partir da estação antiga. Note o nome novo no destino:

```sh
rsync -aH --info=progress2 --exclude .venv --exclude __pycache__ \
  ~/VoidBR/ usuario@nova-estacao:~/VoidBR-Studio/
```

Sem rede, use um pendrive ou disco externo:

```sh
tar --exclude=VoidBR/.venv --exclude='__pycache__' -czf /media/disco/VoidBR.tar.gz -C ~ VoidBR
# na nova estação:
tar -xzf /media/disco/VoidBR.tar.gz -C ~
mv ~/VoidBR ~/VoidBR-Studio
```

O nome de usuário pode ser diferente na nova máquina.

## 4. Ambiente Python

Na nova estação:

```sh
cd ~/VoidBR-Studio
uv python install 3.12
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt
```

Se o `requirements.txt` for de uma versão antiga do projeto, sem o `pyte` e o `Pillow`, acrescente esses pacotes:

```sh
uv pip install --python .venv/bin/python pyte pillow
```

O `faster-whisper` entra junto se estava na `.venv` antiga. Se não estava e você quiser conferir a pronúncia das vozes:

```sh
uv pip install --python .venv/bin/python faster-whisper
```

O modelo é baixado de `huggingface.co` e `*.hf.co` na primeira execução. Se a rede filtrar sites, libere esses domínios.

## 5. Atalho do menu (opcional)

Para abrir o menu de qualquer pasta com o comando `voidbr`:

```sh
mkdir -p ~/.local/bin
ln -sf ~/VoidBR-Studio/voidbr ~/.local/bin/voidbr
```

Confira se `~/.local/bin` está no `PATH`: `echo $PATH`. Sem o atalho, rode `~/VoidBR-Studio/voidbr`.

## 6. VM de gravação

As cenas de terminal são gravadas numa **VM VoidBR** acessada por SSH, para os comandos rodarem num sistema limpo, sem mexer na estação.

### 6.1 Requisitos da VM

- VoidBR instalado, com acesso à internet e os repositórios do VoidBR configurados.
- Um usuário para a gravação (no vídeo do pkgmake: **`anon`**, hostname **`voidbr`**). Esse nome aparece no prompt do vídeo.
- Servidor SSH ativo: `sudo ln -s /etc/sv/sshd /var/service/`.
- **sudo sem senha** para esse usuário. As cenas usam `sudo` e a gravação não tem como digitar senha:

  ```sh
  echo 'anon ALL=(ALL) NOPASSWD: ALL' | sudo tee /etc/sudoers.d/gravacao
  sudo chmod 440 /etc/sudoers.d/gravacao
  ```

### 6.2 Rede (VirtualBox com NAT)

Em **Configurações → Rede → Avançado → Redirecionamento de portas**, crie uma regra TCP da porta **60023** do hospedeiro (IP 127.0.0.1) para a porta **22** da VM.

### 6.3 Acesso por chave

Na estação, acrescente ao `~/.ssh/config`:

```
Host voidbr
    HostName 127.0.0.1
    Port 60023
    User anon
```

Se ainda não tiver uma chave, crie e copie:

```sh
ssh-keygen -t ed25519            # Enter em tudo, sem senha
ssh-copy-id voidbr               # pede a senha da VM só desta vez
```

Teste. As duas linhas abaixo têm de funcionar **sem pedir nenhuma senha**:

```sh
ssh voidbr true && echo ok-ssh
ssh voidbr sudo -n true && echo ok-sudo
```

### 6.4 Snapshot

Com a VM pronta e desligada, tire um **snapshot** ("VM limpa"). As cenas instalam e removem pacotes, criam chaves e pastas. Para regravar um vídeo do zero, basta voltar o snapshot.

## 7. Conferência final

```sh
cd ~/VoidBR-Studio
./voidbr --diagnostico
```

O esperado:

- `ffmpeg`, `ffprobe`, `ffplay`, `g++` e `bash` com caminho (`flatpak` só importa se você usa o Kdenlive);
- `OK` em todos os arquivos (vozes de referência, `voz.sh`, cenários, artes, `.venv/bin/edge-tts`);
- a versão do Python 3.12 e do NumPy;
- o `uv pip check` sem conflitos.

Depois, um teste de cada parte:

```sh
bash scripts/voz.sh cyber "Teste de voz do Cyber."                      # precisa de internet; mostra o WAV gerado
.venv/bin/python scripts/montar_video.py --slides                       # gera os slides do pkgmake
.venv/bin/python scripts/gravar_cena.py projetos/pkgmake/cenas/cena03.txt --simular   # mostra a cena sem rodar nada
ssh voidbr fastfetch --logo none                                        # VM acessível
```

Por último, para confirmar que a animação e a montagem funcionam na máquina nova, refaça só o trecho da cena 9. Ele desenha o Cyber e usa o FFmpeg:

```sh
rm -f capturas/pkgmake/cyber/N0901_cyber.webm
.venv/bin/python scripts/montar_video.py --so 09
```

Se terminar com a lista de capítulos e o caminho do vídeo, a estação está pronta.

## 8. Renomear o projeto numa estação que já funciona

Para trocar `~/VoidBR` por `~/VoidBR-Studio` sem migrar de máquina, com os scripts já atualizados (seção 3.1):

```sh
mv ~/VoidBR ~/VoidBR-Studio
cd ~/VoidBR-Studio
rm -rf .venv                                   # a .venv guarda o caminho antigo e para de funcionar
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt
ln -sf ~/VoidBR-Studio/voidbr ~/.local/bin/voidbr   # se você usa o atalho
./voidbr --diagnostico
```

Os vídeos gravados e os caches de avatares e da montagem continuam valendo. A VM e o `~/.ssh/config` não mudam.
