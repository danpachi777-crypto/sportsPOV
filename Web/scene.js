// 独走 / Three.js r180. Shared scene for the offline player and the frame exporter.
import * as THREE from './vendor/three.module.min.js';

const url = name => window.filmURL ? window.filmURL('Data/'+name) : './Data/'+name;
const saturate = (x, hi=1) => Math.min(hi,Math.max(0,x));
const maps = ['stadium_turf','stadium_paint','stadium_fans','stadium_led',
              'squad_ball','squad_kit','squad_skin','squad_boot','squad_cloth'];
const kinds = {turf:1,paint:2,blade:3,ball:4,kit:5,cloth:6,skin:7,boot:8,
               fans:9,net:10,frame:11,accent:12,light:13,led:14,structure:15};
const vertex = /*glsl*/`
attribute vec3 tint;
uniform float frame;
varying vec3 P,N,C;
varying vec2 T;
void main(){
  vec3 w = (modelMatrix * vec4(position,1.)).xyz;
  #if SURFACE == 10
    float dt=(frame-701.)/60.-17.78*.04;
    if(w.z < -106. && dt>0.) {
      float r=length(w.xy-vec2(2.30,.36));
      float v=max(0.,dt-r*.078);
      float local=max(0.,dt-.031*max(0.,r-.32));
      float hit=local<.128 ? .685*sin(14.*local)+.054*local/.128 :
           .724*exp(-5.48*(local-.128))*cos(11.5*(local-.128));
      float pinned=clamp((w.y-.018)*6.,0.,1.)*clamp((2.45-w.y)*6.,0.,1.)*clamp((3.68-abs(w.x))*4.,0.,1.);
      w.z-=pinned*(hit*exp(-max(0.,r-.36)*1.76)+.13*sin(v*33.)*exp(-4.9*v));
    }
  #endif
  P=w; T=uv; C=tint;
  N=(vec4(normalMatrix*normal,0.)*viewMatrix).xyz;
  gl_Position=projectionMatrix * viewMatrix * vec4(w,1.);
}`;

const fragment = /*glsl*/`
varying vec3 P,N,C;
varying vec2 T;
uniform sampler2D albedo, shade;
uniform mat4 lightVP;
uniform float texel,frame;
uniform vec3 orb;
const vec3 SUN=vec3(-.493,.811,-.316);
const vec3 FILL=vec3(.798,.569,.199);
const vec3 COOL=vec3(.118,.265,.416);
// Nine taps with bilinear weights give a continuous edge as the feet move.
float shadow(vec3 p) {
  vec3 q=(lightVP*vec4(p,1.)).xyz*.5+.5;
  float strength=1.-smoothstep(.405,.498,max(abs(q.x-.5),abs(q.y-.5)));
  vec2 uv=q.xy/texel, f=fract(uv);
  float sum=0.;
  for(int j=-1;j<=1;j++) for(int i=-1;i<=1;i++){
    vec2 d=vec2(float(i),float(j));
    vec2 at=(floor(uv)+d+.5)*texel;
    vec2 wt=clamp(1.5-abs(d+.5-f),0.,1.);
    sum+=wt.x*wt.y*step(texture2D(shade,at).r+.00026,q.z);
  }
  return .25*sum*strength;
}
void main(){
  vec3 eye=cameraPosition-P;
  float farM=length(eye);
  vec3 view=eye/farM;
  vec3 n=normalize(N);
  vec3 c=C;
  #if HAS_MAP == 1
    vec2 st=T;
    #if SURFACE == 14
      st.x+=frame*.000025;
    #endif
    vec4 ink=texture2D(albedo,st);
    #if SURFACE == 9
      if(ink.a<.32) discard;
    #endif
    c*=ink.rgb;
  #endif
  #if SURFACE <= 3
    float occ=shadow(P);
    float nearBall=distance(P.xz,orb.xz);
    float contact=(1.-smoothstep(.02,.192+orb.y*.21,nearBall))*exp(-3.*max(0.,orb.y-.105));
    #if SURFACE != 2
      // Teal-green falloff towards the terraces, amber flecks at the blade tips.
      c=vec3(c.r*.94,c.g*1.075,c.b*1.16+.112*c.g);
      c*=.973+.046*cos(P.x*.145+P.z*.035)+.037*sin(P.z*.145);
      c+=vec3(.05,.048,.034)*pow(max(0.,dot(-view,SUN*vec3(1.,-1.,1.))),7.);
    #else
      c*=vec3(.955,.99,1.058);
    #endif
    c*=vec3(1.)-occ*vec3(.395,.323,.256);
    c*=1.-.39*contact;
  #elif SURFACE <= 8
    float K=max(0.,dot(n,SUN));
    float F=max(0.,dot(n,FILL));
    float R=max(0.,dot(n,vec3(-.21,.51,.832)));
    float rim=pow(1.-clamp(dot(n,view),0.,1.),3.);
    vec3 lit=vec3(.439,.467,.528)+vec3(.54,.51,.448)*K+vec3(.19,.218,.26)*F+.143*R;
    lit+=max(0.,-n.y)*vec3(.035,.10,.060);
    float shine=.046;
    #if SURFACE == 4
      shine=.202;
      lit*=1.046-.5*max(0.,-n.y)*max(0.,1.-P.y*4.3);
      c*=vec3(1.04,1.016,.951);
    #elif SURFACE == 8
      shine=.144;
      lit*=.80+.20*smoothstep(.005,.108,P.y);
    #elif SURFACE == 7
      lit*=vec3(1.069,1.008,.977);
    #elif SURFACE == 6
      lit*=.983+.017*cos(168.*T.x+2.5*sin(T.y*26.));
    #endif
    float spec=pow(max(0.,dot(n,normalize(view+SUN))),34.);
    c=c*lit+vec3(.917,.967,1.)*shine*spec;
    c+=rim*(.068+.127*max(0.,n.y))*vec3(.71,.901,1.);
  #elif SURFACE == 9
    c*=vec3(.74,.81,.942)*(.68+.28*exp(-.064*P.y));
  #elif SURFACE == 10
    c=mix(c,vec3(.62,.73,.817),smoothstep(3.,18.,farM)*.60);
  #elif SURFACE == 11
    c*=.83+.33*max(0.,dot(SUN,n))+.12*max(0.,dot(n,FILL));
  #elif SURFACE == 12
    c*=vec3(.742,.948,1.17);
  #elif SURFACE == 13
    c*=1.65;
  #elif SURFACE == 14
    c*=vec3(.852,1.018,1.17);
    if(abs(P.x)<8.95 && P.z < -107. && P.y<2.) c=vec3(.016,.063,.124)+.106*c;
  #else
    c*=vec3(.586,.712,.874)*(.747+.233*abs(n.y));
  #endif
  #if SURFACE != 13
    float haze=1.-exp(-max(0.,farM-3.)*.0034);
    c=mix(c,vec3(.31,.453,.599),haze);
  #endif
  gl_FragColor=vec4(c,1.);
}`;

const optical = /*glsl*/`
varying vec2 pixel;
uniform float mag, gain;
uniform sampler2D capture;
uniform vec2 jitter;
void main(){
  vec2 v=2.*pixel-1.+jitter;
  float radius=length(v*vec2(.5625,1.));
  float phi=clamp(mag*radius,.0001,1.52);
  float raw=.25+.75*tan(phi)/phi;
  float k=min(raw,1.54)+.132*tanh(max(raw-1.54,0.)/.132);
  vec2 uv=.5+.5*v*(k/1.68);
  vec3 c=texture2D(capture,uv).rgb;
  c=clamp((c-.38)*1.087+.368,0.,1.);
  c=mix(vec3(dot(c,vec3(.24,.66,.10))),c,1.044);
  c+=vec3(.008,.022,.052)*(1.-c)*(1.-c);
  c*=1.-.136*smoothstep(.38,1.196,radius);
  gl_FragColor=vec4(clamp(c,0.,1.),gain);
}`;

// Packed meshes contain vertex positions in cm, vertex RGB, UV and optional 60 Hz keys.
const decode=new TextDecoder();
function readMeshes(buffer,visitor){
  const data=new DataView(buffer);
  let pos=0;
  const string=n=>{const v=decode.decode(new Uint8Array(buffer,pos,n)).split('\0')[0];pos+=n;return v;};
  const number=()=>{pos+=4;return data.getUint32(pos-4,true);};
  while(pos<buffer.byteLength){
    const name=string(96), kind=string(48), nv=number(), ni=number(), nk=number();
    if(!kinds[kind] || !nv || ni%3 || (nk!==834&&nk!==0)) throw Error('Invalid mesh '+name);
    const a=new Float32Array(buffer,pos,nv*11); pos+=nv*44;
    const ix=new Uint32Array(buffer,pos,ni); pos+=ni*4;
    const keys=nk?new Float32Array(buffer,pos,nk*10):null; pos+=40*nk;
    for(let i=0;i<a.length;i+=11){
      const z=-a[i]*.01, nz=-a[i+3];
      a[i]=a[i+1]*.01; a[i+1]=a[i+2]*.01; a[i+2]=z;
      a[i+3]=a[i+4]; a[i+4]=a[i+5]; a[i+5]=nz;
    }
    const attr=new THREE.InterleavedBuffer(a,11);
    const g=new THREE.BufferGeometry();
    for(const [key,size,offset] of [['position',3,0],['normal',3,3],['uv',2,6],['tint',3,8]])
      g.setAttribute(key,new THREE.InterleavedBufferAttribute(attr,size,offset));
    g.setIndex(new THREE.BufferAttribute(ix,1));
    g.computeBoundingSphere();
    visitor(name,name.startsWith('Blades')?'blade':kind,g,keys);
  }
}

const endQ=new THREE.Quaternion();
function animate({obj,keys:k},i,j,t) {
  let a=i*10,b=j*10;
  obj.visible=k[(t<.5?a:b)+7]!==0;
  if(!obj.visible)return;
  if(k[a+7]===0)a=b;
  if(k[b+7]===0)b=a;
  const mix=h=>k[a+h]+(k[b+h]-k[a+h])*t;
  obj.position.set(mix(1)*.01,mix(2)*.01,-mix(0)*.01);
  obj.scale.set(mix(8),mix(9),mix(7));
  obj.quaternion.set(-k[a+4],-k[a+5],k[a+3],k[a+6]);
  if(a!==b&&t!==0) obj.quaternion.slerp(endQ.set(-k[b+4],-k[b+5],k[b+3],k[b+6]),t);
}

// Build one soft lens halo per bank from the actual floodlight positions.
function floodBloom(geometry) {
  const centers=new Float32Array(32*3), a=geometry.attributes.position;
  for(let row=0;row<36;row++)for(let j=0;j<32;j++)for(let k=0;k<4;k++){
    const i=row*128+j*4+k;
    centers[j*3]+=a.getX(i)/144;centers[j*3+1]+=a.getY(i)/144;centers[j*3+2]+=a.getZ(i)/144;
  }
  const g=new THREE.InstancedBufferGeometry().copy(new THREE.PlaneGeometry(1,1));
  g.instanceCount=32;
  g.setAttribute('source',new THREE.InstancedBufferAttribute(centers,3));
  const m=new THREE.ShaderMaterial({
    transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,
    vertexShader:`attribute vec3 source;
    varying vec2 v;
    void main(){
      v=position.xy*2.;
      vec4 center=viewMatrix*vec4(source,1.);
      center.z+=2.4;center.xy+=position.xy*vec2(20.,14.);
      gl_Position=projectionMatrix*center;
    }`,
    fragmentShader:`varying vec2 v;
    void main() {
      float d=length(v);
      float a=.40*exp(-d*5.)+.265*exp(-24.*abs(v.y)-2.8*abs(v.x));
      gl_FragColor=vec4(.58,.825,1.,a*(1.-smoothstep(.67,1.,d)));
    }`
  });
  const mesh=new THREE.Mesh(g,m);
  mesh.frustumCulled=false;
  return mesh;
}

export async function createFilm(canvas,{quality='live',samples=4,onProgress=()=>{}}={}) {
  const film=quality==='film', n=film?Math.max(1,Math.floor(samples)):1;
  const renderer=new THREE.WebGLRenderer({canvas,antialias:false,alpha:false,powerPreference:'high-performance',preserveDrawingBuffer:film});
  renderer.autoClear=false;
  const tex={},loader=new THREE.TextureLoader();
  let count=0;
  function step(){onProgress(++count/14);}
  async function bin(id){
    const response=await fetch(url(id+'.bin'));
    if(!response.ok)throw Error(id+' HTTP '+response.status);
    const b=await response.arrayBuffer();step();return b;
  }
  const [cameraBuffer,stadium,squad]=await Promise.all([
    bin('camera'),bin('stadium'),bin('squad'),
    ...maps.map(async key=>{
      const t=await loader.loadAsync(url(key+'.png'));
      t.flipY=false;
      t.wrapS=t.wrapT=THREE.RepeatWrapping;
      t.anisotropy=film?8:4;
      tex[key.split('_')[1]]=t;step();
    })
  ]);
  const keys=new Float32Array(cameraBuffer);
  const scene=new THREE.Scene(), cam=new THREE.PerspectiveCamera(Math.atan(1.68)*360/Math.PI,9/16,.035,230);
  const litCam=new THREE.OrthographicCamera(-13,13,13,-13,1,70);
  litCam.layers.set(1);
  const S=film?2048:1024;
  const depth=new THREE.DepthTexture(S,S,THREE.UnsignedIntType);
  const light=new THREE.WebGLRenderTarget(S,S,{depthTexture:depth});
  const matte=new THREE.MeshBasicMaterial({side:THREE.DoubleSide,colorWrite:false});
  const uniforms={
    shade:{value:depth},texel:{value:1/S},orb:{value:new THREE.Vector3()},
    frame:{value:0},lightVP:{value:new THREE.Matrix4()}
  };
  const animated=[],materials={},props=[];
  function mesh(name,kind,geometry,keys){
    if(!materials[kind]) {
      materials[kind]=new THREE.ShaderMaterial({
        name:kind,vertexShader:vertex,fragmentShader:fragment,
        defines:{SURFACE:kinds[kind],HAS_MAP:tex[kind]?1:0},
        uniforms:{...uniforms,albedo:{value:tex[kind]||null}},
        side:THREE.DoubleSide,
        polygonOffset:kind==='paint', polygonOffsetFactor:-.35, polygonOffsetUnits:-1
      });
    }
    const obj=new THREE.Mesh(geometry,materials[kind]);
    obj.name=name;
    if(keys) animated.push({obj,keys});
    if((keys&&kind!=='fans')||kind==='frame')obj.layers.enable(1);
    if(name==='Ball') uniforms.orb.value=obj.position;
    if(kind==='light')props.push(floodBloom(geometry));
    scene.add(obj);
  }
  readMeshes(stadium,mesh);step();
  readMeshes(squad,mesh);
  props.forEach(obj=>scene.add(obj));
  // First-person head and neck cast a silhouette without occluding the lens.
  const head=new THREE.Mesh(new THREE.SphereGeometry(1,20,14),matte);
  const neck=new THREE.Mesh(new THREE.CylinderGeometry(.075,.091,.22,14),matte);
  head.scale.set(.105,.148,.124);
  head.layers.set(1);neck.layers.set(1);
  scene.add(head,neck);
  const target=new THREE.WebGLRenderTarget(1,1,{samples:film?0:Math.min(2,renderer.capabilities.maxSamples)});
  const lensScene=new THREE.Scene(), flatCam=new THREE.OrthographicCamera(-1,1,1,-1,.01,3);
  flatCam.position.z=1;
  const lensMat=new THREE.ShaderMaterial({
    depthTest:false,depthWrite:false,transparent:n>1,blending:n>1?THREE.AdditiveBlending:THREE.NoBlending,
    uniforms:{mag:{value:1.055},gain:{value:1/n},capture:{value:target.texture},jitter:{value:new THREE.Vector2()}},
    vertexShader:'varying vec2 pixel; void main(){ pixel=uv;gl_Position=vec4(position.xy,0.,1.); }',
    fragmentShader:optical
  });
  const panel=new THREE.Mesh(new THREE.PlaneGeometry(2,2),lensMat);
  lensScene.add(panel);
  const aim=new THREE.Vector3(),keyLight=new THREE.Vector3(-.493,.811,-.316).multiplyScalar(32);
  const jitter=n===8?[
    [.0625,-.1875],[-.3125,.3125],[.1875,.4375],[-.4375,-.0625],
    [.4375,.0625],[-.1875,-.4375],[.3125,-.3125],[-.0625,.1875]
  ]:[[-.125,-.375],[.375,-.125],[-.375,.125],[.125,.375]];
  const highPrecision=n>1 && renderer.extensions.has('EXT_color_buffer_float');
  const sum=highPrecision?new THREE.WebGLRenderTarget(1,1,{
    type:THREE.HalfFloatType,depthBuffer:false,
    minFilter:THREE.NearestFilter,magFilter:THREE.NearestFilter
  }):null;
  const output=highPrecision?new THREE.ShaderMaterial({
    depthTest:false,depthWrite:false,blending:THREE.NoBlending,
    uniforms:{accum:{value:sum.texture}},
    vertexShader:lensMat.vertexShader,
    fragmentShader:'varying vec2 pixel; uniform sampler2D accum; void main(){gl_FragColor=vec4(texture2D(accum,pixel).rgb,1.);}'
  }):null;
  let W=0,H=0;
  function draw(frame,{yaw=0,pitch=0,lens=1,poster=false}={}){
    if(canvas.width!==W||canvas.height!==H) {
      W=canvas.width; H=canvas.height;
      renderer.setSize(W,H,false);sum?.setSize(W,H);
      const res=film?1.68:1.27;
      target.setSize(Math.round(W*res),Math.round(H*res));
    }
    renderer.setRenderTarget(sum);renderer.setClearColor(0,1);renderer.clear();
    const exposure=poster?0:(Math.abs(frame-701)<6?.17:.423);
    for(let sample=0;sample<n;sample++){
      const f=saturate(frame+exposure*((sample+.5)/n-.5),833);
      const i=Math.floor(f),j=Math.min(833,i+1), u=f-i;
      const k=id=>keys[i*7+id]+u*(keys[j*7+id]-keys[i*7+id]);
      const pan=k(3)+yaw;
      cam.position.set(k(0),k(2),-k(1));
      cam.rotation.set(poster?-37*Math.PI/180:-k(4)+pitch,-pan,k(5),'YXZ');
      uniforms.frame.value=f;
      for (const track of animated) animate(track,i,j,u);
      head.position.set(k(0)-.082*Math.sin(k(3)),k(2)-.023,-k(1)+.082*Math.cos(k(3)));
      head.rotation.set(-.53*k(4),-k(3),k(5),'YXZ');
      neck.position.set(head.position.x-.041*Math.sin(k(3)),head.position.y-.17,head.position.z+.041*Math.cos(k(3)));
      aim.set(k(0)+6*Math.sin(pan),0,-k(1)-6*Math.cos(pan));
      litCam.position.copy(aim).add(keyLight);litCam.lookAt(aim);
      litCam.updateMatrixWorld();
      uniforms.lightVP.value.multiplyMatrices(litCam.projectionMatrix,litCam.matrixWorldInverse);
      renderer.setRenderTarget(light);renderer.clear();
      scene.overrideMaterial=matte;
      renderer.render(scene,litCam);
      scene.overrideMaterial=null;
      renderer.setRenderTarget(target);renderer.setClearColor(0x030a1c);renderer.clear();
      renderer.render(scene,cam);
      renderer.setRenderTarget(sum);
      lensMat.uniforms.mag.value=k(6)*lens;
      const [dx,dy]=n>1?jitter[sample%jitter.length]:[0,0];
      lensMat.uniforms.jitter.value.set(2*dx/W,2*dy/H);
      renderer.render(lensScene,flatCam);
    }
    if(sum) {
      renderer.setRenderTarget(null);panel.material=output;
      renderer.render(lensScene,flatCam);panel.material=lensMat;
    }
  }
  step();
  return {draw,dispose(){
    scene.traverse(obj=>{if(obj.geometry)obj.geometry.dispose();});
    for(const mat of [...Object.values(materials),...props.map(p=>p.material),matte,lensMat])mat.dispose();
    for(const texture of Object.values(tex))texture.dispose();
    output?.dispose();sum?.dispose();panel.geometry.dispose();target.dispose();light.dispose();renderer.dispose();
  }};
}
