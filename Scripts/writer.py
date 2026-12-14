import numpy as np
from scipy.spatial.transform import Rotation
from pathlib import Path
import struct,json
class Writer:
 def __init__(self,name):
    self.name=name
    self.f=open('Web/Data/'+name+'.bin','wb')
    self.info=[]
 def mesh(self,name,pos,faces,colors,normals=None,uv=None,material='cloth',anim=None):
    p=np.asarray(pos,np.float32).reshape(-1,3)
    ix=np.asarray(faces,'<i4').reshape(-1,3)
    if not len(p) or not len(ix):return
    assert 0<=ix.min() and ix.max()<len(p), name
    v=np.zeros((len(p),11),'<f4')
    v[:,:3]=p[:,[1,0,2]]*100
    if normals is None:
        normals=np.zeros_like(p)
        n=np.cross(p[ix[:,1]]-p[ix[:,0]],p[ix[:,2]]-p[ix[:,0]])
        for i in range(3): np.add.at(normals,ix[:,i],n)
        normals/=np.maximum(1e-14,np.linalg.norm(normals,axis=1,keepdims=True))
    v[:,3:6]=np.broadcast_to(normals,p.shape)[:,[1,0,2]]
    if uv is not None:v[:,6:8]=uv
    v[:,8:]=np.clip(colors,0,1)
    nt=0
    if anim is not None:
        a=np.array(anim,dtype=float)[:,:3,:4]
        nt=len(a)
        m=a[:,[1,0,2],:][:,:,[1,0,2,3]].copy()
        s=np.linalg.norm(m[:,:,:3],axis=1)
        off=(s.min(axis=1)<1e-9)
        r=m[:,:,:3]/np.maximum(s[:,None,:],1e-10)
        r[off]=np.eye(3)
        neg=np.linalg.det(r)<0
        s[neg,0]*=-1
        r[neg,:,0]*=-1
        s[off]=0
        tr=np.hstack((m[:,:,3]*100,Rotation.from_matrix(r).as_quat(),s)).astype('<f4')
        assert np.isfinite(tr).all(),name
    assert len(name)<96 and len(material)<48 and np.isfinite(v).all(),name
    self.f.write(struct.pack('<96s48s3i',name.encode(),material.encode(),len(p),ix.size,nt))
    v.tofile(self.f);ix.tofile(self.f)
    if nt: tr.tofile(self.f)
    self.info.append([name,material,len(p),len(ix),nt])
 def camera(self,cam):
    a=np.asarray(cam,'<f4').reshape(-1,7)
    assert np.isfinite(a).all()
    a.tofile('Web/Data/camera.bin')
 def close(self):
    self.f.close()
    Path('Web/Data/'+self.name+'.json').write_text(json.dumps(self.info,indent=1))
