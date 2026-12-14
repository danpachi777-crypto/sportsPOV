#!/bin/zsh
# Start in the extracted project. Set GOAL_PYTHON for a particular Python env.
set -euo pipefail
cd "${0:A:h:h}"
export GOAL_PYTHON="${GOAL_PYTHON:-python3}"
mkdir -p QA Delivery/Edit Delivery/Review
cp Web/Mix.wav Delivery/Edit/Mix.wav
"$GOAL_PYTHON" Scripts/capture.py --samples 8 "$@"
"$GOAL_PYTHON" Scripts/capture.py --samples 8 --poster
ffmpeg -nostdin -v error -y -framerate 60 -i QA/Frames/%04d.jpg -frames:v 834 -an \
  -vf 'scale=in_color_matrix=bt601:in_range=full:out_color_matrix=bt709:out_range=tv,format=yuv444p,setsar=1' \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv \
  -c:v libx264 -preset veryfast -crf 11 -threads 3 QA/master.mp4
Scripts/finish.zsh
Scripts/check.zsh
cp QA/Three-play.jpg Delivery/Review/Play.jpg
cp QA/Three-kick.jpg Delivery/Review/Kick.jpg
cp QA/Three-check.txt Delivery/Review/Check.txt
"$GOAL_PYTHON" Scripts/proof.py
