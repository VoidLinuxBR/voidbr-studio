#!/usr/bin/env bash
set -euo pipefail
if [[ $# != 2 || -z ${2//[[:space:]]/} ]]; then
  echo 'Uso: voz.sh core|cyber "Texto da fala"' >&2
  exit 2
fi
case "$1" in
  core) ritmo=+0%; tom=+0Hz; filtro='aresample=48000,tremolo=f=35:d=0.25,aecho=0.8:0.95:24:0.17,loudnorm=I=-18:TP=-2:LRA=9' ;;
  cyber) ritmo=+10%; tom=+25Hz; filtro='highpass=f=180,tremolo=f=45:d=0.7,aecho=0.8:0.7:35:0.25' ;;
  *) echo 'Escolha core ou cyber.' >&2; exit 2 ;;
esac
ROOT="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/.." && pwd)"   # pasta do projeto
tts="$ROOT/.venv/bin/edge-tts"
[[ -x "$tts" ]] || tts="$HOME/.venvs/anki-tts/bin/edge-tts"
[[ -x "$tts" ]] || { echo "Não encontrei $tts" >&2; exit 1; }
command -v ffmpeg >/dev/null || { echo 'FFmpeg ausente' >&2; exit 1; }
pasta="$ROOT/audio/$1"
mkdir -p "$pasta"
dest=$(mktemp -d "$pasta/$(date +%Y%m%d_%H%M%S)_XXXXXX")
printf '%s\n' "$2" > "$dest/roteiro.txt"
"$tts" --voice pt-BR-AntonioNeural --rate="$ritmo" --pitch="$tom" \
  --text="$2" --write-media "$dest/original.mp3"
ffmpeg -nostdin -v error -xerror -i "$dest/original.mp3" -af "$filtro" \
  -ar 48000 -ac 1 -c:a pcm_s16le "$dest/$1.wav"
echo "$dest/$1.wav"
