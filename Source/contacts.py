from pose import *
m=athlete(0,7,True);verts,_=m.finish()
pts={s:verts[verts[:,12]==m.bones.index('shoe'+str(s)),:3] for s in [-1,1]}
def dist(t):
 b,p,f,h=pose(t);return min(np.linalg.norm(ball(t)-v@b['shoe'+str(s)][:,:3].T-b['shoe'+str(s)][:,3],axis=1).min() for s,v in pts.items())
for t in marks[:,0]:
 print(t,np.round([dist(t+k*.25) for k in range(-5,6)],3))
print(m.size,athlete(1,23).size,athlete(1,23,False,False).size)
