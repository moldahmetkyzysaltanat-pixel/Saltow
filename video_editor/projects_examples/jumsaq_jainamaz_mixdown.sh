#!/bin/bash
# usage: mixdown.sh video_track.mp4 out.mp4   (run in work/ after mix14.py)
set -e
lufs(){ ffmpeg -hide_banner -i "$1" -af ebur128 -f null - 2>&1 | grep -A3 Summary | awk '/I:/{print $2}'; }
V=$(lufs voice_c.wav); G=$(python3 -c "print(round(-15-($V),2))")
ffmpeg -v error -y -i voice_c.wav -i music_c.wav -i sfx_c.wav -filter_complex "[0]volume=${G}dB[v];[v][1][2]amix=inputs=3:normalize=0,alimiter=limit=0.89:level=false[a]" -map "[a]" -ar 48000 -ac 2 mix_pre.wav
M=$(lufs mix_pre.wav); G2=$(python3 -c "print(round(-14-($M),2))")
ffmpeg -v error -y -i mix_pre.wav -af "volume=${G2}dB,alimiter=limit=0.89:level=false" mix.wav
echo "voice $V music $(lufs music_c.wav) mix $(lufs mix.wav)"
ffmpeg -v error -y -i "$1" -i mix.wav -map 0:v -map 1:a -c:v libx264 -preset slow -crf 18 -maxrate 12M -bufsize 24M -profile:v high -level 4.2 -pix_fmt yuv420p -color_primaries bt709 -color_trc bt709 -colorspace bt709 -c:a aac -b:a 256k -movflags +faststart -shortest "$2"
ffprobe -v error -show_entries format=duration,size -of compact "$2"
