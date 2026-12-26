#!/bin/bash
# bash boy/strip.sh <out folder> <left folder> <middle folder>: F251-276, all 26 frames, left | middle | upload. Fixed crop, so the head motion stays visible
# <out>/normal.mp4 (25 fps, played 4 times), <out>/half.mp4 (12.5 fps, played 2 times), <out>/frames-1.png and frames-2.png (every frame as a picture, 13 per sheet)
W="$(cd "$(dirname "$0")/.." && pwd -W)"; cd "$W"; o=$1 a=$2 b=$3; c=${CROP:-440,255,250,250}; IFS=, read u v w h <<< "$c"
mkdir -p "$o/f"; for i in $(seq 251 276); do
  # the scene pictures are 2160 high and start at film place 415,240, so one film point is two of theirs
  ffmpeg -v error -y -i $a/$i.png -i $b/$i.png -i ref/$i.png -filter_complex "[0]crop=$((w*2)):$((h*2)):$(((u-415)*2)):$(((v-240)*2))[a];[1]crop=$((w*2)):$((h*2)):$(((u-415)*2)):$(((v-240)*2))[b];[2]crop=$w:$h:$u:$v,scale=$((w*2)):-1:flags=lanczos[c];[a][b][c]hstack=3" -frames:v 1 "$o/f/$i.png" || exit 1
done
ffmpeg -v error -y -stream_loop 3 -framerate 25 -start_number 251 -i "$o/f/%03d.png" -c:v libx264 -crf 10 -preset slow -pix_fmt yuv420p -r 25 "$o/normal.mp4"
ffmpeg -v error -y -stream_loop 1 -framerate 25/2 -start_number 251 -i "$o/f/%03d.png" -c:v libx264 -crf 10 -preset slow -pix_fmt yuv420p "$o/half.mp4"
f=(); for i in $(seq 251 263); do f+=("$o/f/$i.png"); done; bash tile.sh "$W/$o/frames-1.png" 3 660 "${f[@]}"
f=(); for i in $(seq 264 276); do f+=("$o/f/$i.png"); done; bash tile.sh "$W/$o/frames-2.png" 3 660 "${f[@]}"
for m in normal half; do ffprobe -v error -count_frames -show_entries stream=nb_read_frames,r_frame_rate,width,height -of csv=p=0 "$o/$m.mp4"; done
