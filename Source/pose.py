from shapes import *
step=curve([[0,.232,.118,-.12],[.055,.19,.088,0],[.1,.055,.088,0],[.165,-.18,.095,-.18],[.24,-.421,.15,-.47],[.32,-.595,.255,-.83],[.46,-.63,.56,-1.31],[.56,-.44,.68,-1.49],[.685,-.075,.578,-1.06],[.78,.208,.443,-.81],[.9,.364,.236,-.37],[.96,.294,.154,-.19],[1,.232,.118,-.12]],True)
kick=curve([[303,-.52,.6,-1.1],[305,-.6,.68,-1.4],[307,-.55,.497,-1.2],[308,-.39,.318,-.88],[309,-.061,.18,-.47],[310,.449,.145,-.195],[311,.71,.355,-.17],[312,.871,.676,.04],[313,.87,.742,.19],[314.5,.667,.439,.07],[317,-.007,.207,-.38],[320,-.42,.56,-1.1]],True)
def joint(a,b,hint,l):
 m=(a+b)*.5; q=unit(b-a)
 return m+unit(hint-q*(q@hint))*sqrt(max(.00016,l*l-sum((a-m)**2)))
def pose(t,j=None):
 pov=j is None;keeper=not pov and j.team==2
 if pov:
  p,a,n=hero(t);sz=1;speed=np.linalg.norm(root(t,1))*25
 else:
  p,a,n,speed=j.state(t);sz=j.H/1.81
  p[2]=sz*(.94+.039*cos((n-.04)*4*pi)*min(1,speed/4))
 spread=0;fall=0;save=0;block=0;reach=0
 power=sat(speed/8);strike=bump(303,310,317,t) if pov else 0
 if keeper:
  spread=smooth(286,309,t);save=smooth(307,315,t);fall=smooth(307.7,316.4,t)
  p[2]=mix(p[2]-.188*spread,.153,fall)
  a=mix(a if a>0 else a+2*pi,pi-.24,smooth(295,312,t))
 if not pov and j.num in (5,23):
  d0=183 if j.num==5 else 225
  block=bump(d0-10,d0,d0+10,t);reach=bump(d0-6,d0,d0+6,t)
  target=-2.55 if j.num==23 else -2.97
  a+=atan2(sin(target-a),cos(target-a))*block*.92;p[2]-=.114*block
  power*=1-block*.8
 if pov:spread=smooth(319,339,t)
 r,d=axes(a);roll=.045*sin(n*2*pi)+.12*strike
 turnhip=.123*cos(n*2*pi)
 hipM=turn(a+turnhip)@side(roll)
 chest=turn(a-.236*cos(n*2*pi)-strike*.2)@side(-.65*roll+fall*1.44)@swing(-.08-power*.174-.23*strike-.31*spread*(1-save) if keeper else -.08-power*.174-.23*strike)
 if keeper:chest=turn(a)@side(-1.53*fall)@swing(-.13-.34*spread*(1-save)+.07*save)
 base=p+Z*.068*sz
 if keeper:base=p+chest[:,2]*.068*sz
 bones={'chest':tr(base,chest*sz),'pelvis':tr(p,hipM*sz)}
 if pov:bones['chest']=tr(base-d*.087,turn(a)@swing(-.06)@np.diag([1.,.77,.8]))
 bones["head"]=tr(base+chest@V(0,.04,.664),chest@turn(radians(head(t)[0])-a)@swing(-.16))
 if not pov:
  watch=ball(t)-p;an=atan2(*watch[:2]);yaw=atan2(sin(an-a),cos(an-a))
  if j.num==6 and j.team==1 and t>285:yaw=min(1.1,max(-1.2,yaw))
  bones['head']=tr(base+chest@V(0,.04,.664)*sz,chest@turn(max(-1.14,min(1.14,yaw*.66)))@swing(.13*power-.15*block)*sz)
 feet=[];hands=[]
 for s in [-1,1]:
  k=str(s);ph=(n+(0 if s==1 else .5))%1
  hip=p+hipM[:,0]*s*.093*sz
  yy,zz,pitch=step(ph);yy*=.36+.7*power;zz=.088+(zz-.088)*(.29+.71*power);pitch*=.54+.46*power
  xx=s*(.109+.042*sin(ph*pi)**2)
  if pov:
   zz-=.101*bump(.58,.765,.924,ph)*power
   xx+=.084*s*bump(.55,.758,.966,ph)
   pitch+=.155*bump(.55,.77,.92,ph)*power
  if pov:
   idx=np.argmin(abs(marks[:,4]-n))
   mark=marks[idx]
   if (1 if mark[4]%1==0 else -1)==s:
    delta=(n-mark[4])
    hit=bump(-.19,0,.097,delta)
    yy=mix(yy,.361+min(0,delta)*1.68,hit);xx=mix(xx,s*.218,hit)
    zz=mix(zz,.137,hit);pitch=mix(pitch,-.132,hit)
   if s==1 and 302<t<320:
    kf=bump(302,305,305.01,t) if t<305 else smooth(320,316,t)
    yy,zz,pitch=mix(V(yy,zz,pitch),kick(t),kf)
    xx=mix(xx,.223-.109*bump(310,313,317,t),kf)
   if s==-1 and 305<t<315:
    fix=smooth(305,308,t)*smooth(315,311,t)
    plant=pt(root(310))+orient(21)[0]*(-.15)+orient(21)[1]*.026
    xx=mix(xx,r@(plant-p),fix);yy=mix(yy,d@(plant-p),fix)
    zz=mix(zz,.088,fix);pitch*=1-fix
  if block:
   extended=(j.num==23 and s==1) or (j.num==5 and s==-1)
   xx=mix(xx,s*(.22+.36*reach*extended),block);yy=mix(yy,.23 if extended else -.16,block)
   zz=mix(zz,.09+.14*extended*reach,block);pitch*=1-block
  if keeper:
   xx=mix(xx,s*(.35+(.54 if s==1 else .32)*save),spread);yy=mix(yy,.16*save,spread)
   zz=mix(zz,.09+(.015 if s==1 else .01)*save,spread);pitch=mix(pitch,.55*save,spread)
  ankle=pt(p)+sz*(xx*r+yy*d+zz*Z)
  shoeM=turn(a+.065*s+save*.46*s)@swing(pitch)
  ankle[2]=max(ankle[2],sz*(.074*cos(pitch)-min(.188*sin(pitch),-.07*sin(pitch))))
  knee=joint(hip,ankle,d+r*.08*s,.463*sz)
  if pov and s==1:knee=mix(knee,(hip+ankle)*.5+Z*.084,bump(310,313,317,t))
  if keeper:knee=mix(knee,(hip+ankle)*.5+Z*-.006+d*(.08 if s==1 else .24),max(fall,save))
  bones['thigh'+k]=tr(hip,segment(hip,knee,d)*[sz,sz,1])
  bones['shin'+k]=tr(knee,segment(knee,ankle,d)*[sz,sz,1])
  bones['shoe'+k]=tr(ankle,shoeM*sz)
  feet.append(ankle)
  # elbows and wrists
  shoulder=base+chest@V(.186*s,.0,.411)*sz
  if pov:shoulder=p+Z*.486+axes(a+spread*1.18)[0]*.20*s+d*(.03-.042*s*cos(n*2*pi))
  pump=-cos((ph+.012)*2*pi)
  if pov:pump=-cos((ph+.04)*2*pi)
  angle=-.28+pump*(.465+.505*power)
  flared=.21+.095*(1-pump)
  flex=1.34+.14*power+.11*pump
  if pov:
   flared+=.073+.095*sin(1.16*n+s)
   if s==-1:
    flared+=.88*bump(298,306,313,t)
   else:flared+=.5*bump(304,311,316,t)
   flared+=.34*bump(171,181,192,t)+.39*bump(216,225,231,t)
  angR=angle+flex
  upper=r*s*sin(flared)+cos(flared)*(d*sin(angle)-Z*cos(angle))
  fore=unit((d*sin(angR)-Z*cos(angR))-.25*pump*s*r)
  if block:
   upper=unit(mix(upper,.83*r*s-.4*Z+.2*d,block));fore=unit(mix(fore,r*s+.17*Z+.31*d,block))
  if keeper:
   upper=unit(mix(upper,.69*r*s-.69*Z+.15*d,spread));fore=unit(mix(fore,.38*r*s-.54*Z+.76*d,spread))
   upper=unit(mix(upper,unit(r*s*.38+Z*(.99 if s>0 else -.16)+.11*d),save))
   fore=unit(mix(fore,unit(r*s*.67+Z*(1 if s>0 else .3)+.17*d),save))
  if pov:
   upper=unit(mix(upper,r*s-.22*Z+.11*d,spread));fore=unit(mix(fore,r*s+.29*d-.13*Z,spread))
   if s==1:upper=unit(mix(upper,.6*r-.78*Z+.1*d,spread*.52))
  elbow=shoulder+upper*.321*sz
  wrist=elbow+fore*.276*sz
  bones['bicep'+k]=tr(shoulder,segment(shoulder,elbow,d)*[sz,sz,1])
  bones['arm'+k]=tr(elbow,segment(elbow,wrist,r)*[sz,sz,1])
  # thumb side faces up, palm faces in
  palm=unit(r*s-fore*(fore@r)*s+Z*.2); thumb=unit(np.cross(palm,fore))
  bones['hand'+k]=tr(wrist,basis(thumb,np.cross(fore,thumb),fore)*sz*(1.24 if keeper else 1))
  hands.append(wrist)
 return bones,p,feet,hands
