#!/usr/bin/env bash
# Обложканы (10 сек) негізгі видеоның алдына жалғау: 0.4 сек жұмсақ ауысу.
# Қолдануы: join_cover.sh <cover.mp4> <main.mp4> <out.mp4>
set -euo pipefail
C=$1; M=$2; O=$3
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$C")
OFF=$(python3 -c "print(round($D - 0.4, 3))")
ffmpeg -y -v error -i "$C" -i "$M" -filter_complex \
  "[0:v]fps=30,format=yuv420p[v0];[1:v]fps=30,format=yuv420p[v1];[v0][v1]xfade=transition=fade:duration=0.4:offset=$OFF[v];\
   [0:a]aresample=48000[a0];[1:a]aresample=48000[a1];[a0][a1]acrossfade=d=0.4[a]" \
  -map "[v]" -map "[a]" -c:v libx264 -b:v 11M -maxrate 14M -bufsize 20M -preset medium -pix_fmt yuv420p \
  -c:a aac -b:a 256k -ar 48000 -movflags +faststart "$O"
