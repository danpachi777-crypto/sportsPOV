#!/bin/zsh
# Inspect the two exported MP4s, report measured levels and generate review sheets.
set -euo pipefail
root=${0:A:h:h}
cd "${GOAL_WORKDIR:-$root}"
python_bin="${GOAL_PYTHON:-python3}"
kit="$root/Scripts/check_reel.py"
mkdir -p QA
(
for f in Delivery/Goal_Three.mp4 Delivery/Edit/Goal_Three_Clean.mp4; do
  "$python_bin" "$kit" "$f"
  "$python_bin" - "$f" <<'PY'
import json
from pathlib import Path
import re
import subprocess
import sys

src = Path(sys.argv[1])
streams = json.loads(subprocess.check_output([
    'ffprobe','-v','error','-of','json','-show_streams',str(src)
]))['streams']
v,a = streams
assert v['codec_type']=='video' and a['codec_type']=='audio'
assert v['nb_frames']=='834' and v['avg_frame_rate']=='60/1'
assert v['field_order']=='progressive' and v['color_range']=='tv'
for track in streams:
    assert float(track['start_time']) == 0
    assert abs(float(track['duration']) - 13.9) < .001
print('[OK] 834コマ、映像と音声はともに0秒開始、13.900秒終了。')
rate = int(v['bit_rate']) / 1e6
print(f"映像 {rate:.2f} Mbps、音声 {int(a['bit_rate'])/1000:.1f} kbps、ファイルサイズ {src.stat().st_size / 1e6:.2f} MB")
if src.name == 'Goal_Three.mp4':
    assert 121000 < int(a['bit_rate']) < 136000
    if not (12 <= rate <= 16):
        print('視聴用の実測平均ビットレートは目安の12～16 Mbpsを外れています。画質を確認してください。')
meter = subprocess.run([
    'ffmpeg','-nostdin','-hide_banner','-nostats','-xerror','-i',str(src),'-map','0:a:0',
    '-af','loudnorm=I=-16:TP=-1:LRA=11:print_format=json','-f','null','-'
], capture_output=True, text=True, check=True)
values = json.loads(re.search(r'\{[^{}]*"input_i"[^{}]*\}', meter.stderr)[0])
peak = float(values['input_tp'])
assert peak <= -1 and -24 <= float(values['input_i']) <= -10
print(f"[OK] AACデコード後の測定値  {values['input_i']} LUFS、最大 {peak:.2f} dBTP")
print()
PY
done
"$python_bin" - <<'PY'
from PIL import Image
cover = Image.open('Delivery/Cover.jpg')
cover.load()
assert cover.format == 'JPEG' and cover.size == (1080,1920)
print('[OK] カバー JPEG 1080 × 1920')
PY
) 2>&1 | tee QA/Three-check.txt

# Decode the full deliverable once, retaining one sheet of the play and one of the shot.
frames="eq(n,0)+eq(n,31)+eq(n,100)+eq(n,167)+eq(n,237)+eq(n,312)+eq(n,385)+eq(n,390)+eq(n,490)+eq(n,562)+eq(n,635)+eq(n,682)+eq(n,701)+eq(n,715)+eq(n,730)+eq(n,736)+eq(n,744)+eq(n,752)+eq(n,789)+eq(n,833)"
graph="[0:v]split=2[a][b];[a]select='$frames',scale=216:384,tile=5x4:padding=2:color=black[play];[b]select='between(n,696,706)+eq(n,714)',scale=324:576,tile=4x3:padding=2:color=black[kick]"
ffmpeg -y -nostdin -v error -xerror -threads:v 2 -i Delivery/Goal_Three.mp4 -filter_complex_threads 2 -filter_complex "$graph" \
  -map '[play]' -frames:v 1 -q:v 2 -update 1 QA/Three-play.jpg \
  -map '[kick]' -frames:v 1 -q:v 2 -update 1 QA/Three-kick.jpg
[[ -s QA/Three-play.jpg && -s QA/Three-kick.jpg ]]
