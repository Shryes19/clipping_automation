#!/bin/bash
# usage: rend.sh in out "line1" "line2" [preview_sec]
in=$1; out=$2; l1=$3; l2=$4; pv=$5
F=/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf
T1=$(mktemp); T2=$(mktemp); printf "%s" "$l1" > $T1; printf "%s" "$l2" > $T2
vf="scale=1112:-2,crop=1080:1920,eq=saturation=1.06,drawbox=x=60:y=150:w=960:h=230:color=white@0.95:t=fill,drawtext=fontfile=$F:textfile=$T1:fontsize=62:fontcolor=black:x=(w-tw)/2:y=185,drawtext=fontfile=$F:textfile=$T2:fontsize=62:fontcolor=0xE62429:x=(w-tw)/2:y=275"
if [ -n "$pv" ]; then ffmpeg -v error -y -ss $pv -i "$in" -vf "$vf,scale=360:-1" -frames:v 1 "$out"; else
ffmpeg -v error -y -i "$in" -vf "$vf" -c:v libx264 -preset veryfast -crf 23 -pix_fmt yuv420p -c:a aac -b:a 160k -movflags +faststart "$out"; fi
