from motion import *
from scipy import signal as sig
from scipy.io import wavfile
from pathlib import Path
rng=np.random.default_rng(712)
F=48000;N=834*800;T=np.arange(N)/F;D=N/F
dst=Path(__file__).resolve().parents[1]/'Delivery/Edit';dst.mkdir(exist_ok=True,parents=True)
def band(n,x,y,order=3):
 v=sig.sosfilt(sig.butter(order,[x,y],fs=F,btype='band',output='sos'),rng.standard_normal(n))
 return v/max(1e-6,v.std())
def tone(p):return np.sin(2*pi*p)
def add(tr,at,x,vol=1,pan=0):
 a=round(at*F);i=max(0,-a);j=min(len(x),N-a)
 if i>=j:return
 tr[a+i:a+j]+=x[i:j,None]*vol*np.sqrt([1-pan,1+pan])
def timebase(d):return np.arange(int(F*d))/F
def envelope(t,attack,decay):return (1-np.exp(-t/attack))*np.exp(-t/decay)
def curve1(*rows):
 x,y=np.array(rows).T
 return np.interp(T,x,y)
def stereo():return np.zeros((N,2))
def reverb(src,span=.68,delay=.058):
 out=stereo()
 for i in range(2):
  t=timebase(span);ir=band(len(t),100,3900)*np.exp(-t*6.1/span)*np.clip((t-delay)/.037,0,1)
  ir/=np.linalg.norm(ir)
  for dt in [.034,.072,.085,.12,.138,.207]:ir[int((dt+rng.uniform(-.006,.006))*F)]+=.32*np.exp(-3*dt)
  out[:,i]=sig.fftconvolve(src[:,i]*.7+src[:,1-i]*.3,ir)[:N]
 return out
boot,field,body,voices,claps=[stereo() for _ in range(5)]
# foot plants and separation of clothing from turf
ts=np.linspace(start-5,stop+5,7500)
for m in np.arange(-1,25,.5):
 tick=np.interp(m+.103,phase(ts)[:,0],ts);t0=(tick-start)/25
 if 304<tick<316:continue
 v=np.clip(np.linalg.norm(root(tick,1))*25/8,0,1)
 pan=-.35 if m%1 else .35
 t=timebase(.203);n=len(t)
 thud=band(n,67,187)*envelope(t,.0023,.029)+.46*band(n,240,590)*envelope(t,.001,.021)
 scuff=band(n,1090,4150)*envelope(t,.004,.04)*.226+.11*band(n,4000,9200)*envelope(t,.001,.034)
 step=(thud+scuff)*(.042+.038*v)*rng.uniform(.77,1.06)
 add(body,t0,step,1,pan)
 add(body,t0+.044,scuff,.045,pan*.68)
 add(body,t0-.139,band(n,520,2680)*np.sin(t/.203*pi)**2,.005*v,-pan)
for t0 in [11.604,11.875]:
 t=timebase(.22);add(body,t0,(band(len(t),66,181)+.22*band(len(t),780,4320))*envelope(t,.002,.043),.102,-.25)
for idx,m in enumerate(marks):
 t0=(m[0]-start)/25
 vol=[.126,.139,.132,.117,.151,.119,.14,.191,.202,.157,.141,.42][idx]
 t=timebase(.36);n=len(t);kick=idx==11
 fundamental=rng.uniform(110,129) if not kick else 92
 q=fundamental*t+.62*(1-np.exp(-t/.0085))
 pulse=tone(q)*envelope(t,.00085,.045 if kick else .031)
 pulse+=.49*tone(1.81*q)*envelope(t,.00068,.023)
 pulse+=.30*tone(3.26*q)*envelope(t,.00034,.015)
 pulse+=.32*band(n,353,1650)*envelope(t,.00025,.0125)
 pulse+=.28*band(n,1600,7400)*envelope(t,.00045,.0078)
 pulse+=.34*band(n,59,165)*envelope(t,.0018,.04)
 if kick:pulse+=.37*tone(t*58+.17)*envelope(t,.003,.087)
 add(boot,t0,pulse,vol,.08 if m[4]%1==0 else -.1)
# clothing of nearby defenders, ground slap and net
for at,pan,g in [(5.72,-.9,.019),(6.61,-.8,.043),(8.29,.91,.048),(11.99,.68,.059),(12.36,.14,.032)]:
 t=timebase(.42);n=len(t)
 add(field,at-.073,band(n,133,729)*envelope(t,.017,.057)+.63*band(n,1175,5450)*envelope(t,.009,.092),g,pan)
for at,pan in [(6.41,-.74),(8.13,.67),(11.53,.33),(12.393,.14)]:
 t=timebase(.33);add(field,at,band(len(t),590,4700)*np.sin(t/.33*pi)**3,.014,pan)
t=timebase(.39);n=len(t)
add(field,12.403,(band(n,170,585)+.48*band(n,3100,8200))*envelope(t,.006,.078),.049,.07)
add(field,12.207,(tone(109*t)+.45*band(n,200,1600))*envelope(t,.001,.04),.073,.09)
# breaths
for i,at in enumerate([.12,.87,1.73,2.39,3.16,3.92,4.58,5.16,5.79,6.42,7.18,7.78,8.43,9.02,9.55,10.13,10.73,11.36,11.72,12.45,13.15]):
 inhale=i%2;length=rng.uniform(.255,.46) if inhale else rng.uniform(.35,.58)
 t=timebase(length);n=len(t);peak=rng.uniform(890,1280) if inhale else rng.uniform(525,810)
 v=band(n,peak*.77,peak*1.16)+.64*band(n,peak*1.41,peak*2.3)+.26*band(n,2820,6210)
 env=np.sin(pi*t/length)**1.4*(1.18-.71*t/length)*(.96+.07*tone(t*16))
 add(body,at,v*env,.010+.008*min(1,at/6),rng.uniform(-.05,.05))
for k in range(2):
 body[:,k]+=curve1((0,.002),(5,.007),(10,.012),(11.6,.006),(13.9,.005))*(band(N,44,130)+.28*band(N,215,556))
# ensemble of changing vowel pitches and resonances
for i in range(1250):
 at=rng.uniform(-1.25,14.) if i<906 else rng.normal(12.53,.17)
 dur=rng.uniform(.48,2.14);t=timebase(dur);n=len(t)
 a=t/dur;startf=rng.uniform(126,272)*(1.32 if at>12.19 else 1.)
 pitch=startf*(1.+rng.uniform(.04,.39)*tone(.5*a)-.089*a+.023*tone(t*rng.uniform(3.5,7)+at))
 pitch+=np.interp(a,np.linspace(0,1,32),rng.normal(0,3.2,32))
 q=pitch.cumsum()/F;v=np.zeros(n)
 v1=rng.uniform(450,823);v2=rng.uniform(915,1580)
 for h in range(1,9):
  freq=h*startf*1.08
  amp=(.44*exp(-((freq-v1)/230)**2)+.26*exp(-((freq-v2)/340)**2)+.15/h)
  v+=amp*tone(h*q+rng.random())
 env=np.clip(t/rng.uniform(.04,.31),0,1)*np.clip((dur-t)/.39,0,1)
 add(voices,at,v*env,.0034*rng.uniform(.42,1.1),rng.uniform(-1,1))
for i in range(1750):
 at=rng.uniform(-.05,14) if i<1070 else rng.uniform(12.47,14.2)
 t=timebase(.067);n=len(t)
 add(claps,at,(band(n,723,1840)+band(n,2600,7800)*.68)*envelope(t,.0007,.008),rng.uniform(.002,.018),rng.uniform(-1,1))
for at in [.4,2.8,6.94,8.93,10.36,12.7,13.2]:
 t=timebase(rng.uniform(.31,.72));p=rng.uniform(1420,2370)
 add(claps,at,tone(p*t+10*tone(.9*t)+.8*tone(5*t))*np.sin(pi*t/t[-1])**3,.0065,rng.uniform(-1,1))
roar=curve1((0,.64),(1.4,.5),(3.5,.57),(5.9,.79),(6.88,1.04),(7.7,.95),(8.6,1.47),(10.1,1.28),(11.,1.55),(11.51,1.09),(11.66,.69),(11.95,.78),(12.23,1.15),(12.38,1.45),(12.61,1.93),(13.2,1.88),(13.9,1.68))
crowd=.82*voices+.95*reverb(voices,1.62)+claps*.69+.35*reverb(claps,1.1)
for k in range(2):
 crowd[:,k]+=.009*band(N,138,780)+.008*band(N,655,1250)+.004*band(N,1250,2760)+.003*band(N,2700,8500)
crowd*=roar[:,None]
boot+=.24*reverb(boot,.77)
body+=.09*reverb(body)
field+=.33*reverb(field)
def wav(path,arr):
 wavfile.write(path,F,np.round(np.clip(arr,-1.,1.)*32765).astype('int16'))
stems=[('Ball',boot),('Steps',body),('Pitch',field),('Stands',crowd)]
out=stereo()
for name,tr in stems:
 tr*=curve1((0,0),(.042,1),(13.695,1),(13.899,0))[:,None]
 print(name,np.abs(tr).max(),np.std(tr))
 wav(dst/(name+'.wav'),tr);out+=tr
out=sig.sosfilt(sig.butter(2,33,fs=F,btype='high',output='sos'),out,axis=0)
out=.787*np.tanh(out*2.62)
wav(dst/'Mix.wav',out)
