"""Build the football ground, all audience sprites and stadium textures.

Run with PYTHONPATH=Source:Scripts from the GoalThree project root. World coordinates
are in metres, +y upfield. The binary writer stores forward / lateral / height in cm.
"""
from pathlib import Path
import math
import random
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from writer import Writer

X,Y,Z=np.eye(3)
C=52.5*Y
TAU=math.tau
V=lambda *a: np.asarray(a,dtype=float)
rng=np.random.default_rng(7813)
cv2.setNumThreads(1)

def unit(a):
    return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-12)

def rgb(c):
    if isinstance(c,str):
        return np.array(list(bytes.fromhex(c)),dtype=float)/255.
    return np.asarray(c)

def mix(a,b,s):
    return a+(b-a)*s

class Batch:
    """Collect small details by material to keep the number of draw calls low."""
    def __init__(self):
        self.parts=[]
        self.n=0
    def add(self,p,ix,col,normal,uv=None):
        p=np.asarray(p,dtype=np.float32).reshape(-1,3)
        c=np.broadcast_to(rgb(col).reshape(-1,3),p.shape)
        n=np.broadcast_to(np.asarray(normal).reshape(-1,3),p.shape)
        uv=np.zeros((len(p),2),np.float32) if uv is None else np.asarray(uv).reshape(-1,2)
        assert len(uv)==len(p) and np.min(ix)>=0 and np.max(ix)<len(p)
        self.parts.append((p,(np.asarray(ix).reshape(-1,3)+self.n).astype(np.int32),
                           c.astype(np.float32),n.astype(np.float32),uv.astype(np.float32)))
        self.n+=len(p)
    def quad(self,a,b,c,d,col,normal=None,uv=None):
        p=np.stack(np.broadcast_arrays(a,b,c,d),axis=-2).reshape(-1,4,3)
        ix=4*np.arange(len(p))[:,None,None]+np.array([[0,1,2],[0,2,3]])
        if normal is None:
            normal=unit(np.cross(p[:,1]-p[:,0],p[:,3]-p[:,0]))
        n=np.asarray(normal).reshape(-1,3)
        col=rgb(col).reshape(-1,3)
        if len(n)==len(p): n=n.repeat(4,axis=0)
        if len(col)==len(p): col=col.repeat(4,axis=0)
        self.add(p,ix,col,n,uv)
    def strip(self,a,b,col,uv=None,normal=None):
        # Quad strip from a[0] to a[-1], b is its upper/right edge.
        a,b=np.asarray(a),np.asarray(b)
        p=np.stack([a,b],axis=1)
        ix=2*np.arange(len(p)-1)[:,None,None]+np.array([[0,2,3],[0,3,1]])
        if normal is None:
            normal=unit(np.cross(np.gradient(a,axis=0),b-a)).repeat(2,axis=0)
        self.add(p,ix,col,normal,uv)
    def tube(self,a,b,r,col,sides=6):
        # A bank of smooth round tubes, all with identical cross sections.
        a,b=(v.reshape(-1,3) for v in np.broadcast_arrays(a,b))
        length=unit(b-a)
        guide=np.where(abs(length[:,2:])>.93,Y,Z)
        u=unit(np.cross(length,guide))
        v=np.cross(length,u)
        t=np.arange(sides)*TAU/sides
        radial=u[:,None,:]*np.cos(t)[None,:,None]+v[:,None,:]*np.sin(t)[None,:,None]
        p=np.stack((a,b),axis=1)[:,:,None,:]+radial[:,None,:,:]*np.asarray(r).reshape(-1,1,1,1)
        i=np.arange(sides)
        j=(i+1)%sides
        ix=np.stack([i,j,j+sides,i,j+sides,i+sides],axis=1).reshape(-1,3)
        ix=ix[None,:,:]+np.arange(len(a))[:,None,None]*sides*2
        col=rgb(col).reshape(-1,3)
        if len(col)>1: col=col.repeat(sides*2,axis=0)
        self.add(p,ix,col,np.repeat(radial[:,None,:,:],2,axis=1))
    def flush(self,w,name,material='structure',anim=None):
        w.mesh(name,*(np.concatenate(q) for q in zip(*self.parts)),material=material,anim=anim)
        self.parts.clear()
        self.n=0

def save_texture(name,im):
    path=Path('Web/Data/stadium_'+name+'.png')
    temporary=path.with_suffix('.tmp.png')
    im.save(temporary,compress_level=3)
    temporary.replace(path)

def turf_textures():
    # Wrap the grass pile by blending a 160 px overlap along each edge.
    a=cv2.imread('Source/grass.jpg',cv2.IMREAD_GRAYSCALE).astype('f4')
    a=(a-cv2.GaussianBlur(a,(0,0),10)*.67-39.)/32.
    for axis in (0,1):
        b=a.swapaxes(0,axis)
        w=np.linspace(0,1,160,dtype='f4')[:,None]
        b[:160]=mix(b[-160:],b[:160],w*w*(3-2*w))
        a=cv2.resize(b[:-160].swapaxes(0,axis),(2048,2048))
    rng0=np.random.default_rng(111)
    tint=cv2.resize(rng0.standard_normal((116,116),dtype='f4'),a.shape,interpolation=cv2.INTER_CUBIC)
    # Slightly gold grass tips and cooler shaded soil; middle grey modulated by pitch lighting.
    data=np.stack([77+23*a+4*tint,142+24*a+1.5*tint,52+10*a-2*tint],axis=2)
    save_texture('turf',Image.fromarray(np.clip(data,2,255).astype('uint8')))
    del data,tint
    a=cv2.resize(a,(1024,1024),interpolation=cv2.INTER_AREA)
    wear=rng0.random(a.shape,dtype='f4')<.027
    data=np.stack([231+19*a-37*wear,239+15*a-21*wear,223+21*a-57*wear],axis=2)
    save_texture('paint',Image.fromarray(np.clip(data,5,255).astype('uint8')))

def pile_uv(p):
    return np.asarray(p).reshape(-1,3)[:,:2]@np.array([[.178,-.052],[.052,.178]])+.015

def pitch_color(p):
    # Broad cut-and-roll bands matching each penalty box, with smaller changes
    # in blade direction, divots near the six-yard boxes and darker runoff.
    x=p[...,0]; y=np.abs(p[...,1]-52.5)
    s=np.abs(x)
    mul=.904+.094*(np.sin(y*np.pi/6)>.0)+.022*np.cos(.62*x-1)
    mul+=.013*np.sin(2.3*x+.7*y)+.009*np.cos(2.51*y+.5*x)
    mul-=.19*np.clip((s-31)/9,0,1)+.125*np.clip((y-49)/10,0,1)
    wear=np.exp(-((x/3.7)**2+((y-50.9)/1.53)**2))+.21*np.exp(-((x/2.4)**2+((y-41.5)/1.2)**2))
    return np.clip(mul[...,None]*V(.94,.96,1.)+wear[...,None]*V(.07,-.13,-.18),0,1)

def field(w):
    turf_textures()
    # Extra vertices at the change of direction of the mower ensure a crisp boundary.
    x=np.linspace(-41,41,105)
    y=np.unique(np.r_[np.linspace(-8,113,155),52.5+np.r_[np.arange(-9,0),np.arange(1,10)]*6-.024,
                      52.5+np.r_[np.arange(-9,0),np.arange(1,10)]*6+.024])
    xx,yy=np.meshgrid(x,y)
    p=np.stack([xx,yy,0*xx],axis=-1).reshape(-1,3)
    c=pitch_color(p)+rng.normal(0,.016,(len(p),1))
    i=np.arange(len(p)).reshape(len(y),len(x))[:-1,:-1].ravel()
    ix=i[:,None,None]+np.array([[0,1,len(x)+1],[0,len(x)+1,len(x)]])
    w.mesh('Pitch',p,ix,c,normals=Z,uv=pile_uv(p),material='turf')
    paint=Batch()
    def stripe(a,b,z=.003):
        p=V(*a,z); q=V(*b,z)
        d=unit(np.cross(Z,q-p))*.056
        # Broken chalk edge at centimetre scale, never a perfect CAD stripe.
        points=np.linspace(p,q,max(2,int(np.linalg.norm(q-p)/.3)))
        a=points-d*rng.uniform(.94,1.06,(len(points),1))
        b=points+d*rng.uniform(.94,1.06,(len(points),1))
        paint.strip(a,b,'ffffff',normal=Z,uv=pile_uv(np.stack([a,b],axis=1)))
    def arc(p,r,a=0,b=TAU):
        theta=np.linspace(a,b,max(12,int((b-a)*r/.18))+1)
        d=np.stack([np.cos(theta),np.sin(theta),theta*0],axis=-1)
        inner=p+d*(r-.056)
        outer=p+d*(r+.056)
        paint.strip(outer,inner,'ffffff',normal=Z,uv=pile_uv(np.stack([outer,inner],axis=1)))
    def spot(p):
        t=np.linspace(0,TAU,21)
        points=p+.125*np.stack([np.cos(t),np.sin(t),0*t],axis=1)
        ix=np.stack([np.zeros(20,dtype=int),np.arange(1,21),np.arange(2,22)],axis=1)
        points=np.vstack([p,points])
        paint.add(points,ix,'ffffff',Z,pile_uv(points))
    stripe((-34,52.5),(34,52.5))
    arc(C+Z*.004,9.15); spot(C+Z*.005)
    for s in (-1,1):
        a=52.5*(1+s)
        stripe((-34.055,a),(34.055,a))
        stripe((34*s,0),(34*s,105),.004)
        for width,depth in ((20.16,16.5),(9.16,5.5)):
            stripe((-width,a-s*depth),(width,a-s*depth))
            for k in (-1,1): stripe((k*width,a),(k*width,a-s*depth),.004)
        pen=V(0,a-s*11,.005)
        spot(pen)
        d=math.acos(5.5/9.15)
        arc(pen,9.15,-s*math.pi/2-d,-s*math.pi/2+d)
        for k in (-1,1):
            center=math.atan2(-s,-k)
            arc(V(k*34,a,.005),1,center-math.pi/4,center+math.pi/4)
    paint.flush(w,'PaintedLines','paint')

    # Individual bent grass tips along the route, distributed with a wide feather.
    from motion import root
    n=76500
    center=root(rng.uniform(14.,371.,n))
    along=center+rng.normal(0,[1.96,2.60],(n,2))+[.32,1.35]
    p=np.column_stack([along,np.zeros(n)])
    # Allow the stripes to remain clean and clearly visible.
    allowed=(np.abs(p[:,1]-52.5)>.06)&(np.abs(np.linalg.norm(p-C,axis=1)-9.15)>.07)
    allowed&=(np.abs(p[:,1]-88.5)>.06)&(np.abs(p[:,1]-99.5)>.06)&(np.abs(p[:,1]-105)>.06)
    p=p[allowed]; n=len(p)
    a=rng.uniform(0,TAU,(n,1))
    side=rng.uniform(.002,.006,(n,1))*np.column_stack([np.cos(a),np.sin(a),np.zeros(n)])
    lean=rng.normal([.002,.003,.020],[.006,.006,.0045],(n,3))
    side[np.cross(side,lean)[:,2]<0]*=-1
    # Avoid edge-on tip normals after conversion to single-precision centimetres.
    lean+=unit(np.cross(Z,side))*.00018
    tips=np.stack([p-side,p+side,p+lean],axis=1)
    color=pitch_color(p)*rgb('559134')*rng.uniform(.78,1.19,(n,1))
    color=color[:,None,:]*np.array([.76,.83,1.25])[None,:,None]
    # Batches are separate so the renderer can quickly cull unseen patches.
    order=np.argsort(p[:,1])
    for i,ids in enumerate(np.array_split(order,5)):
        w.mesh('Blades%02d'%i,tips[ids],np.arange(3*len(ids)),color[ids].reshape(-1,3),normals=Z,material='structure')

def goals(w):
    frame,flags,net,static=Batch(),Batch(),Batch(),Batch()
    white='f3f6ff'
    for s in (-1,1):
        # Inner clearances 7.32 m x 2.44 m, round 120 mm steel work.
        origin=C+52.5*s*Y
        d=Y*s
        post=origin+2.50*Z
        low=origin+2.78*d+.018*Z
        high=origin+2.13*d+2.5*Z
        half=3.72
        frame.tube(post-X*(half+.06),post+X*(half+.06),.060,white,24)
        frame.tube(low-X*half,low+X*half,.019,'c7cbd5',10)
        for k in (-1,1):
            x=k*half*X
            frame.tube(origin+x,post+x,.060,white,24)
            frame.tube(origin+x+.016*Z,low+x,.021,'e0e4ed',12)
            frame.tube(origin+x,origin+x+.055*Z,.063,'d9dfe8',18)
            frame.tube(post+x+k*X*.058,post+x+k*X*.061,.057,'e2e9f4',16)
            cap=post+x+k*X*.061
            t=np.linspace(0,TAU,25)
            edge=cap+.060*(np.cos(t)[:,None]*Y+k*np.sin(t)[:,None]*Z)
            ids=np.stack([np.arange(24),np.arange(1,25),np.full(24,25)],axis=1)
            frame.add(np.vstack([edge,cap]),ids,white,k*X)
            # Rear stanchion, tension cable, elastics and side retainers.
            foot=origin+d*3.34+X*4.23*k
            stake=foot+3.17*Z
            frame.tube(foot,stake,.033,'27364c',10)
            frame.tube(foot,foot+Z*.34,.057,'1f2b41',10)
            frame.tube(stake,stake-Z*.12,.04,'66758a',10)
            frame.tube(stake,high+x,.008,'b1bac5',5)
            frame.tube(stake,high+x-X*k*.59,.005,'8e9dae',5)
            frame.tube(high+x,low+x,.012,'d7e0ee',6)
            frame.tube(post+x,high+x,.011,'eef1f4',6)
            for i in range(1,10):
                b=origin+x+.25*i*Z
                frame.tube(b+d*.054,b+d*.078,.013,'e1e3eb',5)
        # Anchor the bottom and both side seams. The central slack is included
        # in the actual vertices so the ball can displace a curved sheet.
        x=np.linspace(-half,half,65)
        z=np.linspace(0.,1.,23)
        top=high+x[:,None]*X-(1-(x/half)**2)[:,None]*Z*.058
        bottom=low+x[:,None]*X
        frame.tube(top[:-1],top[1:],.009,'cbd3de',6)
        rear=mix(bottom[None,:,:],top[None,:,:],z[:,None,None])
        rear+=.024*np.sin(z[:,None,None]*math.pi)*(1-(x[None,:,None]/half)**2)*d
        # A tube sweep with shared vertices across all knots prevents cracks
        # when the game side displaces only the scoring goal's rear panel.
        if s==1:
            def braid(grid):
                nr,ns,_=grid.shape
                direction=unit(np.gradient(grid,axis=1))
                u=unit(np.cross(direction,Y))
                v=np.cross(direction,u)
                normals=np.stack((u,v,-u,-v),axis=2)
                base=np.arange(nr*ns*4).reshape(nr,ns,4)
                a=base[:,:-1]; b=np.roll(a,-1,axis=2)
                faces=np.stack((a,b,b+4,a,b+4,a+4),axis=-1)
                net.add(grid[:,:,None,:]+.0057*normals,faces,'d7e1ea',normals)
            braid(rear); braid(rear.transpose(1,0,2))
        else:
            static.tube(bottom,top,.006,'cad6e2',4)
            static.tube(rear[:,0],rear[:,-1],.006,'ccd6e4',4)
        # Side netting and roof sheet use a coarser sweep outside the impact.
        front=post+x[:,None]*X
        whitecord='cdd8e7'
        static.tube(front,top,.0052,whitecord,4)
        g=np.linspace(.05,.95,19)[:,None,None]
        roof=mix(front,top,g)
        static.tube(roof[:,:-1:8],roof[:,8::8],.0052,whitecord,4)
        for k,j in [(-1,0),(1,-1)]:
            sidefront=mix(origin+X*k*half+.018*Z,post+X*k*half,z[:,None])
            static.tube(sidefront[1:-1],rear[1:-1,j],.0054,whitecord,4)
            static.tube(mix(sidefront[0],bottom[j],g),mix(sidefront[-1],top[j],g),.0054,whitecord,4)
        for k in (-1,1):
            foot=origin+X*34*k
            pole=foot+1.59*Z
            frame.tube(foot,pole,.022,white,10)
            frame.tube(pole-Z*.024,pole,.025,'e9edff',10)
            t=np.linspace(0,1,11)[:,None]
            cloth=pole+X*k*(.43*t)+d*(.055*np.sin(8*t))-.06*t*Z
            flags.strip(cloth-Z*(.31+.023*np.sin(9*t)),cloth,'f7e128')
    frame.flush(w,'Goals','frame')
    net.flush(w,'NetTarget','net')
    static.flush(w,'GoalCordage','net')
    flags.flush(w,'CornerFlags','structure')

def audience_texture():
    """A paired sprite atlas. Each pose uses the same clothing, hair and face."""
    atlas=Image.new('RGBA',(2048,2048))
    for pose in (0,1):
        for tile in range(64):
            r=random.Random(81+tile*73)
            outfit=r.choice(['273345','202939','272b3a','23354c','332c31','414654','2d3b4b',
                 '433941','212124','273442','1e222f','2d3339','772838','384763','465268',
                 '4a4643','69737c','1f3546','5b4235','283038','1e2331','a79a8d','313446'])
            if tile%6==0: outfit='e7e6e2'
            fabric=rgb(outfit)
            dark=rgb(r.choice(['252737','242633','182032','303c4d','30353e']))
            hair=rgb(r.choice(['271f22','352827','2d2024','745040','aa8060','a6988d','5d4135','19181c']))
            skin=rgb(r.choice(['e4b69d','d9a385','e8b096','daa081','d8906b','a06348','7c4834','ab7054','ebba9f']))
            scarf=rgb(r.choice(['e1e1dd','d6e0f5','f3f5fa','263d5a','18223e','2d3a50']))
            w=r.randint(21,26); x=r.randint(59,69); y=r.randint(58,68)
            cap=r.random()<.25
            scarfed=r.random()<.46
            beard=r.random()<.19
            long=r.random()<.22
            raised=r.random()<.18 or pose
            cheer_scarf=r.random()<.18
            tile_im=Image.new('RGBA',(128,256))
            g=ImageDraw.Draw(tile_im)
            def tone(c,l=1):return tuple(np.clip(np.asarray(c)*l*255,0,255).astype('int32').tolist())
            def poly(c,*v):g.polygon(v,fill=tone(c))
            def line(c,w,*v):g.line(v,fill=tone(c),width=w,joint='curve')
            def dot(c,x,y,a,b):g.ellipse((x-a,y-b,x+a,y+b),fill=tone(c))
            def box(c,x0,y0,x1,y1):g.rounded_rectangle((x0,y0,x1,y1),radius=5,fill=tone(c))
            # Trousers and coat with a raised collar, seams and fabric highlights.
            for k in (-1,1):
                line(dark*.73,23,(64+k*11,149),(64+k*14,250))
                line(dark,7,(64+k*14,171),(64+k*18,246))
                box(dark*.6,54+k*14,243,73+k*14,252)
            if long: dot(hair,x,y+9,14,23)
            dot(fabric*.65,64,y+21,21,14)
            box(skin*.67,x-7,y+9,x+7,y+25)
            poly(fabric*.76,(64-w,y+26),(50,y+16),(76,y+16),(64+w,y+24),
                    (87,165),(64,169),(40,165))
            poly(fabric,(64-w,y+26),(50,y+16),(64,y+30),(62,161),(41,163))
            line(fabric*1.19,3,(64-w,y+28),(51,y+22),(60,y+27))
            line(fabric*1.08,3,(70,y+22),(82,y+23),(64+w,y+31))
            line(dark*.82,2,(65,y+29),(64,167))
            for j in range(6):
                h=101+10*j
                line(fabric*.72,2,(43,h),(51,h+2),(62,h))
                line(fabric*.61,2,(68,h+1),(79,h+3),(85,h))
            line(fabric*1.21,2,(45,154),(56,137))
            line(fabric*.92,2,(72,137),(83,154))
            if scarfed:
                line(scarf*.87,11,(x-13,y+17),(x-2,y+24),(x+12,y+19))
                line(scarf,9,(x+9,y+22),(x+16,y+59))
                for j in range(4):
                    line(fabric*.6,3,(x+7+j*2,y+26+j*9),(x+14+j*2,y+25+j*9))
            for k in (-1,1):
                if raised:
                    el=(64+k*r.randint(35,50),r.randint(44,69))
                    fist=(64+k*r.randint(16,54),r.randint(7,32))
                    if cheer_scarf:fist=(64+45*k,18)
                else:
                    el=(64+k*r.randint(30,35),y+68)
                    fist=(64+k*r.randint(0,30),r.randint(92,149))
                shoulder=(64+k*w,y+32)
                line(fabric*.68,17,shoulder,el,fist)
                dot(fabric*.75,*shoulder,9,11)
                line(fabric,12,shoulder,el,fist)
                line(fabric*1.20,3,(shoulder[0]-3,shoulder[1]-5),(el[0]-4,el[1]),(fist[0]-3,fist[1]))
                dot(skin*.75,*fist,6,8);dot(skin,fist[0]-2,fist[1]-2,4,5)
            if raised and cheer_scarf:
                line(rgb('ebedff'),11,(16,17),(64,21),(111,17))
                for j in range(4):line(rgb('26345e'),12,(24+j*23,18),(35+j*23,18))
            # Ears, shaded face, mouth, eyes and hair. Heads subtend about
            # 10–25 pixels in the closest end-stand views.
            dot(hair,x,y-2,13,17)
            for k in (-1,1):dot(skin*.84,x+k*11,y+1,2,4)
            dot(skin*.70,x,y+2,11,14)
            dot(skin,x-1,y+1,9,13)
            dot(skin*1.09,x-4,y-1,6,7)
            if beard:dot(hair*1.2,x,y+10,9,7)
            if cap:
                dot(dark*1.8,x,y-12,14,8)
                line(dark*1.2,3,(x-15,y-8),(x+11,y-9))
            else:
                poly(hair,(x-12,y-4),(x-11,y-12),(x+9,y-11),(x+11,y-2),(x+5,y-9))
            for k in (-1,1):
                line(hair,2,(x+3*k,y),(x+7*k,y-1))
                line(hair*.95,1,(x+2*k,y-3),(x+7*k,y-4))
            line(skin*.66,2,(x,y+1),(x-1,y+5),(x+2,y+5))
            dot(rgb('54282a'),x,y+9,3,3 if raised else 1)
            if raised: line(rgb('e8c5ae'),1,(x-2,y+8),(x+2,y+8))
            atlas.paste(tile_im,((tile%16)*128,(tile//16+pose*4)*256))
    ar=np.asarray(atlas).copy()
    # Keep transparent borders the same colour as the silhouettes. This prevents
    # dark fringes in masked mips around the heads of distant spectators.
    matte=ar[:,:,3]
    for i in range(3):
        a=ar[:,:,i]
        fill=cv2.dilate(a,np.ones((7,7),np.uint8))
        a[matte==0]=fill[matte==0]
    save_texture('fans',Image.fromarray(ar))

def ribbon_texture():
    def font(size):
        return ImageFont.truetype('/System/Library/Fonts/Avenir Next Condensed.ttc',size,9)
    # Three independent 24:1 advertising ribbons, with an extra darkened panel
    # behind the attacking goal so the flight and net impact read cleanly.
    im=Image.new('RGB',(4096,1024),'#101c35')
    d=ImageDraw.Draw(im)
    for row,(a,b,c,word1,word2) in enumerate([
        ('#ecf4ff','#111f41','#172951','NORTH   LONDON','MATCH   DAY'),
        ('#132144','#a6c4ee','#23355a','NORTH    LONDON','N 1 7'),
        ('#132448','#4c6284','#162447','N O R T H    L O N D O N','N 1 7'),
        ('#171f31','#c1d0dd','#2b3343','LOWER    TIER','STADIUM')]):
        y=row*256
        d.rectangle((0,y,4095,y+255),a)
        for i in range(2):
            bg,fg=(a,b) if i==0 else (c,b)
            if row==0 and i==1: bg,fg='#d71c49','#fffafc'
            x=i*2048
            d.rectangle((x,y,x+2047,y+255),bg)
            for wing in (0,1):
                for j in range(4):
                    off=x+47+j*45+wing*1688
                    d.polygon([(off,y+202),(off+85,y+54),(off+115,y+54),(off+30,y+202)],fill=fg)
            word=word1 if i==0 else word2
            f=font(161)
            if d.textlength(word,font=f)>1400:f=font(126)
            d.text((x+1024,y+117),word,font=f,anchor='mm',fill=fg,stroke_width=2)
    a=np.array(im)
    a[::4,:,:]=(a[::4,:,:]*.88).astype('uint8')
    a[:,::4,:]=(a[:,::4,:]*.922).astype('uint8')
    save_texture('led',Image.fromarray(a))

# A metre-offset round rectangle with true arclength and inward-facing normals.
# u=0 is the midpoint behind the target goal, u=.25 is the east touchline.
def perimeter(offset):
    return 4*(26.5+46.5)+TAU*(13+offset)

def path(u,offset,z):
    u=np.asarray(u)%1.
    v=u*4
    t=np.where(v%2>=1,1-v%1,v%1)*perimeter(offset)/4
    r=13+offset
    angle=np.clip((t-26.5)/r,0,math.pi/2)
    x=np.minimum(26.5,t)+r*np.sin(angle)
    y=46.5+r*np.cos(angle)-np.maximum(t-26.5-r*math.pi/2,0)
    sx=np.where(v<2,1,-1)
    sy=np.where((v<1)|(v>=3),1,-1)
    point=np.stack([x*sx,y*sy,np.broadcast_to(z,np.shape(t))],axis=-1)+C
    out=np.stack([np.sin(angle)*sx,np.cos(angle)*sy,t*0],axis=-1)
    return point,out

def band(batch,offset,z,offset2,z2,col,segments=192):
    u=np.linspace(0,1,segments+1)
    p=path(u,offset,z)[0]
    q=path(u,offset2,z2)[0]
    batch.strip(p,q,col)

def ribbon(b,offset,z,h,n,row,darken_goal=False):
    # Align both ends of each board to a straight texture cut.
    u=np.linspace(0,1,8*n+1)-.5/n
    p=path(u,offset,z)[0]
    for i in range(n):
        ix=slice(i*8,i*8+9)
        r=2 if darken_goal and i==0 else row
        uv=np.zeros((9,2,2))
        uv[:,:,0]=np.linspace(.002,.998,9)[:,None]
        uv[:,:,1]=(np.array([.975,.025])+r)/4
        b.strip(p[ix],p[ix]+Z*h,'ffffff',uv)

def crowd_motion(group,label):
    # Never show both poses of the same individual on the same frame. The
    # response spreads through twelve groups starting shortly after the goal.
    from motion import start
    seconds=np.arange(834)/60.
    ticks=start+seconds*25.
    reaction=327.7+group*1.01
    h=(ticks-reaction)/25.
    raised=h>=0.
    phase=group*2.398
    anim=np.tile(np.eye(4),(len(h),1,1))
    anim[raised if label=='Crowd' else ~raised,:3,:3]=0.
    anim[:,0,3]=.021*np.sin(2.54*seconds+phase)
    anim[:,1,3]=.014*np.cos(3.53*seconds+phase)
    anim[:,2,3]=.028*np.sin((3.+.097*group)*seconds+phase)
    jump=np.clip(h/.23,0.,1.)
    anim[:,2,3]+=(.163+.023*np.cos(phase))*jump*jump*(3.-2.*jump)
    anim[:,2,3]+=.086*np.sin((11.+.22*group)*h)*jump
    return anim

def bowl(w):
    audience_texture();ribbon_texture()
    lights,structure,ads,stair,glazing=Batch(),Batch(),Batch(),Batch(),Batch()
    ribbon(ads,0,.055,.95,19,0,True)
    band(structure,0,.000,0,.055,'101726')
    band(structure,0,1.005,0,1.09,'161e29')
    band(structure,0,1.09,.24,1.09,'293343')
    band(structure,.23,1.09,.24,0,'121a25')
    band(structure,.235,.024,1.72,.024,'202639')
    band(structure,1.68,0,1.68,1.83,'19233a')
    band(structure,1.665,1.815,1.665,1.875,'89919f')
    band(structure,1.665,1.875,1.85,1.88,'647184')
    u=np.arange(19*9)/(19*9)-.5/19
    post=path(u,-.008,0)[0]
    structure.tube(post+Z*.04,post+Z*1.065,.018,'171924',4)
    u=np.arange(164)/164
    post=path(u,1.665,.59)[0]
    structure.tube(post,post+Z*1.31,.021,'566378',5)
    # Fans sit behind a concrete front barrier. Multiple rake angles and skylit
    # hospitality boxes separate the lower, middle and upper seating decks.
    fan_rows=[]
    tiers=[(1.95,1.08,25,.392,24),(19.42,13.14,11,.493,28),(26.4,21.15,25,.585,32)]
    for idx,(offset,z,rows,rise,sections) in enumerate(tiers):
        back=offset+.745*rows
        crown=z+rise*rows
        band(structure,offset,z-.04,back,crown-.04,'172136')
        band(structure,back,crown-.04,back,crown+3.74,'0a1020')
        band(structure,offset-.30,z-.18,offset-.30,z+.71,'1b2433')
        band(structure,offset-.31,z+.71,offset-.31,z+.755,'8694a2')
        aisle=(np.arange(sections)+.5)/sections
        for j in range(rows):
            radial=offset+.745*j
            stage=z+rise*j
            length=perimeter(radial)
            count=int(length/.539)
            u=(np.arange(count)+rng.uniform(.24,.76,count))/count
            delta=np.abs((u*sections)%1-.5)*length/sections
            gap=.68
            # Allow a tunnel at every second aisle midway up each stand.
            holes=((u*sections).astype(int)%2==0)&(j>=rows//2)&(j<rows//2+4)
            ids=(delta>gap+1.06*holes)&(rng.random(count)>.015)
            u=u[ids]
            n=len(u)
            p,norm=path(u,radial+.18,stage)
            p+=rng.uniform(-.13,.13,(n,1))*norm
            p[:,2]+=rng.uniform(-.075,.045,n)-.09
            # Bias faces towards the centre of play to keep end-on views wide.
            direction=unit(p-V(-5.,61.,0.))
            direction[:,2]=0
            right=unit(np.cross(unit(.62*norm+.38*direction),Z))
            fan_rows.append((p,right))
            # Stair treads, pale nosings and openings to the vomitories.
            for k in range(2):
                a=radial+k*.3725
                h=stage+k*rise*.5
                l,r=aisle-gap/length,aisle+gap/length
                p0,p1=path(l,a,h)[0],path(r,a,h)[0]
                p2,p3=path(r,a+.3725,h+rise*.5+.021)[0],path(l,a+.3725,h+rise*.5+.021)[0]
                stair.quad(p0,p1,p2,p3,'424854')
                stair.quad(p3-Z*.052,p2-Z*.052,p2,p3,'8a8b83')
            if j==rows//2:
                q,norm=path(aisle[::2],radial+.17,stage)
                right=np.cross(norm,Z)
                q-=norm*.085
                left=q-1.51*right; rightedge=q+1.51*right
                stair.quad(left,rightedge,rightedge+Z*2.19,left+Z*2.19,'080d18')
                stair.tube(left,left+2.24*Z,.069,'4c5560',5)
                stair.tube(rightedge,rightedge+2.24*Z,.069,'4c5560',5)
                stair.quad(left+2.13*Z,rightedge+2.13*Z,rightedge+2.32*Z,left+2.32*Z,'4e5664')
                q+=1.91*Z-norm*.013
                lights.quad(q-right*.31,q+right*.31,q+right*.31+Z*.154,q-right*.31+Z*.154,'6db798')
        if idx==2:continue
        # Overhanging terrace fascias, lit hospitality glass and handrail.
        nose=tiers[idx+1][0]-.36
        level=tiers[idx+1][1]-.06
        band(structure,nose,level-1.40,nose,level+.02,'111c30')
        band(structure,nose,level+.02,nose+.74,level+.02,'152234')
        band(structure,nose+3.65,level-1.81,nose,level-1.40,'293246')
        ribbon(ads,nose-.02,level-1.29,1.075,24+idx*4,1)
        for height,color in [(-1.39,'536577'),(-.15,'88939e')]:
            band(structure,nose-.056,level+height,nose-.056,level+height+.072,color)
        band(lights,nose-.05,level-.069,nose-.05,level-.004,'b6d7ff')
        count=248+idx*32
        u=np.linspace(0.,1.,count+1)
        bars=path(u,nose+.134,level)[0]
        structure.tube(bars,bars+Z*.71,.019,'3e4b55',4)
        for t in (0,1):
            # Horizontal louvres reflect stadium lights above the crowd.
            base=path(u,back-.27,level-1.94+.21*t)[0]
            colors=rgb('9cadc5')*rng.uniform(.19,.73,(count,1))
            glazing.quad(base[:-1],base[1:],base[1:]+Z*.158,base[:-1]+Z*.158,colors)
    structure.flush(w,'SeatingBowl')
    stair.flush(w,'Aisles')
    glazing.flush(w,'HospitalityGlass','accent')
    ads.flush(w,'Ribbons','led')
    lights.flush(w,'ConcourseLighting','accent')

    p,right=(np.vstack(items).astype('f4') for items in zip(*fan_rows))
    del fan_rows
    count=len(p)
    # Translate each group as a whole for inexpensive crowd motion. Each cheering
    # member has the identical seed, so faces and team colours never change.
    print('Supporters',count)
    for group,ids in enumerate(np.array_split(rng.permutation(count),12)):
        n=len(ids)
        base=p[ids]
        width=right[ids]*rng.uniform(.499,.568,(n,1))
        height=Z*rng.uniform(2.05,2.29,(n,1))
        normal=np.cross(Z,right[ids])*-1
        cols=np.clip(1.-base[:,2:]*.007, .68,1)*rng.uniform(.74,1.07,(n,1))*V(.91,.968,1.)
        cols*=rng.uniform(.91,1.054,(n,3))
        tile=rng.integers(0,64,n)
        flip=rng.choice([-1,1],n)
        uv=np.zeros((n,4,2))
        uv[:,:,0]=((tile%16)[:,None]+.5+.49*flip[:,None]*[-1,1,1,-1])/16.
        uv[:,:,1]=((tile//16)[:,None]+[.994,.994,.006,.006])/8.
        for label in ('Crowd','Cheer'):
            fans=Batch()
            fans.quad(base-width,base+width,base+width+height,base-width+height,cols,normal,uv)
            fans.flush(w,'%s%02d'%(label,group),'fans',anim=crowd_motion(group,label))
            uv[:,:,1]+=.5

def roof(w):
    roof,lights,strip=Batch(),Batch(),Batch()
    band(roof,45.38,35.56,45.38,46.17,'101827')
    band(roof,-4.04,31.04,-4.04,32.2,'182238')
    band(roof,-4.04,31.04,-3.42,31.04,'435262')
    band(strip,-4.06,31.74,-4.06,31.78,'86addb')
    band(roof,-4.06,32.04,-4.06,32.18,'526477')
    # Radial roof sections, shadow reveals, and triangulated girder webs.
    steps=np.linspace(-4,45.5,17)
    heights=np.linspace(32.18,46.15,17)+np.sin(np.linspace(0,math.pi,17))*1.3
    for j in range(16):
        a,b=steps[j:j+2]; h,k=heights[j:j+2]
        band(roof,b,k,a,h,('485568' if j%2 else '384458') if j<6 else ('354050' if j%2 else '293346'))
        band(roof,a,h-.124,a,h,'141f31')
    n=88
    u=np.arange(n)/n
    # Bracing and clerestory above the rear rows.
    a=path(u,45.04,38.04)[0]
    b=path(u,45.04,45.68)[0]
    roof.tube(a,b,.158,'374355',6)
    roof.tube(a,np.roll(b,1,axis=0),.087,'273448',5)
    roof.tube(b,np.roll(a,1,axis=0),.087,'273448',5)
    for i in range(5):
        z=39.91+.38*i
        band(roof,45.23,z,45.23,z+.205,'344258')
    band(strip,45.,39.77,45.,39.832,'435472')
    tip=path(u,-3.945,31.32)[0]
    back=path(u,45.18,45.37)[0]
    middle=path(u,17.55,31.99)[0]
    for a,b in [(tip,back),(tip,middle),(middle,back)]:
        roof.tube(a,b,.124,'1d293c',6)
    for i in range(1,12):
        s=i/12
        top=mix(tip,back,s)
        bottom=mix(tip,middle,2*s+.1) if i<6 else mix(middle,back,(s-.5)*2+.065)
        roof.tube(top,bottom,.079,'455263',4)
        if i%2==0:
            roof.tube(top,np.roll(top,1,axis=0),.066,'223144',4)
    # Separate luminous panels, reflectors, black louvres, horizontal safety bars.
    u=(np.arange(32)+.5)/32
    banks,out=path(u,-4.12,30.92)
    right=np.cross(out,Z)
    up=unit(Z-.43*out)
    roof.quad(banks-2.65*right-1.03*up,banks+2.65*right-1.03*up,banks+2.65*right+.14*up,banks-2.65*right+.14*up,'202737')
    for k in (-1,1):
        base=banks+k*2.32*right
        roof.tube(base+Z*.74,base-.97*up,.056,'343f55',5)
    for row in range(3):
        offset=up*(-.946+.346*row)
        for i in range(12):
            a=banks+offset+(i-5.5)*.429*right-out*.051
            col=rgb('ebf6ff')*rng.uniform(.72,1.13,(len(a),1))
            lights.quad(a-.174*right,a+.174*right,a+.174*right+.27*up,a-.174*right+.27*up,col)
        a=banks+offset-.035*up-out*.028
        roof.tube(a-2.61*right,a+2.61*right,.023,'738291',4)
    roof.flush(w,'Canopy')
    lights.flush(w,'Floodlights','light')
    strip.flush(w,'RoofLights','accent')

def sidelines(w):
    # Pitchside broadcast rigs, telephoto lenses, low field microphones and
    # hi-vis stewards keep the end lines grounded without cluttering gameplay.
    gear=Batch()
    def solid(center,u,v,z,col):
        a,b,c,d=center-u-v,center+u-v,center+u+v,center-u+v
        for i,j in [(a,b),(b,c),(c,d),(d,a)]:
            gear.quad(i-z,j-z,j+z,i+z,col)
        gear.quad(a+z,b+z,c+z,d+z,col)
        gear.quad(d-z,c-z,b-z,a-z,col)
    def oval(c,r,col,res=6):
        t=np.arange(res+1)*TAU/res
        previous=None
        for h in (-1,-.62,.12,.79,1):
            p=c+r*(Z*h+np.sqrt(1-h*h)*(np.cos(t)[:,None]*X+np.sin(t)[:,None]*Y))
            if previous is not None:
                if abs(h)==1 or np.ptp(previous[:,0])<1e-6:
                    lid,perimeter_pts=(p,previous) if abs(h)==1 else (previous,p[::-1])
                    ix=np.stack([np.arange(res),np.arange(1,res+1),np.full(res,res+1)],axis=1)
                    v=np.vstack([perimeter_pts,lid[:1]])
                    gear.add(v,ix,col,unit((v-c)/(r*r)))
                else:gear.strip(previous,p,col,normal=unit((np.stack([previous,p],axis=1)-c)/(r*r)))
            previous=p
    for s in (-1,1):
        for k in (-1,1):
            # Cameras are behind the playing area, off the net posts, and
            # aimed diagonally down the goal line towards the oncoming play.
            positions=[4.8,7.75,12.1,17.9,24.7] if s==1 else [5.5,10.1,18.4]
            for j,x in enumerate(positions):
                base=C+Y*(57.24+.47*rng.random())*s+X*(x+rng.uniform(-.4,.3))*k
                n=unit(C+Y*45*s-base)
                side=np.cross(n,Z)
                cam=base+rng.uniform(.54,.86)*Z
                for phi in np.arange(3)*TAU/3:
                    foot=base+.35*(math.cos(phi)*X+math.sin(phi)*Y)
                    gear.tube(foot,cam,.022,'1c2330',5)
                solid(cam,.16*side,.225*n,.115*Z,'252a36')
                lens=cam+.225*n
                gear.tube(lens,lens+.31*n,.092,'c6c5c0',10)
                gear.tube(lens+.074*n,lens+.117*n,.095,'1b242d',10)
                gear.tube(lens+.28*n,lens+.436*n,.102,'151c27',10)
                gear.tube(lens+.422*n,lens+.425*n,.087,'40506e',10)
                solid(cam+.115*Z-.09*n,.087*side,.057*n,.029*Z,'303747')
                if j%2:
                    p=base-.43*n+.025*side
                    oval(p+Z*.58,V(.225,.184,.324),'344256')
                    oval(p+Z*.90,V(.103,.104,.135),'b78970')
                    oval(p+Z*.99,V(.12,.109,.084),'172230')
                    for side_sign in (-1,1):
                        gear.tube(p+Z*.72+side*.156*side_sign,cam+.143*side*side_sign,.064,'2b3544',6)
                        gear.tube(p+Z*.4+side*.104*side_sign,p+n*.26+side*.184*side_sign+Z*.11,.087,'1e2a37',6)
                if j in (1,3):
                    p=base+n*.45+side*k*1.15
                    gear.tube(p,p+Z*.34,.023,'1e2837',6)
                    oval(p+Z*.348,V(.106,.13,.105),'737a81')
                    gear.tube(p,p+n*.31,.016,'242b38',5)
            for x in [6.55,15.8,23.9]:
                pos=C+Y*59.95*s+X*x*k
                jacket='de8c23' if x>20 else 'c1cc27'
                oval(pos+Z*1.14,V(.25,.161,.37),jacket)
                gear.tube(pos+Z*1.083,pos+Z*1.16,.232,'d1d6c8',8)
                for sign in (-1,1):
                    gear.tube(pos+X*.19*sign+Z*1.32,pos+X*.261*sign+Z*.91,.074,'272e3a',6)
                oval(pos+Z*1.566,V(.107,.109,.129),'ba8c73')
                oval(pos+Z*1.646,V(.116,.131,.084),'252d3a')
    gear.flush(w,'PitchSide')

def main():
    w=Writer('stadium_build')
    field(w)
    goals(w)
    bowl(w)
    roof(w)
    sidelines(w)
    w.close()
    for ext in ('.bin','.json'):
        Path('Web/Data/stadium_build'+ext).replace('Web/Data/stadium'+ext)
    print('Meshes',len(w.info),'vertices',sum(m[2] for m in w.info),'triangles',sum(m[3] for m in w.info))
    print('Web/Data/stadium.bin',round(Path('Web/Data/stadium.bin').stat().st_size/1e6,2),'MB')

if __name__=='__main__':main()
