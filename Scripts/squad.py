"""Bake the POV, rolling ball and independent articulated runners for Three.js.
From the project root: PYTHONPATH=Source:Scripts python Scripts/squad.py
All exported positions start in metres in the tracking coordinate system.
"""
from pathlib import Path
import sys
from math import cos, sin, pi, sqrt
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import shapes as sh
import motion as mt
from motion import V, X, Y, Z, unit
from pose import pose
from writer import Writer

OUT = Path('Web/Data')
TIMES = mt.start + np.arange(834) * (25.0 / 60)
WHITE = np.ones(3)
CREWS = [(0, 7)] + [(p.team, p.num) for p in mt.players]
PRIMARY = ['edf1f6', '8f1c3b', '364258', '151b27', '21cdb9']
PIPING = ['162442', '92cfed', 'efff5b', 'a6b0c0', '122852']


def save(tex, label):
    array = np.clip(np.rint(tex), 0, 255).astype(np.uint8)
    if array.ndim == 2:
        array = np.repeat(array[:, :, None], 3, axis=2)
    Image.fromarray(array).save(OUT / ('squad_' + label + '.png'), compress_level=3)


def grid(w, h):
    return (np.arange(w, dtype='f4')[None, :] + .5)/w, (np.arange(h, dtype='f4')[:, None] + .5)/h


def fabric():
    rng = np.random.default_rng(301)
    u, v = grid(512, 512)
    x, y = 2*pi*u, 2*pi*v
    # Fine ribbed compression weave and shallow diagonal folds.
    warp = np.sin(89*x + .32*np.sin(11*y))
    weft = np.cos(84*y + np.sin(6*x))
    knits = (warp*weft)*3 + warp*4
    folds = 3*np.sin(3*x + 11*y + 2*np.cos(x*5)) + 3*np.cos(y*5 + 3*np.sin(3*x + y))
    save(247 + knits + folds + rng.normal(0, 1.6, knits.shape), 'cloth')
    save(250 + rng.normal(0, 3.6, knits.shape) + 1.4*np.sin(7*x)*np.sin(8*y), 'skin')
    # Grip ribs across the striking surface. The leather backstay wraps around the heel.
    boot = 247 + 5*np.sin(73*x + np.cos(5*y))
    boot += 2.2*np.sin(132*y + np.cos(4*x))
    boot -= 14*(v > .673)*(np.sin(17*x - 24*y) > .56)
    panel = np.minimum(u,1-u)
    boot -= 38*(v < .22-.27*panel)
    boot -= 51*(abs(v - .235 + .27*panel) < .005)
    boot -= 22*(abs(v - .255 + .27*panel) < .005)
    boot -= 51*(abs(panel - .315 - .046*np.cos(2*y)) < .01)
    save(boot, 'boot')


def number_font(size):
    for file, index in [
        ('/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf', 0),
        ('/System/Library/Fonts/Avenir Next Condensed.ttc', 8),
        ('DejaVuSans-Bold.ttf', 0)
    ]:
        try:
            return ImageFont.truetype(file, size, index)
        except OSError:
            pass
    return ImageFont.load_default(size)


TILE_W, TILE_H, PAD = 512, 256, 12
TW, TH = TILE_W-2*PAD, TILE_H-2*PAD


def jersey(team, n):
    base = np.array(sh.bytes2(PRIMARY[team]))
    piping = np.array(sh.bytes2(PIPING[team]))
    ink = '#162440' if team in [0,4] else '#fbf9f3'
    trim = '#' + PIPING[team]
    u, v = grid(TW, TH)
    x, y = u*2*pi, v*2*pi
    side_dist = np.abs(np.abs(u-.5)-.25)
    # Compression panels, a tonal jacquard knit and a folded hem.
    m = .99 + .013*np.cos(25*x + np.sin(3*y)) + .012*np.sin(123*x)*np.sin(82*y)
    m += .015*np.sin(5*y+2*np.sin(5*x+y)) + .014*np.sin(3*x+11*y)
    m -= .11*(v>.923) + .03*(v>.951)
    m -= .21*(side_dist < .019+.012*np.cos(y))
    m -= .075*((np.cos(61*x)*np.sin(53*y) > .67) & (v>.22) & (v<.91))
    tex = base*m[:,:,None]
    edge = np.abs(side_dist - (.013 + .009*np.cos(y)))
    tex[edge < .0026] = piping*.92
    tex[(side_dist < .021) & (v<.11)] = piping*.85
    if team in (2,4):
        tex[(np.sin(8*y-2*np.cos(4*x)) > .55)] *= .78
    tex[abs(v-.965)+u*0<.004] *= .77
    im = Image.fromarray(np.clip(tex,0,255).astype('uint8'))
    draw = ImageDraw.Draw(im)
    # The longitudinal seam runs down the centre back so numerals wrap.
    if n:
        for cx in [0,TW]:
            draw.text((cx,TH*.46),str(n),fill=ink,font=number_font(144),anchor='mm',
                      stroke_width=1,stroke_fill=ink)
            draw.rounded_rectangle([cx-12,20,cx+12,23],1,fill=trim)
        draw.text((TW*.5,TH*.475),str(n),fill=ink,font=number_font(61),anchor='mm')
    else:
        for x0 in (192,265):
            draw.rectangle([x0,57,x0+29,83],fill='#232939',outline='#424859')
            draw.line([x0,65,x0+29,65],fill='#5d6475')
    # Original miniature embroidered shield, stitched edge and angled chest bars.
    x0, y0 = round(.578*TW), round(.249*TH)
    def shield(w,h,c):
        draw.polygon([(x0-w,y0-h),(x0+w,y0-h),(x0+w,y0+3),
                      (x0+w-2,y0+h-3),(x0,y0+h),(x0-w+2,y0+h-3),(x0-w,y0+3)],c)
    shield(11,14,'#f4cb6c')
    shield(9,12,'#172440')
    draw.polygon([(x0-7,y0+1),(x0+7,y0-6),(x0+7,y0),(x0-5,y0+6)],trim if team==1 else '#f4f6f5')
    draw.ellipse((x0-5,y0-8,x0-2,y0-5),'#ffe097')
    for j in range(2):
        a=round(.421*TW)+j*8
        draw.polygon([(a-7,y0+4),(a+1,y0-3),(a+6,y0-3),(a-2,y0+4)],fill=ink)
    return np.asarray(im)


def kit_atlas():
    atlas = np.full((2048,2048,3),255,np.uint8)
    for i, (team, n) in enumerate(CREWS):
        x0 = i%4*TILE_W
        y0 = i//4*TILE_H
        a = np.pad(jersey(team,n), ((0,0),(PAD,PAD),(0,0)), mode='wrap')
        atlas[y0:y0+TILE_H,x0:x0+TILE_W] = np.pad(a, ((PAD,PAD),(0,0),(0,0)),mode='edge')
    save(atlas,'kit')


def ball_texture():
    # Truncated icosahedron. Top three nearest symmetry axes define a hexagon.
    # For a pentagon the first axis dominates both other axes by a fixed ratio.
    phi=(1+sqrt(5))/2
    axes=np.array([np.roll([0,i,k*phi],j) for j in range(3)
                   for i in [-1,1] for k in [-1,1]],dtype='f4')
    axes=sh.norm(axes)
    a1=sh.norm(np.cross(axes,Y.astype('f4')))
    a2=np.cross(axes,a1)
    c=1/sqrt(5)
    ratio=(1+2*c)/(2+c)
    W,H=2048,1024
    u,v=grid(W,H)
    tex=np.empty((H,W,3),np.uint8)
    rng=np.random.default_rng(1706)
    for y0 in range(0,H,32):
        elev=pi*(v[y0:y0+32]-.5)
        points=np.stack(np.broadcast_arrays(np.cos(elev)*np.sin(2*pi*u),
                        -np.cos(elev)*np.cos(2*pi*u),np.sin(elev)),axis=-1)
        scores=points@axes.T
        nearest=np.argmax(scores,axis=2)
        scores.sort(axis=2)
        d0,d1,d2,d3=(scores[:,:,i] for i in (-1,-2,-3,-4))
        pen=(ratio*d0-d1)/sqrt(1+ratio*ratio-2*ratio*c)
        seam=np.where(pen>0,pen,np.minimum(-pen,(d2-d3)/sqrt(2-2*c)))
        # Chevrons follow the fivefold rotational symmetry within each panel.
        x=(points*a1[nearest]).sum(axis=2)
        y=(points*a2[nearest]).sum(axis=2)
        rim=np.sqrt(x*x+y*y)
        f=np.arctan2(y,x)*5+.8
        q=.58*rim+.42*(.281-pen)
        p=q+.027*np.sin(f)
        rgb=np.empty(points.shape,dtype='f4')
        rgb[:]=[255,231,19]
        rgb[(q<.229)]=[34,23,69]
        rgb[(q<.18)]=[74,59,197]
        rgb[(q<.149)]=[29,21,64]
        rgb[(q<.112) & (np.cos(f+.3)>.77)]=[70,63,195]
        rgb[(q<.051)]=[27,23,58]
        rgb[(q<.024)]=[250,230,30]
        rgb[(p>.269) & (p<.366) & (np.sin(f-.32)>.35)]=[37,23,74]
        rgb[(p>.297) & (p<.348) & (np.sin(f-.32)<.03)]=[255,121,23]
        rgb[(abs(p-.392)<.013)]=[230,67,22]
        rgb[(abs(p-.421)<.0048)]=[57,39,115]
        relief=(1-.51*np.exp(-(seam/.0076)**2)+.10*np.exp(-((seam-.012)/.006)**2))
        micro=.016*np.sin(points[:,:,0]*610)*np.cos(points[:,:,1]*610)+rng.normal(0,.009,q.shape)
        tex[y0:y0+32]=np.clip(rgb*(relief+micro)[:,:,None],0,255).astype('uint8')
    save(tex,'ball')


source_hand, source_shoe = sh.hand, sh.shoe


def hand(mesh, s, skin, keeper, pov, detail):
    if not (pov or keeper):
        source_hand(mesh, s, skin, keeper, pov, detail)
        return
    tone = sh.rgb('ecff74' if keeper else skin)
    palm = sh.rgb('eff7d6' if keeper else 'e8a37f')
    # Local +y on the hand is dorsal. Thumbs are on opposite sides of the wrist.
    mesh.loft([(-.018,.025,.016),(0,.031,.022),(.021,.035,.024),
               (.038,.041,.024),(.056,.044,.022),(.073,.045,.021),
               (.087,.044,.020),(.097,.038,.016),(.105,.025,.010),
               (.109,.002,.002)],tone,2,n=20)
    mesh.sphere([s*.022,-.013,.043],[.021,.015,.035],palm,2,n=16)
    if keeper:
        mesh.loft([(-.021,.036,.027),(-.015,.038,.03),(.018,.038,.03)],'222938')
        mesh.loft([(-.016,.0385,.0305),(-.007,.0385,.0315)],'ecff64')
        mesh.sphere([0,.017,.055],[.037,.012,.038],'17233e',n=16)
        for k in [-1,0,1]:
            mesh.tube(V(.012*k,.028,.038),V(.012*k,.026,.076),.003,'eaff67',n=8)
    def digit(start, directions, radii, thumb=False):
        # Tangents along the phalanges and skin rings continuous over both joints.
        points=[start]
        for d in directions:
            points.append(points[-1]+d)
        b=unit(directions[-1])
        points.extend([points[-1]+b*radii[-1]*.7,points[-1]+b*radii[-1]])
        rs=list(radii)+[radii[-1]*.73,.0004]
        circumference=np.linspace(0,2*pi,15)
        circles=[]
        shades=[]
        for j,c in enumerate(points):
            axis=unit(points[min(j+1,len(points)-1)]-points[max(j-1,0)])
            lateral=unit(np.cross(Y,axis))
            dorsal=unit(np.cross(axis,lateral))
            mat=sh.basis(lateral,dorsal,axis)
            normals=lateral*np.sin(circumference[:,None])-dorsal*np.cos(circumference[:,None])
            circles.append(c+rs[j]*normals)
            soft=(.5+.5*np.cos(circumference)[:,None])
            color=tone*(1-soft)+palm*soft
            if j in (2,4):
                color=color*(.88 if not keeper else .61)
            shades.append(color)
        mesh.grid(np.array(circles),np.array(shades),2)
        nail=points[-3]+dorsal*rs[-3]*.90-b*.002
        if keeper:
            mesh.sphere(nail, [.009,.003,.011], '29324b', n=10, mt=mat)
        else:
            mesh.sphere(nail, [.007 if thumb else .0056,.0016,.0075],
                        'efb89c', 2, n=14, mt=mat)
    for i,length in enumerate([.065,.079,.086,.078]):
        x=s*(i-1.5)*.021
        origin=V(x,.003,.083-(.010 if i==0 else 0))
        radius=(.0139 if keeper else .0114)*[.88,1,1.05,1][i]
        if not keeper:
            mesh.sphere(origin+V(0,.009,.003),[radius,.009,.016],tone*.987,2,n=12)
        curl=.17 if keeper else .61
        if not keeper:
            curl+=[.23,.14,.04,-.07][i]
        angles=[curl*k for k in (.23,.49,.63,1.12,1.35,1.62)]
        delta=[V(x*.044,-sin(a)*length*k,cos(a)*length*k)
               for a,k in zip(angles,[.29,.15,.06,.19,.07,.24])]
        digit(origin,delta,np.array([1.08,1,.96,.99,.87,.84,.77])*radius)
    digit(V(s*.026,.001,.033),
          [V(s*.017,-.005,.016),V(s*.01,-.006,.016),V(s*.005,-.01,.012),
           V(s*.001,-.009,.012),V(-s*.002,-.006,.009),V(-s*.004,-.007,.009)],
          np.array([.019,.017,.015,.014,.013,.013,.011])*(1.18 if keeper else 1),True)


def shoe(mesh, s, team, number, pov, detail):
    source_shoe(mesh,s,team,number,pov,detail)
    # Padded heel counter, collar stitching and contrasting eyelets.
    mesh.loft([(.025,.046,.052,0,-.005),(.042,.043,.047,0,-.004),
               (.054,.039,.041),(.057,.033,.033)],'1c2843',n=16)
    mesh.loft([(.047,.042,.046),(.051,.042,.045)],
              'd4ff6a' if pov else 'd6dce6',n=16)
    if not detail:
        return
    for side in [-1,1]:
        for j in range(6):
            y=.038+.013*j
            z=.044-.0088*j
            mesh.sphere([side*.0185,y,z],[.0045,.005,.0039],'1c293e',n=8)
        for j in range(4):
            y=.111+.017*j
            z=.01-.0025*j
            mesh.tube(V(side*.032,y,z-.008),V(side*.013,y+.019,z),.0015,'748e63',n=6)
    mesh.sphere([0,-.071,-.013],[.028,.009,.031], '24304c',n=12)


def camera():
    result=[]
    for t in TIMES:
        xyz,yaw,down,roll=mt.eye(t)
        mag=1.055-.221*mt.smooth(311,330,t)+.081*mt.smooth(343,366,t)
        result.append([*xyz,yaw,down,roll,mag])
    return np.array(result)


def player_tracks(player, bones):
    tracks = np.zeros((len(bones), len(TIMES), 3, 4), dtype=np.float64)
    for i,t in enumerate(TIMES):
        if player and not player.early<=t<=player.late:
            continue
        transforms=pose(t,player)[0]
        tracks[:,i]=[transforms[k] for k in bones]
    return tracks


def dress(i,bone,v):
    uv=v[:,9:11].copy()
    rgb=v[:,6:9].copy()
    tags=v[:,11]
    x,y,z=v[:,:3].T
    u,h=uv.T
    skin=tags==2
    rgb[skin] *= [.999,.976,.949]
    if bone=='chest':
        # Other components on this bone use an unprinted neutral patch for vertex colours.
        jersey_mask=(tags>=10) | ((tags==1) & (i==0))
        rgb[jersey_mask]=WHITE
        uv[jersey_mask,0]=(i%4*TILE_W + PAD + u[jersey_mask]*TW)/2048
        uv[jersey_mask,1]=(i//4*TILE_H + PAD + (1-h[jersey_mask])*TH)/2048
        uv[~jersey_mask]=[.5,.94]
        rgb[skin]*=.91
        return 'kit',uv,rgb
    if bone.startswith('shoe'):
        rgb[tags==4]*=(.88+.12*np.clip((z[tags==4]+.06)*24,0,1))[:,None]
        uv[tags!=4]=[.22,.52]
        return 'boot',uv,rgb
    if bone=='head':
        # Under the chin, cheekbones and hairline.
        d=np.abs(x)
        shade=1-.14*np.exp(-((z+.109)/.024)**2)-.11*np.exp(-((z-.055)/.017)**2)
        shade-=.14*np.exp(-((z+.006)/.013)**2-((d-.033)/.018)**2)
        rgb[skin]*=shade[skin,None]
        rgb[tags==5]*=(.86+.09*np.sin(u[tags==5]*70+h[tags==5]*22))[:,None]
        return 'skin',uv,rgb
    if bone.startswith('hand'):
        rgb*=(.91+.09*np.clip(z*19,0,1))[:,None]
        return 'skin' if CREWS[i][0]!=2 else 'cloth', uv, rgb
    if bone.startswith('arm') and i and CREWS[i][0]!=2:
        rgb*=(.925+.075*np.clip(z*6,0,1))[:,None]
        return 'skin',uv,rgb
    if bone.startswith('shin'):
        rgb*=(.89+.11*np.clip((1-z)*6,0,1))[:,None]
    if bone.startswith('thigh'):
        rgb*=(.73+.27*np.clip((z+.15)*3.5,0,1))[:,None]
    if bone.startswith('bicep'):
        rgb*=(.8+.20*np.clip((z+.15)*5,0,1))[:,None]
    return 'cloth',uv,rgb


def write_ball(writer):
    mesh=sh.Mesh(96)
    mesh.bone('ball')
    mesh.sphere(V(0,0,0),[mt.R]*3,WHITE,6)
    v,tx=mesh.finish()
    frames=[]
    for t in TIMES:
        # The reference linearly interpolates adjacent spin matrices. Remove
        # the submillimetre shear so the ball stays round under interpolated transforms.
        a,_,b=np.linalg.svd(mt.spin(t))
        frames.append(sh.tr(mt.ball(t),a@b))
    writer.mesh('Ball',v[:,:3],tx.reshape(-1,3),WHITE,v[:,3:6],v[:,9:11],'ball',np.array(frames))


def write_player(writer,i,player):
    team,num=CREWS[i]
    prefix='Hero' if player is None else f'Runner{team}_{num:02}'
    mesh=sh.athlete(team,num,player is None,True)
    tracks=player_tracks(player,mesh.bones)
    points,f=mesh.finish()
    f=f.reshape(-1,3)
    owners=points[f[:,0],12]
    for k,bone in enumerate(mesh.bones):
        ids=np.flatnonzero(points[:,12]==k)
        assert len(ids)==ids[-1]-ids[0]+1
        v=points[ids]
        faces=f[owners==k]-ids[0]
        name=prefix+'_'+bone.replace('-1','L').replace('1','R')
        mat,uv,rgb=dress(i,bone,v)
        writer.mesh(name,v[:,:3],faces,rgb,v[:,3:6],uv,mat,tracks[k])
    print(prefix, len(mesh.bones),len(points),'vertices',flush=True)


def main():
    if '--geometry-only' not in sys.argv:
        fabric()
        kit_atlas()
        ball_texture()
    writer=Writer('squad')
    writer.camera(camera())
    write_ball(writer)
    sh.hand,sh.shoe=hand,shoe
    try:
        for i,player in enumerate([None]+mt.players):
            write_player(writer,i,player)
    finally:
        sh.hand,sh.shoe=source_hand,source_shoe
    writer.close()


if __name__=='__main__':
    main()
