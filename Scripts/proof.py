"""Confirm frame provenance, sequential numbering, track alignment and levels."""
import csv, hashlib, struct
from pathlib import Path
from PIL import Image
import numpy as np

root=Path(__file__).resolve().parents[1]
data=root/'Web/Data'
qa=root/'QA'
review=root/'Delivery/Review'
frames=qa/'Frames'
with (data/'squad.bin').open('rb') as fd:
    name,kind,n,k,keys=struct.unpack('<96s48siii',fd.read(156))
    assert name.startswith(b'Ball') and keys==834
    fd.seek(n*44+k*4,1)
    ball=np.fromfile(fd,dtype='<f4',count=8340).reshape(834,10)[:,[1,0,2]].astype('f8')*.01
camera=np.fromfile(data/'camera.bin',dtype='<f4').reshape(834,7)
with (review/'Tracking.csv').open(encoding='utf-8-sig') as f:
    report=np.array(list(csv.reader(f))[1:],float)
assert np.max(abs(report[:,2:5]-ball))<.000006
assert np.max(abs(report[:,5:8]-camera[:,:3]))<.000006
goal=int(np.argmax(ball[:,1]-.111>105))
assert goal==736
hashes=set()
prev=None
for i in range(834):
    path=frames/('%04d.jpg'%i)
    hashes.add(hashlib.sha256(path.read_bytes()).digest())
    with Image.open(path) as pic:
        assert pic.size==(1080,1920) and pic.format=='JPEG'
        pic.draft('L',(128,228))
        a=np.array(pic.convert('L').resize((90,160))).astype('i2')
        assert 25<a.mean()<215 and a.std()>12, i
        if prev is not None: assert np.mean(abs(a-prev))>.1, i
        prev=a
assert len(hashes)==834
lines=['独走　Three.js r180　描画の照合結果','',
       'Web/scene.js から 1080×1920 の連番を出力。各コマを時間と画素位置をずらして8回描画。',
       '0000.jpg 〜 0833.jpg の全834枚を読み込み、寸法、輝度、隣り合うコマの変化を確認。',
       '全834枚の SHA-256 はすべて異なります。',
       'ボールとカメラの位置は全834コマで Tracking.csv と一致。丸め誤差は各軸0.000006 m未満。',
       '右足のシュートは701コマ。ボールの後端がゴールラインを越えた最初のコマは736。フレーム番号は0から始まります。']
if (qa/'Render.log').is_file():
    lines+=['','描画環境と進捗']+(qa/'Render.log').read_text().split('視聴用')[0].replace(str(root)+'/','').splitlines()
(review/'Render.txt').write_text('\n'.join(lines)+'\n')
print('\n'.join(lines[:7]))
