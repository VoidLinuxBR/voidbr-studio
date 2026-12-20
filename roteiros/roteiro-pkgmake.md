# Roteiro — pkgmake: crie seus próprios pacotes no VoidBR (do zero)

> **Canal:** VoidBR no YouTube · vídeo longo
> **Público:** iniciantes no Void e no VoidBR
> **Duração estimada:** cerca de 29 minutos (uns 15 de fala), com a espera dos builds cortada
> **Apresentação:** o **Sudo Cyber** conduz a aula. O **Sudo Core** entra com perguntas e dicas.
> **Conferido com:** o código do `voidbr-pkgmake` (commit `a98cb8c`) e do `voidbr-vinstall` 1.6.46 no GitHub, em dez/2026
> **Instalador de pacotes:** sempre o `vinstall`, do VoidBR. O `xbps-install` aparece uma única vez, na cena 3, para quem vem do Void oficial instalar o próprio `vinstall`.

---

## Como ler este roteiro

Cada cena tem um **tipo**, que diz como ela é produzida no VoidBR Studio:

| Tipo | O que aparece | Como produzir |
|---|---|---|
| `ESTÚDIO` | Cyber e Core no cenário, conversando | Opção **13** do Studio com o arquivo `roteiros/dupla/pkgmake_XX.txt` |
| `TERMINAL` | Terminal em tela cheia no visual do Studio, com a voz do Cyber (ele aparece no canto na primeira fala da cena) | `scripts/gravar_cena.py` com `projetos/pkgmake/cenas/cenaXX.txt`: digita os comandos sozinho e já mistura a narração `N…` |
| `TERMINAL + CORE` | O mesmo, com o Core aparecendo no canto direito para uma dica | Marca `core C…` no arquivo da cena: o Core entra no vídeo na própria gravação |
| `SLIDE` | Diagrama ou tabela em tela cheia | Imagem montada no Kdenlive, narrada pelo Cyber |

Cada fala tem um código, como `N0401` ou `C0301`. É o mesmo código do arquivo `projetos/pkgmake/narracao.txt`, que traz o texto com a pronúncia ajustada para o Edge-TTS (por exemplo, "pê cá gê meique"). **Ao mudar uma fala aqui, mude também no `narracao.txt`.**

---

## CENA 0 — Abertura · `ESTÚDIO` · ~1 min

Cenário: sala de servidores. Arquivo: `roteiros/dupla/pkgmake_00_abertura.txt`.

**Cyber** `D0001` — Fala, pessoal! Hoje no VoidBR o assunto é o pkgmake, a ferramenta do VoidBR para criar pacotes ponto xbps de um jeito simples, parecido com o makepkg do Arch.

**Core** `D0002` — Pacote de verdade, Cyber? Daqueles que instalam e removem pelo xbps?

**Cyber** `D0003` — Isso mesmo, Core. Você pega um programa do GitHub, de um tarball, ou até de outra distro, e transforma num pacote como qualquer outro do sistema.

**Core** `D0004` — E o que a gente vai ver?

**Cyber** `D0005` — Instalação, configuração, três exemplos feitos à mão e receitas importadas do Arch, do Void, do Venom, do Alpine, do Fedora e do Debian. E no fim tem um bônus com Docker. Bora!

**Core** `D0006` — Bora! Partiu pkgmake!

---

## CENA 1 — O que é o pkgmake · `ESTÚDIO` + `SLIDE` · ~45 s

Arquivo: `roteiros/dupla/pkgmake_01_conceito.txt`. O slide entra no Kdenlive durante a fala `D0103`.

**Core** `D0101` — Cyber, antes de começar: como o pkgmake sabe o que fazer com um programa?

**Cyber** `D0102` — Por uma receita, Core. É um arquivo chamado PKGFILE. Nele vão o nome do pacote, a versão, de onde baixar o código e como compilar e instalar.

**Cyber** `D0103` — O pkgmake lê essa receita, baixa, compila, empacota, assina se você configurar, e coloca o pacote no seu repositório local. Daí é só instalar.

💻 **SLIDE**
```
PKGFILE  ──►  pkgmake  ──►  pacote.xbps  ──►  repositório local  ──►  vinstall
```

**Core** `D0104` — Entendi: receita, pkgmake, pacote. Simples assim!

---

## CENA 2 — E o xbps-src? · `SLIDE` + `TERMINAL + CORE` · ~1,5 min

**Cyber** `N0201` — Quem já usa Void deve estar pensando: mas o Void já tem o xbps-src! Tem sim, e ele é a ferramenta oficial que monta os pacotes do repositório do Void. Só que, para quem quer empacotar um programa para si, ele é bem mais pesado. Olha o caminho com o xbps-src:

💻 **TELA** (só mostrar, não precisa rodar)
```sh
git clone https://github.com/void-linux/void-packages.git   # baixa o repositório inteiro, com milhares de templates
cd void-packages
./xbps-src binary-bootstrap                                  # monta um ambiente de build só para ele
# cria/edita srcpkgs/<pacote>/template
./xbps-src pkg <pacote>                                      # o pacote sai em hostdir/binpkgs
```

**Core** `C0201` (enquanto os comandos aparecem) — Nossa! Tudo isso só para começar?

**Cyber** `N0202` — E com o pkgmake:

💻 **TELA**
```sh
pkgmake new <pacote>      # cria a pasta com o PKGFILE, em qualquer lugar
cd local-<pacote>
pkgmake -s                # pacote pronto, já no seu repositório local
```

**Core** `C0202` (enquanto os comandos aparecem) — Só três comandos? Assim até eu empacoto!

**Cyber** `N0203` — Repara nas diferenças principais.

💻 **SLIDE**

| | xbps-src | pkgmake |
|---|---|---|
| Instalação | clonar o void-packages + bootstrap | um pacote: `voidbr-pkgmake` |
| Onde trabalha | dentro da árvore do void-packages | em qualquer pasta |
| Receita | `template` (formato do Void) | `PKGFILE` (parecido com o PKGBUILD do Arch) |
| Importar de outras distros | não | Arch/AUR, Void, VoidLinuxBR, Venom, Alpine, Fedora, Debian |
| Repositório local e assinatura | à parte | já no fluxo (`PKGDEST` + `SIGNPKG`) |
| Build isolado | sim (chroot do masterdir) | opcional, com o `pkgmake-docker` |

**Cyber** `N0204` — Resumindo: para mandar um pacote para o repositório oficial do Void, o caminho é o xbps-src. Para empacotar seus programas, testar ou montar o seu próprio repositório, o pkgmake é muito mais simples: não precisa clonar nada gigante nem fazer bootstrap.

---

## CENA 3 — Repositórios do VoidBR · `TERMINAL + CORE` · ~2 min

**Cyber** `N0301` — Antes de instalar, um passo importante para quem usa o Void Linux oficial: adicionar os repositórios do VoidBR. É neles que estão o pkgmake, o vinstall e centenas de pacotes que o Void oficial não tem. A ideia é usar os dois juntos, o oficial do Void e o do VoidBR. Quem já usa o VoidBR pode pular esta parte, porque já vem configurado.

💻 **TELA**
```sh
{
  echo 'repository=https://void.voidbr.org/voidlinux/current'
  echo 'repository=https://void.voidbr.org/voidlinux/extra'
  echo 'repository=https://repo-fastly.voidlinux.org/current'
} | sudo tee /etc/xbps.d/00-repository-main.conf

sudo xbps-install -Syu xbps
```

**Cyber** `N0302` — Explicando: as duas primeiras linhas são os repositórios do VoidBR. O current tem os pacotes principais e o extra tem os pacotes adicionais da comunidade. A terceira é o repositório oficial do Void, então você continua recebendo tudo do Void normalmente.

**Core** `C0301` (entra logo depois de aparecer o nome do arquivo) — Repare no nome do arquivo! É o mesmo nome do arquivo padrão do Void. E um arquivo com o mesmo nome em barra etc substitui o padrão.

**Cyber** `N0303` — Valeu, Core. Assim a lista de repositórios fica toda num lugar só. Por fim, o xbps-install traço Syu xbps sincroniza os repositórios novos e atualiza primeiro o próprio xbps, que sempre pede para ser atualizado antes do resto do sistema.

**Cyber** `N0304` — Agora instale o vinstall, o instalador de pacotes do VoidBR. Essa é a única vez que a gente usa o xbps-install. Daqui para frente, no vídeo inteiro, é tudo com o vinstall.

💻 **TELA**
```sh
sudo xbps-install -S voidbr-vinstall
```

---

## CENA 4 — Instalando o pkgmake · `TERMINAL + CORE` · ~2,5 min

**Cyber** `N0401` — Agora sim. O jeito recomendado é com o vinstall, pelo repositório do VoidBR, porque assim o pkgmake se atualiza junto com o sistema.

💻 **TELA**
```sh
vinstall -S voidbr-pkgmake
```

**Core** `C0401` — Repare: não tem sudo na frente! O vinstall chama o sudo sozinho, só na hora de mexer no sistema.

**Cyber** `N0404` — Também dá para instalar sem o repositório, direto do GitHub, com o instalador:

💻 **TELA**
```sh
curl -fsSL https://raw.githubusercontent.com/voidlinuxbr/voidbr-pkgmake/main/install.sh | sudo bash
```

**Cyber** `N0405` — Ou clonando o repositório e usando o Makefile:

💻 **TELA**
```sh
git clone --depth=1 https://github.com/voidlinuxbr/voidbr-pkgmake.git
cd voidbr-pkgmake
sudo make install
```

**Cyber** `N0406` — Os três jeitos instalam a mesma coisa. Eles instalam as dependências que faltarem, como docker, shfmt e cmake, e não apagam o seu pkgmake ponto conf se ele já existir: o modelo novo vai para pkgmake ponto conf ponto new. Eles também colocam o seu usuário no grupo docker e perguntam se podem ativar o serviço do docker.

**Core** `C0402` — Dica: depois de entrar no grupo docker, saia e entre de novo na sessão. Senão o grupo novo não vale!

**Cyber** `N0407` — Pronto. Vamos conferir:

💻 **TELA**
```sh
pkgmake --help
```

**Cyber** `N0408` — Essa é a ajuda do pkgmake. Vamos usar as opções principais ao longo do vídeo.

> 🎬 **Gravação:** mostre o help colorido rapidinho, sem parar em cada linha.

---

## CENA 5 — Configurando o /etc/pkgmake.conf · `TERMINAL + CORE` · ~2,5 min

**Cyber** `N0501` — O pkgmake tem um arquivo de configuração obrigatório: barra etc barra pkgmake ponto conf. Vamos abrir.

💻 **TELA**
```sh
sudo nano /etc/pkgmake.conf
```

**Cyber** `N0502` — São poucas opções. Vou passar por todas.

💻 **TELA** (exemplo preenchido)
```sh
# Onde os pacotes .xbps e o índice do repositório vão ficar
PKGDEST=$HOME/repodir

# Seu nome e e-mail (aparece nos pacotes)
PACKAGER="Seu Nome <seu@email.com>"

# Instalar automaticamente as dependências de build? (0 = não, 1 = sim)
SYNCDEPS=0

# Apagar src/ e pkg/ depois do build? (0 = não, 1 = sim)
CLEANUP=0

# Assinar os pacotes? (0 = não, 1 = sim)
SIGNPKG=1

# Chave privada usada para assinar
PRIVKEY=$HOME/.ssh/privkey.pem

# Índice do repositório: 0 = atualiza aos poucos, 1 = recria do zero
REINDEX_FORCE=0

# Mostrar os comandos executados? (0 = não, 1 = sim)
VERBOSE=0
```

**Cyber** `N0503` — O PKGDEST é onde os pacotes vão parar. O SYNCDEPS instala sozinho as dependências de build, e o CLEANUP apaga as pastas de trabalho no final. O SIGNPKG e o PRIVKEY cuidam da assinatura. O REINDEX_FORCE decide se o índice do repositório é atualizado aos poucos ou recriado do zero, como o xbps-src faz. E o VERBOSE mostra os comandos executados.

**Core** `C0501` — Atenção no empacotador, o PACKAGER! Se deixar o exemplo John Doe, seus pacotes vão sair com esse nome.

**Cyber** `N0504` — Exatamente. Coloque o seu nome e o seu e-mail, no formato nome e e-mail entre sinais de menor e maior.

### Gerando a chave de assinatura

**Cyber** `N0505` — Com o SIGNPKG igual a um, o pkgmake assina os pacotes. Se a chave ainda não existe, ele mesmo pergunta se pode criar. Mas dá para criar antes:

💻 **TELA**
```sh
pkgmake --gen-key
```

**Cyber** `N0506` — Ele cria uma chave RSA de 4096 bits no caminho do PRIVKEY.

**Core** `C0502` — Guarde bem essa chave! Se trocar, todas as máquinas que usam o seu repositório vão precisar aceitar a chave nova.

### Conferindo a configuração

💻 **TELA**
```sh
pkgmake -p
```

**Cyber** `N0507` — O traço p mostra a configuração que está valendo. Ótimo para conferir se está tudo certo antes do primeiro pacote.

> 🎬 **Gravação:** não mostre a chave privada nem o e-mail pessoal, se não quiser expor.

---

## CENA 6 — Primeiro pacote: GNU Hello · `TERMINAL + CORE` · ~3 min

**Cyber** `N0601` — Vamos criar nosso primeiro pacote do zero. O clássico: GNU Hello, um programa que só imprime olá, mundo. O pkgmake new cria um esqueleto de PKGFILE para a gente.

💻 **TELA**
```sh
pkgmake new hello
cd local-hello
```

**Core** `C0601` — Cuidado: esse esqueleto é só um modelo. Ele aponta para um repositório que não existe, então não funciona sem editar!

**Cyber** `N0602` — Por isso vou trocar o conteúdo todo pela receita do GNU Hello. Pode copiar e colar este bloco inteiro no terminal.

💻 **TELA**
```bash
cat > PKGFILE <<'EOF'
pkgname=hello
pkgver=2.12.3
pkgrel=1
pkgdesc="Programa GNU que imprime Olá, mundo"
license=('GPL-3.0-or-later')
url="https://www.gnu.org/software/hello/"
source=("https://ftp.gnu.org/gnu/hello/hello-${pkgver}.tar.gz")
md5sums=('SKIP')
makedepends=('gcc' 'make')
depends=()

build() {
  cd "$srcdir/hello-$pkgver"
  ./configure --prefix=/usr
  make
}

package() {
  cd "$srcdir/hello-$pkgver"
  make DESTDIR="$pkgdir" install
}
EOF
```

**Cyber** `N0603` — Explicando: pkgname, pkgver e pkgrel são o nome, a versão e a revisão do pacote. O source diz de onde baixar o código. O makedepends é o que precisa para compilar, e o depends é o que precisa para rodar. A função build diz como compilar. E a função package instala tudo dentro do pkgdir, que vira o conteúdo do pacote.

💻 **TELA**
```sh
pkgmake -s
```

**Cyber** `N0604` — O traço s instala as dependências que faltarem antes do build. O pkgmake baixa, extrai, compila, empacota e coloca o pacote no repositório local. No final, ele mostra como instalar.

💻 **TELA** (saída)
```
==> Install with #1: sudo /usr/bin/xbps-install -R /home/voce/repodir hello
==> Install with #2: vinstall -R /home/voce/repodir hello
```

💻 **TELA**
```sh
vinstall -R ~/repodir hello
hello
```

**Cyber** `N0605` — Olha aí: um pacote de verdade, instalado como qualquer outro. E para remover:

💻 **TELA**
```sh
vinstall -X hello
```

> 🎬 **Edição:** acelere ou corte a compilação.

---

## CENA 7 — Pacote direto do GitHub: fastfetch · `TERMINAL + CORE` · ~2,5 min

**Cyber** `N0701` — Agora um programa que vem direto de um repositório git. Vou usar o fastfetch, que mostra as informações do sistema no terminal, junto com o logo da sua distro.

💻 **TELA**
```sh
pkgmake new fastfetch
cd local-fastfetch
```

**Cyber** `N0702` — De novo, trocando o esqueleto pela receita de verdade.

💻 **TELA**
```bash
cat > PKGFILE <<'EOF'
pkgname=fastfetch
pkgver=2.73.0
pkgrel=1
pkgdesc="Mostra informações do sistema no terminal"
license=('MIT')
url="https://github.com/fastfetch-cli/fastfetch"
source=("git+${url}.git#tag=${pkgver}")
md5sums=('SKIP')
makedepends=('git' 'cmake' 'make' 'gcc' 'pkg-config')
depends=()

build() {
  cd "$srcdir/fastfetch"
  cmake -B build -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/usr
  cmake --build build
}

package() {
  cd "$srcdir/fastfetch"
  DESTDIR="$pkgdir" cmake --install build
}
EOF
```

**Cyber** `N0703` — O git mais, na frente do endereço, diz para o pkgmake clonar o repositório. E como o fastfetch foi escrito em C, a função build compila com o cmake, e a função package instala o resultado dentro do pkgdir.

**Core** `C0701` — E esse cerquilha tag no final do endereço?

**Cyber** `N0704` — Ele fixa a versão no git, Core. Também dá para usar cerquilha branch ou cerquilha commit.

💻 **TELA**
```sh
pkgmake -s -i
fastfetch --logo none
```

**Cyber** `N0705` — Juntei as duas opções: o traço s instala o cmake e o que mais faltar, e o traço i já instala o pacote logo depois do build. Prático! E olha o fastfetch aí, com as informações do sistema.

> 🎬 **Edição:** acelere ou corte a compilação. Confira a versão mais nova em github.com/fastfetch-cli/fastfetch/releases antes de gravar e ajuste o `pkgver`.

---

## CENA 8 — Empacotando arquivos seus · `TERMINAL + CORE` · ~2 min

**Cyber** `N0801` — E se o programa for seu? Um script, um arquivo de configuração, um tema? Também dá para empacotar direto da pasta, sem baixar nada. Vou criar um script ola, que lê um nome de um arquivo de configuração.

💻 **TELA**
```sh
pkgmake new ola
cd local-ola
```

**Cyber** `N0802` — Primeiro, os nossos arquivos: o script e a configuração.

💻 **TELA**
```bash
cat > ola.sh <<'EOF'
#!/bin/bash
source /etc/ola.conf
echo "Olá, $NOME! Bem-vindo ao VoidBR."
EOF

cat > ola.conf <<'EOF'
NOME="pessoal"
EOF
```

**Cyber** `N0803` — Agora o PKGFILE. Repare no source: são só os nomes dos arquivos, sem endereço. O pkgmake entende que eles estão aqui na pasta.

💻 **TELA**
```bash
cat > PKGFILE <<'EOF'
pkgname=ola
pkgver=1.0
pkgrel=1
pkgdesc="Meu primeiro pacote com arquivos locais"
license=('MIT')
source=('ola.sh' 'ola.conf')
md5sums=('SKIP' 'SKIP')
depends=('bash')
backup=('/etc/ola.conf')

package() {
  install -Dm755 "$srcdir/ola.sh"   "$pkgdir/usr/bin/ola"
  install -Dm644 "$srcdir/ola.conf" "$pkgdir/etc/ola.conf"
}
EOF
```

**Cyber** `N0804` — O install traço D copia o arquivo e já cria as pastas. O 755 deixa o script executável.

**Core** `C0801` — E o backup? Serve para marcar o ola ponto conf como configuração. Se você editar esse arquivo e depois atualizar o pacote, sua edição não se perde!

💻 **TELA**
```sh
pkgmake -i
ola
sudo nano /etc/ola.conf     # troque o nome
ola
```

**Cyber** `N0805` — Agora edito o ola ponto conf, troco o nome e rodo ola de novo. Pronto: um pacote seu, com os seus arquivos!

---

## CENA 9 — Opções do dia a dia · `SLIDE` · ~1 min

**Cyber** `N0901` — Antes de importar receitas, um resumo das opções que você vai usar bastante.

💻 **SLIDE**

| Comando | O que faz |
|---|---|
| `pkgmake` | build simples |
| `pkgmake -s` | instala as dependências antes do build |
| `pkgmake -i` | instala o pacote depois do build |
| `pkgmake -f -i` | força a reinstalação (mesma versão) |
| `pkgmake -v` | mostra a saída completa dos comandos |
| `pkgmake --checkdeps` | confere as dependências nos repositórios e para se faltar alguma |
| `pkgmake --sign` | assina o pacote |
| `pkgmake -k ~/outro-repo` | gera o pacote em outro diretório |
| `pkgmake -c` | limpa as pastas de trabalho (src/ e pkg/) |
| `pkgmake --reindex-only` | recria o índice do repositório local |
| `pkgmake --dedup-repo` | remove versões repetidas do repositório, mantendo a mais nova |

**Cyber** `N0902` — O traço s e o traço i você já conhece. O traço f com traço i reinstala a mesma versão. O traço v mostra tudo o que está acontecendo. O checkdeps confere se todas as dependências existem nos repositórios antes de começar. O traço k manda o pacote para outro diretório. O traço c limpa as pastas de trabalho. E o reindex-only e o dedup-repo arrumam o seu repositório local.

---

## CENA 10 — Importando de outras distros · `ESTÚDIO` + `SLIDE` · ~1 min

Arquivo: `roteiros/dupla/pkgmake_10_importar.txt`. O slide entra no Kdenlive durante a fala `D1004`.

**Core** `D1001` — Cyber, vou ter que escrever toda receita do zero?

**Cyber** `D1002` — Não precisa, Core! Essa é a parte mais legal. O pkgmake importa receitas prontas de outras distros e já converte para PKGFILE.

**Core** `D1003` — Mas os nomes dos pacotes mudam de uma distro para outra.

**Cyber** `D1004` — E ele traduz os nomes das dependências para os nomes do Void. Por exemplo, o gtk3 do Arch vira gtk mais 3, e o libx11 ganha um xis maiúsculo e vira libX11.

💻 **SLIDE**
```
pkgmake new --from-arch        <pacote>   # Arch Linux / AUR      → arch-<pacote> ou aur-<pacote>
pkgmake new --from-void        <pacote>   # Void Linux            → void-<pacote>
pkgmake new --from-voidlinuxbr <pacote>   # comunidade VoidLinuxBR → voidlinuxbr-<pacote>
pkgmake new --from-venom       <pacote>   # Venom Linux           → venom-<pacote>
pkgmake new --from-alpine      <pacote>   # Alpine Linux          → alpine-<pacote>
pkgmake new --from-fedora      <pacote>   # Fedora                → fedora-<pacote>
pkgmake new --from-debian      <pacote>   # Debian                → debian-<pacote>
```

**Core** `D1005` — E já dá para compilar direto?

**Cyber** `D1006` — Aí vem a regra de ouro: todo PKGFILE importado precisa ser revisado antes do build. O próprio pkgmake avisa isso no final de cada importação.

**Core** `D1007` — Anotado: importou, revisou, compilou!

---

## CENA 11 — Importando do Arch e do AUR · `TERMINAL` · ~2 min

**Cyber** `N1101` — Vamos começar pelo Arch, que tem a maior coleção de receitas, contando com o AUR.

💻 **TELA**
```sh
pkgmake new --from-arch figlet
cd arch-figlet
nano PKGFILE
```

**Cyber** `N1102` — Repare nas linhas NOTE em cima do depends e do makedepends. Ali fica a lista original do Arch e, logo abaixo, a lista traduzida para o Void. Se algum nome não existir no Void, o pkgmake avisa no final, para você corrigir.

💻 **TELA**
```sh
pkgmake -s -i
figlet VoidBR
```

**Cyber** `N1103` — O figlet é pequeno e compila em segundos, ótimo para testar. Ele escreve qualquer texto com letras gigantes no terminal. E se o pacote não estiver nos repositórios oficiais do Arch, o pkgmake procura no AUR sozinho. Nesse caso, a pasta se chama aur traço e o nome do pacote.

---

## CENA 12 — Importando do Void e do Venom · `TERMINAL` · ~1 min

**Cyber** `N1201` — Do próprio Void, você pega o template oficial do void-packages.

💻 **TELA**
```sh
pkgmake new --from-void figlet
cd void-figlet
```

**Cyber** `N1202` — E do Venom Linux:

💻 **TELA**
```sh
pkgmake new --from-venom figlet
cd venom-figlet
```

**Cyber** `N1203` — O Venom não separa as dependências de build das de execução. O pkgmake faz isso por você: ferramentas como cmake e ninja vão para o makedepends.

---

## CENA 13 — Importando do Alpine · `TERMINAL` · ~1 min

**Cyber** `N1301` — O Alpine é ótimo porque as receitas dele, os APKBUILDs, são bem parecidas com o PKGFILE.

💻 **TELA**
```sh
pkgmake new --from-alpine figlet
cd alpine-figlet
nano PKGFILE
```

**Cyber** `N1302` — Ele procura nos repositórios main, community e testing, baixa os patches e converte os nomes. Por exemplo, o ncurses-dev do Alpine fica ncurses-devel no Void, e o py3 de algum pacote vira python3. No caso do figlet, repare no source: o patch do Alpine veio junto e é aplicado na função prepare.

---

## CENA 14 — Importando do Fedora · `TERMINAL + CORE` · ~2 min

**Cyber** `N1401` — Do Fedora, o pkgmake lê o arquivo ponto spec e converte as seções de build para shell. Um bom exemplo é o nyancat, o gatinho do arco-íris no terminal.

💻 **TELA**
```sh
pkgmake new --from-fedora nyancat
cd fedora-nyancat
nano PKGFILE
pkgmake -s -i
nyancat
```

**Cyber** `N1402` — Os patches do Fedora vieram junto e são aplicados na função prepare. O que o pkgmake não conseguiu converter fica comentado com NOTE revisar. É só procurar essas linhas.

**Core** `C1401` — Dica: com o xlocate instalado, o pkgmake descobre os pacotes pedidos no formato pkgconfig, que são comuns no Fedora.

---

## CENA 15 — Importando do Debian · `TERMINAL` · ~1 min

**Cyber** `N1501` — Do Debian, ele pega o pacote fonte mais novo, os patches e as dependências de build.

💻 **TELA**
```sh
pkgmake new --from-debian nano
cd debian-nano
nano PKGFILE
```

**Cyber** `N1502` — Um detalhe: o Debian calcula as dependências de execução na hora do build. Por isso o depends costuma vir vazio. Confira e preencha se precisar. Os arquivos control e rules ficam na pasta debian, só para consulta.

---

## CENA 16 — Bônus: build limpo com Docker · `TERMINAL + CORE` · ~1,5 min

**Cyber** `N1601` — Quer compilar sem instalar um monte de dependências no seu sistema? Use o pkgmake-docker. Ele roda o pkgmake dentro de um container Void limpo, usando o mesmo pkgmake ponto conf, e o pacote sai no seu repositório normal.

💻 **TELA**
```sh
pkgmake-docker --help
pkgmake-docker -s
```

**Cyber** `N1602` — Na primeira vez ele cria a imagem, então demora um pouco. Se quiser refazer a imagem depois, use pkgmake-docker traço traço build-image.

**Core** `C1601` — Lembre que o seu usuário precisa estar no grupo docker e o serviço do docker precisa estar rodando. A instalação do pkgmake já cuida disso.

---

## CENA 17 — Encerramento · `ESTÚDIO` · ~1 min

Arquivo: `roteiros/dupla/pkgmake_17_encerramento.txt`.

**Core** `D1701` — Cyber, faz um resumo para eu não esquecer?

**Cyber** `D1702` — Claro, Core. Primeiro, instala o voidbr-pkgmake. Segundo, configura o pkgmake ponto conf, sem esquecer o PKGDEST e o PACKAGER. Terceiro, cria do zero com pkgmake new, ou importa com from arch, from fedora e companhia. Quarto, revisa o PKGFILE e roda pkgmake traço s traço i.

**Core** `D1703` — E se der erro?

**Cyber** `D1704` — Aí roda com o traço v e lê a saída com calma. E se a dúvida continuar, chama a gente no grupo do VoidLinuxBR no Telegram.

**Core** `D1705` — Gostou? Deixa o like e se inscreve no canal!

**Cyber** `D1706` — Até a próxima!

---

## Capítulos do YouTube

Estimativa feita com a duração das falas mais o tempo de tela de cada cena, com as compilações cortadas. Ajuste depois da montagem.

```
00:00 Abertura
00:52 O que é o pkgmake
01:35 pkgmake ou xbps-src?
03:01 Repositórios do VoidBR
05:06 Instalando o pkgmake
07:50 Configurando o /etc/pkgmake.conf
10:29 Primeiro pacote: GNU Hello
13:24 Pacote do GitHub: fastfetch
15:21 Empacotando arquivos seus
17:37 Opções do dia a dia
18:36 Importando de outras distros
19:40 Arch e AUR
21:34 Void e Venom
22:37 Alpine
23:45 Fedora
25:30 Debian
26:31 Bônus: build limpo com Docker
28:10 Encerramento
```

---

## Produção no VoidBR Studio

1. **Vozes.** Na pasta `~/VoidBR`, rode `bash projetos/pkgmake/gerar_vozes.sh`. O script envia ao Edge-TTS só as falas novas ou alteradas do `narracao.txt` e guarda cada uma em `projetos/pkgmake/vozes/`. Confira a pronúncia com `.venv/bin/python projetos/pkgmake/conferir_vozes.py --modelo medium`.
2. **Estúdio.** Renderize os diálogos `pkgmake_00_abertura`, `pkgmake_01_conceito`, `pkgmake_10_importar` e `pkgmake_17_encerramento` pela opção **13**.
3. **VM de gravação.** Use uma VM VoidBR limpa, acessível por SSH com chave (sem senha) e com sudo sem senha para o usuário da gravação. Tire um snapshot antes de começar.
4. **Cenas de terminal.** Cada `projetos/pkgmake/cenas/cenaXX.txt` diz o que digitar e onde entra cada fala. O `scripts/gravar_cena.py` digita tudo sozinho na VM, espera cada comando terminar, responde às perguntas de sim/não e gera `capturas/pkgmake/cenaXX.mp4` **completo**: a tela no visual do Studio, a narração do Cyber (com ele no canto esquerdo na primeira fala) e as dicas do Core no canto direito, com a voz dele.

   Grave as cenas **na ordem**, porque a cena 16 usa a pasta criada na cena 6:

   ```sh
   for c in projetos/pkgmake/cenas/cena*.txt; do
     .venv/bin/python scripts/gravar_cena.py "$c" --ssh voidbr || break
   done
   ```

   Para ver o que uma cena vai fazer sem rodar nada, use `--simular`. Para refazer só o vídeo de uma cena já gravada, sem voltar à VM, rode `.venv/bin/python scripts/terminal_cast.py capturas/pkgmake/cenaXX.cast`.
5. **Avatares.** Os desenhos do Cyber e do Core de cada fala ficam guardados em `capturas/pkgmake/cyber/` e `capturas/pkgmake/core/` (poucos MB cada) e só são refeitos quando a fala muda.
6. **Montagem.** No Kdenlive, junte os diálogos e as cenas na ordem do roteiro. Entram como imagem por cima: a tabela da cena 2 (durante N0203/N0204), a tabela do vinstall na cena 4 (N0403), a tabela de opções da cena 9 (com as falas N0901 e N0902 de `projetos/pkgmake/vozes/`) e a lista de importadores da cena 10.

## Checklist antes de gravar

- [ ] `/etc/pkgmake.conf` com o seu **PACKAGER** (não deixar "John Doe")
- [ ] Chave criada (`pkgmake --gen-key`), ou `SIGNPKG=0` para simplificar
- [ ] Nunca rodar o `pkgmake` no esqueleto do `pkgmake new` sem trocar o PKGFILE
- [ ] Testar antes cada exemplo na VM: hello, fastfetch, ola, figlet (Arch, Void, Venom e Alpine), nyancat (Fedora) e nano (Debian). As pastas e os pacotes de teste são removidos sozinhos pelo bloco `preparar` de cada cena
- [ ] VM com SSH por chave e sudo sem senha para o usuário da gravação
- [ ] Ouvir as falas geradas antes de montar: corrigir no `narracao.txt` as palavras que o TTS pronunciar mal
