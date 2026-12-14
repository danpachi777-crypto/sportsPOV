"""Export the packed Three.js animation keys in metres, in pitch coordinates."""
from pathlib import Path
import struct,csv,math
dat=Path('Web/Data')
with open(dat/'squad.bin','rb') as f:
    name,mat,n,m,k=struct.unpack('<96s48s3i',f.read(156))
    assert k==834 and name.startswith(b'Ball')
    f.seek(44*n+4*m,1)
    ball=list(struct.iter_unpack('<10f',f.read(k*40)))
cam=list(struct.iter_unpack('<7f',(dat/'camera.bin').read_bytes()))
tgt=Path('Delivery/Review')
tgt.mkdir(parents=True,exist_ok=True)
with (tgt/'Tracking.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f)
    w.writerow(['フレーム','秒','ボール左右 m','ボール奥行 m','ボール高さ m','視点左右 m','視点奥行 m','視点高さ m','向き °','俯角 °','傾き °','レンズ倍率'])
    for j,(b,c) in enumerate(zip(ball,cam,strict=True)):
        x,y,z=b[1]/100,b[0]/100,b[2]/100
        w.writerow([j]+[f'{v:.5f}' for v in (j/60,x,y,z,*c[:3],*map(math.degrees,c[3:6]),c[6])])
