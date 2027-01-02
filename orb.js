// Written by build_orbs.py from ORB in build_remembers.py. The orb on every show page: push it.
{const $=i=>document.getElementById(i), calm=matchMedia('(prefers-reduced-motion: reduce)').matches, hex=h=>[1,3,5].map(k=>parseInt(h.slice(k,k+2),16)/255);
let E=.55, level=.55, want=$('ring').dataset.c.split(','), flow=.15, draw=()=>{};
// The orb: a small liquid solver after the owner's hopeful.vision and Planet Pulse. A finger pushes the gel; an elastic pull brings it back, and a round glass wall (W) keeps it inside.
// D is how far the gel at a point has been carried. Colors are drawn in the gel's own coordinates, so pushing never changes or muddies them.
const cv=$('cv'), gl=cv.getContext('webgl2',{premultipliedAlpha:true,alpha:true,antialias:false}), ptr=new Map();
if(gl&&(gl.getExtension('EXT_color_buffer_float')||gl.getExtension('EXT_color_buffer_half_float'))){
  const H='#version 300 es\nprecision highp float;precision highp sampler2D;in vec2 u;out vec4 o;uniform sampler2D A,B;uniform float dt;const float e=1./128.,W=.93;vec2 wall(vec2 v,vec2 p){float r=length(p);vec2 n=p/max(r,1e-4);v-=n*max(dot(v,n),0.)*smoothstep(W-.22,W,r);return v*(1.-smoothstep(W,W+.07,r));}\n', mk=f=>{const p=gl.createProgram();[[gl.VERTEX_SHADER,'#version 300 es\nlayout(location=0) in vec2 a;out vec2 u;void main(){u=a*.5+.5;gl_Position=vec4(a,0.,1.);}'],[gl.FRAGMENT_SHADER,H+f]].forEach(([t,s])=>{const h=gl.createShader(t);gl.shaderSource(h,s);gl.compileShader(h);gl.attachShader(p,h);});gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS)) throw Error('orb '+gl.getProgramInfoLog(p));return [p,new Proxy({},{get:(c,k)=>k in c?c[k]:c[k]=gl.getUniformLocation(p,k)})];};
  const push=mk(`uniform vec4 P[6];uniform float K[6];void main(){vec2 p=u*2.-1.,v=texture(A,u).xy;v=texture(A,u-v*dt*.5).xy;v+=texture(B,u).xy*13.*dt;v*=exp(-dt*2.1);
for(int i=0;i<6;i++){vec2 d=p-P[i].xy;float g=exp(-dot(d,d)*16.);v=mix(v,P[i].zw,g*min(1.,K[i]*dt));if(K[i]<0.) v+=d*g*-K[i];}v=wall(v,p);o=vec4(v/sqrt(1.+dot(v,v)*.03),0.,1.);}`),
  div=mk('void main(){o=vec4((texture(A,u+vec2(e,0)).x-texture(A,u-vec2(e,0)).x+texture(A,u+vec2(0,e)).y-texture(A,u-vec2(0,e)).y)*.5,0.,0.,1.);}'),
  prs=mk('void main(){o=vec4((texture(A,u+vec2(e,0)).x+texture(A,u-vec2(e,0)).x+texture(A,u+vec2(0,e)).x+texture(A,u-vec2(0,e)).x-texture(B,u).x)*.25,0.,0.,1.);}'),
  sub=mk('void main(){o=vec4(wall(texture(A,u).xy-.5*vec2(texture(B,u+vec2(e,0)).x-texture(B,u-vec2(e,0)).x,texture(B,u+vec2(0,e)).x-texture(B,u-vec2(0,e)).x),u*2.-1.),0.,1.);}'),
  map=mk('void main(){vec2 v=texture(B,u).xy*dt,k=u-v*.5,y=vec2(e*.5,0.),d=(mix(texture(A,k).xy,(texture(A,k+y).xy+texture(A,k-y).xy+texture(A,k+y.yx).xy+texture(A,k-y.yx).xy)*.25,min(.5,dt*9.))-v)*exp(-dt*.3);float l=length(d);o=vec4(d*(1.-dt*6.*smoothstep(.55,1.1,l)),0.,1.);}'),
  show2=mk(`uniform vec3 C[5];uniform float T,E,R;uniform float px;
vec2 warp(vec2 q,float z){vec2 s=q*(1.-.34*z);for(int i=1;i<6;i++){float f=float(i);s+=.4/f*sin(f*1.55*s.yx+vec2(T*.5+f*1.3,-T*.41+f*2.1));}return s;}
float hh(vec2 p){vec2 q=(p+texture(A,p*.5+.5).xy)/R;vec2 s=warp(q,sqrt(max(0.,1.-min(dot(q,q),1.))));return sin(s.x*3.1+T*.3)+sin(s.y*3.4-T*.26);}
void main(){vec2 p=u*2.-1.,D=texture(A,u).xy,q=(p+D)/R;float l=length(p+D*.62)/R,gw=1.+(length(p)-W)/R,bl=max(.2-abs(l-gw),0.)/.2;l=max(l,gw)+bl*bl*.05;float z=sqrt(max(0.,1.-min(l*l,1.)));
vec2 s=warp(q,z);vec3 c=vec3(0.);float W=0.;for(int i=0;i<5;i++){float a=float(i)*1.2566+T*.09;vec2 d=s-.72*vec2(cos(a),sin(a));float w=exp(-dot(d,d)*4.6)+.002;c+=C[i]*C[i]*w;W+=w;}c=sqrt(c/W);float m=sin(s.x*2.6-s.y*1.9+T*.35),k2=sin(s.y*3.1+s.x*1.4-T*.3);c=mix(c,c.brg,.24*smoothstep(.1,1.,m));c=mix(c,c.gbr,.18*smoothstep(.2,1.,k2));c=clamp(mix(vec3(dot(c,vec3(.3,.5,.2))),c,1.5),0.,1.);
float h=hh(p),e2=.02,rim=smoothstep(.12,.5,z);vec2 g=vec2(hh(p+vec2(e2,0))-h,hh(p+vec2(0,e2))-h)/e2*rim;g/=sqrt(1.+dot(g,g)*.012);vec3 n=normalize(vec3(p/R-g*.055,z+.12));
vec3 b=c*(.5+.42*z+.13*h*z)*(.85+.4*E);b+=c*pow(1.-z,2.2)*.75;b*=1.-.34*exp(-dot(p*vec2(1.,1.5),p*vec2(1.,1.5))*6.);
b+=rim*(pow(max(dot(n,normalize(vec3(-.45,.62,.64))),0.),42.)*.62+pow(max(dot(n,normalize(vec3(.5,-.6,.6))),0.),18.)*.1);
float in_=1.-smoothstep(1.-3.*px/R,1.,l),k=exp(-max(l-1.,0.)*7.)*(.34+.4*E)*(1.-smoothstep(.84,.99,length(p)));o=vec4(mix(c*k,min(b,vec3(1.)),in_),mix(k,1.,in_));}`);
  const tx=n=>{const t=gl.createTexture(),f=gl.createFramebuffer();gl.bindTexture(gl.TEXTURE_2D,t);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA16F,n,n,0,gl.RGBA,gl.HALF_FLOAT,null);[[gl.TEXTURE_MIN_FILTER,gl.LINEAR],[gl.TEXTURE_MAG_FILTER,gl.LINEAR],[gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE],[gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE]].forEach(([k,v])=>gl.texParameteri(gl.TEXTURE_2D,k,v));gl.bindFramebuffer(gl.FRAMEBUFFER,f);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,t,0);return {t,f,n};};
  let V=[tx(128),tx(128)], Q=[tx(128),tx(128)], M=[tx(256),tx(256)], X=tx(128), T=5, was=0, seen=true, on=false, wake=0, now5=want.map(hex), res=2, slow=0;
  gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),gl.STATIC_DRAW);gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,2,gl.FLOAT,false,0,0);
  const run=([p,U],to,a,b,set)=>{gl.useProgram(p);gl.bindFramebuffer(gl.FRAMEBUFFER,to?to.f:null);const n=to?to.n:cv.width;gl.viewport(0,0,n,n);gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,a.t);gl.uniform1i(U.A,0);if(b){gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,b.t);gl.uniform1i(U.B,1);}if(set) set(U);gl.drawArrays(gl.TRIANGLES,0,3);};
  const P=new Float32Array(24), K=new Float32Array(6);
  const step1=dt=>{P.fill(0);K.fill(0);let n=0;for(const [id,f] of ptr){if(n<6){const k=Math.min(1,dt*18);f.vx+=((f.x-f.lx)/dt-f.vx)*k;f.vy+=((f.y-f.ly)/dt-f.vy)*k;f.lx=f.x;f.ly=f.y;P.set([f.x,f.y,f.vx*1.15,f.vy*1.15],n*4);K[n++]=f.poke?-9:f.down||f.hover?24:0;f.poke=false;}if(!f.down&&!f.hover) ptr.delete(id);}
    run(push,V[1],V[0],M[0],U=>{gl.uniform1f(U.dt,dt);gl.uniform4fv(U.P,P);gl.uniform1fv(U.K,K);});V.reverse();run(div,X,V[0]);for(let i=0;i<14;i++){run(prs,Q[1],Q[0],X);Q.reverse();}run(sub,V[1],V[0],Q[0]);V.reverse();run(map,M[1],M[0],V[0],U=>gl.uniform1f(U.dt,dt));M.reverse();};
  const paint=()=>{const s=Math.min(900,Math.round(cv.clientWidth*Math.min(res,devicePixelRatio)));if(cv.width!==s||cv.height!==s) cv.width=cv.height=s;run(show2,null,M[0],null,U=>{gl.uniform3fv(U.C,now5.flat());gl.uniform1f(U.T,T);gl.uniform1f(U.E,level);gl.uniform1f(U.R,.76+.02*level);gl.uniform1f(U.px,2/s);});};
  const tick=t=>{const gap=t-was,dt=Math.min(.033,Math.max(.004,gap/1000));was=t;slow=gap>26?slow+1:Math.max(0,slow-1);if(slow>40&&res>.8) res*=.75,slow=0;if(!calm) T+=dt*flow*4;level+=(E-level)*Math.min(1,dt*4);now5=now5.map((c,i)=>{const w=hex(want[i]);return c.map((x,k)=>x+(w[k]-x)*Math.min(1,dt*3));});step1(dt);paint();
    if(seen&&(!calm||t<wake)) requestAnimationFrame(tick);else on=false;};
  const go=()=>{wake=performance.now()+4000;if(!on&&seen){on=true;requestAnimationFrame(t=>{was=t-16;tick(t);});}};draw=go;
  const at=(e,f)=>{const r=cv.getBoundingClientRect();f.x=(e.clientX-r.left)/r.width*2-1;f.y=1-(e.clientY-r.top)/r.height*2;const d=Math.hypot(f.x,f.y);if(d>.74){const k=(.74+.1*(1-Math.exp((.74-d)*5)))/d;f.x*=k;f.y*=k;}return f;};
  const fresh=(e,o)=>{const f=at(e,{vx:0,vy:0,...o});f.lx=f.x;f.ly=f.y;ptr.set(e.pointerId,f);go();};
  cv.onpointerdown=e=>{try{cv.setPointerCapture(e.pointerId);}catch(x){}fresh(e,{down:true,poke:true});};
  cv.onpointermove=e=>{const f=ptr.get(e.pointerId);if(f) at(e,f),go();else if(e.pointerType==='mouse') fresh(e,{hover:true});};
  cv.onpointerup=cv.onpointercancel=cv.onpointerleave=e=>{const f=ptr.get(e.pointerId);if(f) f.down=f.hover=false;};
  cv.addEventListener('webglcontextlost',()=>cv.parentNode.classList.add('still'));
  new IntersectionObserver(x=>{seen=x[0].isIntersecting;if(seen) go();}).observe(cv);
}else cv.parentNode.classList.add('still');
window.setOrb=c=>{want=c;draw();};
}
