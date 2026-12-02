#!/usr/bin/env bash
# Temporal: recorta el video elegido, arma un loop sin cortes y genera versiones web.
set -euo pipefail
UA="AltamiranoNosigliaSite/1.0 (https://github.com/ramiroperichon/AltamiranoNosiglia)"
URL="https://upload.wikimedia.org/wikipedia/commons/c/cd/Cascadas_del_Iguaz%C3%BA_en_varios_pisos_escalonadas.webm"
curl -sSfL -A "$UA" -o /tmp/orig.webm "$URL" || curl -sSfL -A "$UA" -o /tmp/orig.webm "$(python3 -c "import json;d=json.load(open('video-candidatas/candidatos.json'));print([x for x in d if x['titulo'].startswith('File:Cascadas del Iguaz')][0]['url'])")"
ffprobe -v error -show_entries stream=width,height,r_frame_rate,duration -of csv=p=0 /tmp/orig.webm
mkdir -p video
INI=9; DUR=14
# Loop: parte1 = [1s,14s] y su último segundo se funde con [0s,1s] -> el final empalma con el inicio.
FILTRO="[0:v]trim=start=${INI}:duration=${DUR},setpts=PTS-STARTPTS,fps=30,eq=saturation=1.08:contrast=1.03,split[a][b];
[a]trim=start=1,setpts=PTS-STARTPTS[p1];[b]trim=end=1,setpts=PTS-STARTPTS[p2];
[p1][p2]xfade=transition=fade:duration=1:offset=$((DUR-2)),format=yuv420p[v]"
ffmpeg -loglevel error -y -i /tmp/orig.webm -filter_complex "$FILTRO" -map "[v]" -an -c:v libx264 -preset slow -crf 18 /tmp/master.mp4
for t in 1080 720; do
  if [ $t = 1080 ]; then W=1920; CRF=24; VCRF=34; else W=1280; CRF=26; VCRF=36; fi
  ffmpeg -loglevel error -y -i /tmp/master.mp4 -vf "scale=${W}:-2:flags=lanczos" -an -c:v libx264 -preset slow -profile:v high -crf $CRF -pix_fmt yuv420p -movflags +faststart video/paisaje-$t.mp4
  ffmpeg -loglevel error -y -i /tmp/master.mp4 -vf "scale=${W}:-2:flags=lanczos" -an -c:v libvpx-vp9 -b:v 0 -crf $VCRF -row-mt 1 -deadline good -cpu-used 2 video/paisaje-$t.webm
done
ffmpeg -loglevel error -y -i /tmp/master.mp4 -frames:v 1 -vf "scale=1920:-2" -q:v 3 video/paisaje-poster.jpg
# Hoja de control del resultado
for k in 0 3 6 9 12; do ffmpeg -loglevel error -y -ss $k -i video/paisaje-720.mp4 -frames:v 1 -vf scale=384:-2 /tmp/c$k.jpg; done
ffmpeg -loglevel error -y -i /tmp/c0.jpg -i /tmp/c3.jpg -i /tmp/c6.jpg -i /tmp/c9.jpg -i /tmp/c12.jpg -filter_complex hstack=inputs=5 video-candidatas/control.jpg
ls -la video
