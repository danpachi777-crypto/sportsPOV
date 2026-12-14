from motion import *
from functools import lru_cache
def rgb(h):return np.array(bytes2(h))/255.
def bytes2(h):return list(bytes.fromhex(h))
White='f3f6f7'; Navy='13203c'; Claret='8c1d3d'; Ice='8ccde7'; Slate='32384a'; Gold='e9ff48'
def basis(x,y,z):return np.stack((x,y,z),1)
def frame(r,d,z=Z):return basis(r,d,z)
def segment(a,b,ref=Y):
 z=unit(b-a);x=unit(np.cross(ref,z));y=np.cross(z,x)
 return basis(x,y,b-a)
def tr(p,m):return np.column_stack([m,p])
def ell(p,m,s):return tr(p,m*np.array(s))
def swing(q):return rot(X*q)
def turn(q):return rot(-Z*q)
def side(q):return rot(Y*q)
def norm(a):return a/np.maximum(1.e-9,np.linalg.norm(a,axis=-1,keepdims=True))
class Mesh:
 def __init__(self,N=16):self.m=[];self.f=[];self.size=0;self.bones=[];self.N=N
 def bone(self,n):self.idx=len(self.bones);self.bones.append(n)
 def grid(self,pos,col,tag=0,uv=None,ns=None,alpha=1):
  h,w,_=pos.shape
  if ns is None:
   du=np.roll(pos,-1,axis=1)-np.roll(pos,1,axis=1)
   du[:,0]=du[:,-1]=pos[:,1]-pos[:,-2]
   ns=norm(np.cross(du,np.gradient(pos,axis=0)))
  if uv is None:uv=np.stack(np.meshgrid(np.linspace(0,1,w),np.linspace(0,1,h)),-1)
  a=np.empty((h,w,14),np.float32);a[:,:,:3]=pos;a[:,:,3:6]=ns;a[:,:,6:9]=rgb(col) if isinstance(col,str) else col;a[:,:,9:11]=uv;a[:,:,11]=tag;a[:,:,12]=self.idx;a[:,:,13]=alpha
  self.m.append(a.reshape(-1,14))
  v=(np.arange((h-1)*w).reshape(h-1,w)[:,:-1]+self.size).reshape(-1,1)
  self.f.append((v+[0,1,w,1,w+1,w]).ravel());self.size+=w*h
 def loft(self,rows,col,tag=0,n=None,wr=0,fn=None):
  z,rx,ry,ox,oy=np.array([list(k)+[0]*(5-len(k)) for k in rows],float).T[:,:,None]
  t=np.linspace(0,2*pi,(n or self.N)+1)[None,:]
  l=(z-z.min())/(max(1e-6,np.ptp(z)))
  rr=1+wr*(.45*np.cos(7*t+6*l)+.45*np.sin(13*t-3*l)+.5*np.sin(4*t+l*9))
  x=rx*np.sin(t)*rr+ox;y=-ry*np.cos(t)*rr+oy
  arr=np.stack(np.broadcast_arrays(x,y,z),-1)
  if fn is not None:arr=fn(arr)
  self.grid(arr,col,tag,np.stack(np.broadcast_arrays(t/(2*pi),l),-1))
 def sphere(self,p,s,col,tag=0,n=None,mt=None):
  n=n or self.N
  a=np.linspace(-1.569,1.569,n//2+2)[:,None];t=np.linspace(0,2*pi,n+1)[None,:]
  v=np.stack(np.broadcast_arrays(np.cos(a)*np.sin(t),-np.cos(a)*np.cos(t),np.sin(a)),-1)
  q=v*s;ns=norm(v/np.array(s))
  if mt is not None:q=q@mt.T;ns=ns@mt.T
  self.grid(q+p,col,tag,ns=ns)
 def tube(self,p1,p2,r,col,tag=0,n=7):
  d=unit(p2-p1);a=unit(np.cross(d,X if abs(d[0])<.9 else Y));b=np.cross(d,a)
  t=np.linspace(0,2*pi,n+1)[:,None];ns=np.cos(t)*a+np.sin(t)*b
  self.grid(np.array([p1+ns*r,p2+ns*r]),col,tag,ns=ns)
 def finish(self):
  return np.concatenate(self.m),np.concatenate(self.f).astype('i4')
def shoe(m,s,team,num,pov,detail):
 sole='25304a'
 clr=Gold if team==2 else ('c2f075' if pov else ['ff6740','111426','eae8d6','55ceeb','161821','f48260','080c11'][num%7])
 # rings along the length of the boot
 def toe(A):return A[:,:,[0,2,1]]*[1,1,-1]
 rings=[(-.085,.006,.015,0,.017),(-.078,.03,.041,0,.019),(-.06,.041,.057,0,.017),(-.026,.046,.062,0,.012),(.005,.047,.069,0,.009),(.031,.047,.062,0,.015),(.065,.045,.052,-.003*s,.023),(.103,.049,.043,-.002*s,.031),(.14,.054,.037,-.001*s,.036),(.174,.05,.031,-.006*s,.04),(.198,.041,.025,-.011*s,.043),(.215,.026,.017,-.013*s,.045),(.223,.009,.007,-.014*s,.046),(.224,.001,.001,-.014*s,.046)]
 m.loft(rings,clr,4,fn=toe)
 m.loft([(y,w*1.018,.009,dx,.068-.019*max(0,(y-.164)/.06)**2) for y,w,h,dx,z in rings],sole,fn=toe)
 if detail:
  for side0 in (-1,1):
   for i in range(3):
    t=.155-.012*i
    m.tube(V(.042*side0,t-.023,-.016),V(.028*side0,t+.031,-.018),.002,Navy)
  for y in [-.055,-.015,.10,.14,.18]:
   for x in [-1,1]:m.tube(V(x*.027,y,-.068),V(x*.027,y,-.087),.007,'959a84',0,6)
  for i in range(7):
   y=.039+i*.013;z=.047-i*.009
   for side0 in (-1,1):
    m.tube(V(.018*side0,y,z+.000),V(0,y+.007,z+.004),.0033,Navy)
    m.tube(V(.021*side0,y,z-.006),V(0,y-.007,z+.009),.0028,'486058')
  for i in range(3):
   for sign in (-1,1):
    m.tube(V(sign*.045,.016*i-.014,.007),V(sign*.047,.016*i+.028,-.059),.004,sole)
def hand(m,s,skin,keeper,pov,detail):
 color='f5fcac' if keeper else skin
 m.loft([(-.018,.022,.017),(0,.032,.023),(.025,.039,.024),(.06,.046,.023),(.09,.046,.02),(.103,.033,.016),(.111,.01,.006)],color,2,n=12)
 if detail:
  for i,l in enumerate([.068,.083,.088,.078]):
   x=s*(i-1.5)*.021
   p=V(x,.002,.088-(.012 if i==0 else 0))
   r=.0126 if keeper else .0105
   for j,a in enumerate(([.12,.36,.58] if keeper else [.4,1.19,1.85] if not pov else [.21,.68,1.05])):
    q=p+V(x*.13,-sin(a)*l*[.46,.31,.23][j],cos(a)*l*[.46,.31,.23][j])
    m.tube(p,q,r,color,n=8);m.sphere(q,[r,r,r],color,n=8);p=q;r*=.91
   if pov:m.sphere(p+V(0,.006,.004),[.006,.003,.0065],'eac0a9',n=8,mt=swing(.6))
  p=V(.029*s,0,.034)
  for q in (V(.055*s,-.012,.069),V(.059*s,-.03,.09),V(.055*s,-.043,.11)):
   m.tube(p,q,.014,color,n=9);m.sphere(q,[.014]*3,color,n=8);p=q
 else:m.sphere([0,0,.109],[.045,.028,.044],color,n=7)
 if keeper:
  m.loft([(-.02,.036,.029),(.014,.038,.03)],Slate);m.loft([(-.014,.037,.03),(-.005,.037,.03)],Gold)
def face(m,num,skin,hair,detail):
 # cheek, brow, philtrum and eye socket relief in head coordinates
 def sculpt(q):
  x,y,z=q.transpose(2,0,1);e=np.abs(x)
  def g(x0,z0,rx,rz):return np.exp(-((e-x0)/rx)**2-((z-z0)/rz)**2)
  y+=np.clip(15*y,0,1)*(.006*g(.043,-.032,.031,.024)+.005*g(.03,.012,.025,.011)-.005*g(.033,-.006,.023,.011)+.006*g(.0,-.072,.032,.018)+.003*g(0,-.096,.024,.01)+.008*g(.0,-.023,.011,.036))
  return q
 m.loft([(-.122,.008,.019,0,.047),(-.117,.029,.035,0,.046),(-.11,.045,.054,0,.03),(-.094,.059,.066,0,.019),(-.084,.067,.076,0,.011),(-.076,.07,.08,0,.008),(-.065,.073,.082,0,.007),(-.056,.075,.085,0,.004),(-.041,.078,.09,0,.002),(-.03,.08,.092),(-.016,.08,.092),(-.005,.079,.092),(.006,.08,.093),(.016,.081,.094),(.034,.081,.096),(.049,.08,.095),(.08,.074,.081),(.103,.053,.068),(.117,.016,.022)],skin,2,n=36 if detail else 10,fn=sculpt)
 for s in [-1,1]:
  m.sphere([s*.08,-.005,-.019],[.014,.018,.028],skin,2,n=10)
  if detail:
   yaw=turn(s*.33)
   m.sphere([s*.032,.084,-.005],[.016,.005,.0048],'ded1c1',n=14,mt=yaw)
   m.sphere([s*.031,.088,-.005],[.005,.002,.0046],'372820',n=10)
   m.sphere([s*.03,.09,-.004],[.003,.001,.0036],'151619',n=8)
   m.tube(V(s*.017,.091,-.001),V(s*.038,.086,.0005),.0018,'4b3029')
   m.tube(V(s*.038,.086,.0005),V(s*.049,.08,-.002),.0016,'694534')
   m.tube(V(s*.012,.098,.008),V(s*.038,.089,.013),.0038,hair)
   m.tube(V(s*.038,.089,.013),V(s*.054,.076,.012),.0032,hair)
   m.sphere([s*.083,.003,-.019],[.009,.012,.018],'b4725b',n=7)
   m.sphere([s*.076,.02,.019],[.007,.023,.031],hair,n=10)
   m.tube(V(0,.097,-.074),V(s*.012,.095,-.073),.0035,'9c5644')
   m.tube(V(s*.012,.095,-.073),V(s*.026,.088,-.074),.0028,'8e4c39')
   m.tube(V(0,.098,-.074),V(s*.024,.090,-.075),.0017,'482927')
   m.tube(V(0,.096,-.078),V(s*.017,.092,-.077),.0029,'b86a52')
   m.sphere([s*.009,.099,-.046],[.004,.004,.0022],'694131',n=9)
 if detail:
  m.sphere([0,.093,-.023],[.011,.011,.025],skin,2,n=14,mt=swing(.25))
  m.sphere([0,.099,-.039],[.012,.012,.009],skin,2,n=14)
  for s in [-1,1]:m.sphere([s*.01,.094,-.041],[.007,.007,.0065],skin,2,n=8)
 def trim(A):
  v=A[:,:,2];A[:,:,2]-=(.050-.049*np.cos(np.linspace(0,2*pi,A.shape[1])+pi))[None,:]*np.clip((.102-v)/.055,0,1)
  return A
 m.loft([(.043,.083,.095),(.065,.086,.098),(.089,.084,.095),(.111,.07,.079),(.117,.044,.054),(.123,.004,.005)],hair,5,wr=.03,fn=trim)
 if detail:
  rng=np.random.default_rng(num+50)
  for i in range(47):
   u=rng.uniform(0,2*pi);h=rng.uniform(.3,1.25)
   p=V(.072*cos(u)*cos(h),.088*sin(u)*cos(h),.075+.054*sin(h))
   m.sphere(p,[.011,.026,.013],hair,5,n=6,mt=turn(.9)@swing(.22))
def athlete(team,num,pov=False,detail=True):
 m=Mesh(24 if pov else (16 if detail else 9));keeper=team==2
 skin=['d2926e','d9a27c','d69673','b47351','e3a985','b87a58','e4ae85'][num%7]
 if pov or (team==0 and num==7):skin='df9975'
 hair=['30241e','493733','29201c','251e1b','916444','563b2b','c59c70'][num%7]
 shirt=[White,Claret,Slate,'161c28','27d7be'][team];short=[Navy,'fff7ee',Slate,'10141b','2acbb1'][team];sock=[White,Claret,Slate,'141a1b','29ddbc'][team];accent=[Navy,Ice,Gold,'d2d6db',Navy][team]
 if pov:
  m.bone('pelvis');m.sphere([0,0,.019],[.195,.148,.157],Navy,1)
  m.bone('chest');m.loft([(-.015,.171,.127),(.056,.171,.124),(.18,.167,.105),(.335,.192,.126),(.452,.201,.106),(.49,.126,.074)],White,1,wr=.046)
 if not pov:
  m.bone('chest')
  m.loft([(-.072,.161,.127),(-.035,.176,.13),(0,.18,.131),(.056,.159,.113),(.104,.15,.101),(.17,.153,.104),(.24,.165,.113),(.32,.188,.125),(.384,.212,.129),(.438,.206,.112),(.479,.195,.095),(.506,.127,.083),(.518,.082,.076)],shirt,10+num,wr=.033)
  m.loft([(.491,.096,.087),(.513,.09,.082),(.526,.077,.075)],accent)
  m.loft([(.485,.062,.065),(.606,.059,.063,0,.028),(.64,.056,.06,0,.025)],skin,2)
  m.bone('head');face(m,num,hair=hair,skin=skin,detail=detail)
  m.bone('pelvis');m.sphere([0,0,-.01],[.186,.132,.132],short,1)
 for s in (-1,1):
  label=str(s)
  m.bone('thigh'+label)
  m.loft([(-.08,.065,.068),(0,.083,.085),(.25,.092,.095),(.49,.088,.089),(.8,.067,.072),(.956,.057,.059),(1.055,.047,.045),(1.1,.005,.005)],skin,2)
  m.loft([(-.23,.0001,.0001),(-.211,.063,.075),(-.17,.088,.094),(0,.099,.117),(.163,.103,.115),(.39,.101,.108),(.58,.107,.109),(.647,.109,.11),(.676,.099,.107),(.677,.08,.08)],short,1,wr=.044)
  m.loft([(.593,.109,.112),(.627,.110,.113)],accent,1,wr=.035)
  m.bone('shin'+label)
  m.sphere([0,0,-.009],[.061,.063,.13],skin,2,n=16)
  m.loft([(.042,.052,.054),(.065,.056,.059),(.08,.056,.06),(.15,.056,.059),(.24,.059,.065),(.38,.058,.066,0,-.005),(.51,.051,.057,0,-.006),(.74,.036,.041),(.85,.034,.041),(1,.035,.038),(1.051,.033,.035)],sock,3,wr=.015)
  m.loft([(.057,.057,.062),(.125,.06,.063),(.14,.059,.061)],accent,3)
  m.loft([(.168,.059,.063),(.187,.06,.064)],accent,3)
  for w in [.78,.86,.936]:
   m.loft([(w,.036,.043),(w+.018,.038,.044),(w+.04,.036,.041)],sock,3)
  m.bone('shoe'+label);shoe(m,s,team,num,pov or (team==0 and num==7),detail)
  m.bone('bicep'+label)
  under=White if pov or (team==0 and num==7) else (shirt if keeper else skin)
  m.loft([(0,.056,.055),(.38,.055,.06),(.59,.053,.055),(.9,.04,.041),(1.05,.04,.04),(1.12,.03,.025)],under,1 if pov else 2)
  m.loft([(-.218,.001,.001),(-.20,.043,.041),(-.14,.062,.058),(-.08,.074,.072),(.05,.081,.081),(.25,.081,.081),(.57,.073,.072),(.644,.071,.071),(.658,.056,.057)],Ice if team==1 else shirt,1,wr=.026)
  m.loft([(.567,.075,.075),(.633,.074,.074)],Claret if team==1 else accent,wr=.02)
  m.bone('arm'+label)
  m.loft([(-.114,.02,.02),(-.076,.039,.041),(.03,.044,.045),(.15,.047,.048),(.24,.048,.047),(.36,.045,.046),(.46,.041,.041),(.7,.034,.035),(.9,.031,.03),(1,.031,.028)],under,3 if pov or keeper else 2,wr=.021 if pov else 0)
  if pov:
   for w in [.05,.12,.21,.24,.71,.78,.88,.94]:
    rr=.048 if w<.3 else .034
    m.loft([(w,rr,rr),(w+.02,rr+.002,rr+.002),(w+.054,rr,rr)],White,3,wr=.024)
   m.loft([(.94,.033,.033),(1.01,.032,.031)],'dfe5ee',3)
  m.bone('hand'+label);hand(m,s,skin,keeper,pov,detail)
 return m
