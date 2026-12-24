let bg=document.createElement("canvas");bg.width=bg.height=512;let bc=bg.getContext("2d"),bgc=bc.createRadialGradient(256,256,1,256,256,340);bgc.addColorStop(0,"#101c32");bgc.addColorStop(1,"#03050a");bc.fillStyle=bgc;bc.fillRect(0,0,512,512);scene.background=new T.CanvasTexture(bg);scene.background.colorSpace=T.SRGBColorSpace;
function trace(u,s){
 const path=tools[tool].path,f=u*(path.length-1),i=Math.min(path.length-2,Math.floor(f)),a=f-i;
 let x=path[i][0]*(1-a)+path[i+1][0]*a,y=path[i][1]*(1-a)+path[i+1][1]*a;
 return [(tool==='sword'||tool==='pickaxe'||tool==='shovel')?x*s:x,y]
}
let paused=false,time=0,prev=performance.now(),dustOn=true;
const n=1550,geo=new T.BufferGeometry(),pos=new Float32Array(n*3),rgb=new Float32Array(n*3),sz=new Float32Array(n);
for(let [k,v,num] of [['position',pos,3],['hue',rgb,3],['radius',sz,1]])geo.setAttribute(k,new T.BufferAttribute(v,num))
const points=new T.Points(geo,new T.ShaderMaterial({transparent:true,blending:T.AdditiveBlending,depthWrite:false,vertexShader:'attribute vec3 hue;attribute float radius;varying vec3 col; void main(){col=hue;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);gl_PointSize=radius;}',fragmentShader:'varying vec3 col;void main(){vec2 a=abs(gl_PointCoord-.5);float d=length(a);float g=exp(-d*d*21.)*.45+step(max(a.x,a.y),.135)*.92;gl_FragColor=vec4(col*g*1.15,1.);}' }));points.frustumCulled=false;obj.add(points)
const flares=[]
let map=document.createElement('canvas');map.width=map.height=128;let ctx=map.getContext('2d'),grad=ctx.createRadialGradient(64,64,0,64,64,64);[1,.48,.19,.055,0].forEach((v,i)=>grad.addColorStop([0,.11,.24,.53,1][i],'rgba(255,255,255,'+v+')'));ctx.fillStyle=grad;ctx.fillRect(0,0,128,128);let spriteMap=new T.CanvasTexture(map);
for(let s of [-1,1])for(let z of [-1,1]){let sp=new T.Sprite(new T.SpriteMaterial({map:spriteMap,blending:T.AdditiveBlending,color:0xffb13f,depthWrite:false,transparent:true}));obj.add(sp);flares.push({s,z,sp})}
function frame(t){
 t=t%1;let f=Math.floor(t*60)%60;if(!image)return;
 if(f!==last){surface.drawImage(image,f%10*512,Math.floor(f/10)*512,512,512,0,0,512,512);tex.needsUpdate=true;last=f}
 let scale=render.domElement.height*zoom/840
 const pts=tools[tool][variant].sparks[f];
 geo.setDrawRange(0,pts.length);
 for(let j=0;j<pts.length;j++){
  const [x,y,z,size,r,g,b]=pts[j];
  pos.set([x/100,y/100,z/100],j*3);
  rgb.set([r/255,g/255,b/255],j*3);
  sz[j]=size*.15*scale;
 }
 if(variant==='awake') t=t*2%1;
 for(let k in geo.attributes)geo.attributes[k].needsUpdate=true
 let x=Math.max(0,Math.min(8.1,(t-.055)*12.4))
 for(let {sp,s,z} of flares){let [px,py]=trace(Math.min(1,x/8),s);sp.visible=tool==="sword"||s===1||tool==="shovel"||tool==="pickaxe";sp.position.set(px,py,z*(x<1.4?1.75:1.05));sp.scale.setScalar(3.4+.7*Math.sin(t*23));sp.material.opacity=(variant==='awake'?1:.22)*Math.max(0,Math.min(1,t*17,(.79-t)*11))}
 paint()
}
function toggle(){paused=!paused;play.textContent=paused?'播放':'暂停'}
let play=document.createElement('button');play.textContent='暂停';play.onclick=toggle;document.querySelector('nav').append(play);
let dust=document.createElement('button');dust.textContent='隐藏粒子';dust.onclick=()=>{points.visible=dustOn=!dustOn;dust.textContent=dustOn?'隐藏粒子':'显示粒子';paint()};document.querySelector('nav').append(dust);
onresize=resize;resize();preset(0);choose(tool)
function animate(now){let delta=now-prev;prev=now;if(!paused){time+=Math.max(0,Math.min(delta,125));frame(time/3000)}requestAnimationFrame(animate)}
if(!location.search.includes('capture'))requestAnimationFrame(animate)
