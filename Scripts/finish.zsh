#!/bin/zsh
# Build the Three.js release, a clean editing copy, and a cover from the new render.
set -euo pipefail
source_dir=${0:A:h}
root="$source_dir:h"
cd "${GOAL_WORKDIR:-$root}"
python_bin="${GOAL_PYTHON:-python3}"
mkdir -p QA/Title Delivery/Edit
master=QA/master.mp4
mix=Delivery/Edit/Mix.wav
work=QA/Title
for f in "$master" "$mix" QA/post.png; do
  [[ -s "$f" ]] || { print -u2 "入力が見つかりません  $f"; exit 1; }
done
"$python_bin" "$source_dir/titles.py" "$work"
"$python_bin" - "$master" "$mix" <<'PY'
import json, subprocess, sys

def stream(path):
    return json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-of', 'json', '-show_streams', path
    ]))['streams'][0]

master, audio = map(stream, sys.argv[1:])
assert (master['width'],master['height']) == (1080, 1920)
assert master['avg_frame_rate'] == '60/1' and master['nb_frames'] == '834'
assert master['pix_fmt'] == 'yuv444p' and master['color_space'] == 'bt709'
assert audio['sample_rate'] == '48000' and audio['channels'] == 2
assert abs(float(audio['duration']) - 13.9) < .001
PY
threads=${GOAL_THREADS:-4}
ff=(ffmpeg -y -nostdin -hide_banner -loglevel error -stats -filter_threads 2 -filter_complex_threads 2)
# Composite the transparent type over a separately rendered Three.js still.
"${ff[@]}" -i QA/post.png -i "$work/type.png" \
  -filter_complex 'overlay=format=rgb,format=yuvj444p' -q:v 1 -frames:v 1 -update 1 "$work/Cover.jpg"
# Preserve the Rec.709 matrix during the title and chroma conversion.
filters="[1:v]format=rgba,fade=t=out:st=1.08:d=0.25:alpha=1,scale=out_color_matrix=bt709:out_range=tv,format=yuva444p[tl];[0:v][tl]overlay=x=108:y=280:eof_action=pass:format=yuv444:enable='lt(t,1.34)',format=yuv420p,setsar=1[video]"
video=(-c:v libx264 -profile:v high -level:v 4.2 -pix_fmt yuv420p -threads:v "$threads" -colorspace:v bt709 -color_primaries:v bt709 -color_trc:v bt709 -color_range:v tv -x264-params colorprim=bt709:transfer=bt709:colormatrix=bt709 -r:v 60 -fps_mode:v cfr)
view=("${video[@]}" -preset "${GOAL_PRESET:-medium}" -g 120 -b:v 15400k -maxrate:v 20M -bufsize:v 24M -passlogfile "$work/stats")
mp4=(-bsf:v h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0 -movflags +faststart+write_colr -c:a aac -ar 48000 -ac 2)
inputs=(-threads:v 2 -i "$master" -loop 1 -framerate 60 -t 1.5 -i "$work/intro.png")
print "視聴用  1 / 2"
"${ff[@]}" "${inputs[@]}" -filter_complex "$filters" -map "[video]" "${view[@]}" -pass 1 -an -f null /dev/null
print "視聴用  2 / 2"
"${ff[@]}" "${inputs[@]}" -i "$mix" -filter_complex "$filters" -map "[video]" -map 2:a:0 \
  "${view[@]}" -pass 2 "${mp4[@]}" -b:a 128k -metadata title="独走 ｜ 背番号7の視点（Three.js・CG再現）" "$work/Goal_Three.mp4"
print "編集用  文字なし"
"${ff[@]}" -threads:v 2 -i "$master" -i "$mix" -map 0:v:0 -map 1:a:0 -vf 'format=yuv420p,setsar=1' \
  "${video[@]}" -preset "${GOAL_CLEAN_PRESET:-fast}" -crf 14 -g 30 "${mp4[@]}" -b:a 256k \
  -metadata title="独走 ｜ 背番号7の視点（Three.js・CG再現・文字なし）" "$work/Goal_Three_Clean.mp4"
mv -f "$work/Goal_Three.mp4" Delivery/Goal_Three.mp4
mv -f "$work/Goal_Three_Clean.mp4" Delivery/Edit/Goal_Three_Clean.mp4
mv -f "$work/Cover.jpg" Delivery/Cover.jpg
print "動画と表紙を書き出しました。"
