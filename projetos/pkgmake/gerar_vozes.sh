#!/usr/bin/env bash
# VoidBR • pkgmake — gera as vozes do vídeo a partir do narracao.txt
#
#   bash projetos/pkgmake/gerar_vozes.sh              gera só as falas novas ou alteradas
#   bash projetos/pkgmake/gerar_vozes.sh N0401 C0301  refaz só essas falas
#   bash projetos/pkgmake/gerar_vozes.sh --lista      só mostra as durações, sem gerar nada
#
# Cada fala vira projetos/pkgmake/vozes/<código>_<personagem>.wav (48 kHz, mono),
# com o texto usado ao lado (.txt). As falas são enviadas ao Edge-TTS (online)
# pelo scripts/voz.sh, com os mesmos perfis de voz do Core e do Cyber.
set -euo pipefail

P="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" && pwd)"   # projetos/<vídeo>
ROOT="$(cd "$P/../.." && pwd)"                                   # pasta do projeto
TXT="$P/narracao.txt"
VOZES="$P/vozes"
cd "$ROOT" || { echo "Não encontrei $ROOT" >&2; exit 1; }
[[ -f $TXT ]] || { echo "Falta $TXT" >&2; exit 1; }
mkdir -p "$VOZES"

LISTA=0; declare -A SO=()
for a in "$@"; do
  case $a in
    --lista) LISTA=1 ;;
    [DNC][0-9][0-9][0-9][0-9]) SO[$a]=1 ;;
    *) echo "Argumento inválido: $a" >&2; exit 2 ;;
  esac
done

ids=(); papeis=(); textos=(); pend=()
while IFS='|' read -r id papel texto; do
  [[ -z ${id// } || $id == \#* ]] && continue
  [[ $id =~ ^[DNC][0-9]{4}$ && ( $papel == core || $papel == cyber ) && -n $texto ]] ||
    { echo "Linha inválida no narracao.txt: $id|$papel|…" >&2; exit 1; }
  ids+=("$id"); papeis+=("$papel"); textos+=("$texto")
  base="$VOZES/${id}_$papel"
  if (( ${#SO[@]} )); then
    [[ -n ${SO[$id]:-} ]] && pend+=($(( ${#ids[@]} - 1 )))
  elif [[ ! -s $base.wav || ! -f $base.txt || "$(cat "$base.txt")" != "$texto" ]]; then
    pend+=($(( ${#ids[@]} - 1 )))
  fi
done < "$TXT"

if (( ! LISTA && ${#pend[@]} )); then
  echo "${#pend[@]} fala(s) para gerar:"
  for i in "${pend[@]}"; do echo "  ${ids[$i]}  ${papeis[$i]}"; done
  read -r -p "Enviar ao Edge-TTS? [s/N] > " r
  [[ ${r,,} == s ]] || { echo 'Cancelado.'; exit 0; }
  n=0
  for i in "${pend[@]}"; do
    n=$((n+1)); id=${ids[$i]}; papel=${papeis[$i]}; texto=${textos[$i]}
    printf '[%d/%d] %s %s\n' "$n" "${#pend[@]}" "$id" "$papel"
    saida=$(bash scripts/voz.sh "$papel" "$texto" | tail -n1)
    [[ -s $saida ]] || { echo "Falha ao gerar $id" >&2; exit 1; }
    cp -f "$saida" "$VOZES/${id}_$papel.wav"
    printf '%s\n' "$texto" > "$VOZES/${id}_$papel.txt"
    # O voz.sh guarda cada fala numa pasta própria em audio/; aqui ela não é necessária.
    pasta=$(dirname "$saida")
    [[ $pasta == "$ROOT/audio/$papel/"* ]] && rm -rf -- "$pasta"
  done
elif (( ! LISTA )); then
  echo 'Todas as falas já estão geradas.'
fi

# Durações, para montar a linha do tempo e conferir o tamanho do vídeo.
echo
printf '%-7s %-6s %7s\n' 'Código' 'Voz' 'Segundos'
declare -A soma=([D]=0 [N]=0 [C]=0); falta=0
for i in "${!ids[@]}"; do
  f="$VOZES/${ids[$i]}_${papeis[$i]}.wav"
  if [[ -s $f ]]; then
    d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$f")
    # Formata pelo awk: o printf do bash segue o locale (vírgula) e recusa "14.088".
    awk -v a="${ids[$i]}" -v b="${papeis[$i]}" -v d="$d" 'BEGIN{printf "%-7s %-6s %7.1f\n",a,b,d}'
    t=${ids[$i]:0:1}; soma[$t]=$(awk -v a="${soma[$t]}" -v b="$d" 'BEGIN{print a+b}')
  else
    printf '%-7s %-6s %7s\n' "${ids[$i]}" "${papeis[$i]}" 'falta'; falta=$((falta+1))
  fi
done
echo
awk -v d="${soma[D]}" -v n="${soma[N]}" -v c="${soma[C]}" 'BEGIN{
  printf "Diálogos no estúdio  %5.1f min\nNarração no terminal %5.1f min\nDicas do Cyber        %5.1f min\nTotal de fala        %5.1f min\n",d/60,n/60,c/60,(d+n+c)/60}'
(( falta )) && echo "Faltam $falta fala(s)."
exit 0
