from forge import atlas,base64,cache,Image,io,json,model,np,out,root,zipfile
from PIL import ImageDraw
from copy import deepcopy
N=60
tiles=Image.new('RGB',(512*10,512*6));dust=Image.new('RGBA',(256*10,128*6))
rng=np.random.default_rng(450)
p=rng.random((365,8))
raw=np.array(atlas,dtype=float)
Y,X=np.mgrid[:512,:512]
phase=np.full((512,512),.05);power=np.zeros_like(phase);speck=rng.uniform(.55,1.1,phase.shape)
for (w,h,m,s),uvs in cache.items():
 x,y,b,c=[round(a*32) for a in uvs]
 sl=np.s_[y-2:c+2,x-2:b+2];u=(X[sl]-x+.5)/(b-x);v=(Y[sl]-y+.5)/(c-y)
 if m=='blade':
  t,d={2.44:(.09,.14),2.55:(.23,.16),1.88:(.39,.11),1.62:(.5,.1),1.54:(.6,.10)}[{1.8:2.44,1.49:2.55,1.23:1.88,1:1.62,.69:1.54}.get(w,w)]
  phase[sl]=t+d*(u if s!='side' else .75)+.038*v
  power[sl]=(.88 if s=='up' else .25+.85*np.exp(-v*3.3))
 elif m=='core':power[sl]=1.2
 elif m=='gold' or m=='rim':
  phase[sl]=(.71 if w==.98 else .02 if w<2 else .15)+.1*u
  power[sl]=.94
 elif m in ['shaft','wrap']:phase[sl]=.55+.35*v;power[sl]=.28
for frame in range(N):
 t=frame/N
 dt=(t-phase+.5)%1-.5
 shine=(np.exp(-(dt/.042)**2)+.42*np.exp(-((dt-.047)/.091)**2))*power*speck
 rgb=raw+shine[...,None]*[282,161,39]+np.maximum(0,shine-.78)[...,None]*[100,136,245]
 tiles.paste(Image.fromarray(np.minimum(255,rgb).astype('uint8')),(frame%10*512,frame//10*512))
 a=Image.new('RGBA',(256,128));g=ImageDraw.Draw(a)
 for j,(b,q,r,s,z,o,f,l) in enumerate(p):
  side=(-1)**j;u=8*b;birth=(.04+.085*u+(r-.5)*(.19 if j<215 else 1))%1
  age=((t-birth)%1)/(.23+.36*z)
  if age>=1:continue
  x=128+11.7*side*(u+age*(q*3-.45)+.37*np.sin(age*6+o*6))
  y=61+11.7*(max(u-3,0)**1.55*.34-(1.1+age*(1.2+s*3))+(l-.5)*1.4)
  fade=min(1,age*10,(1-age)*2.1)
  if fade<.17:continue
  color=(255,197,96) if f<.46 else (66,143,255)
  rr=int(fade*(1.1 if j%6 else 2.1))
  g.rectangle((int(x),int(y),int(x)+rr,int(y)+rr),fill=tuple(int(ch*fade) for ch in color)+(255,))
 dust.paste(a,(frame%10*256,frame//10*128))
def png(im):
 b=io.BytesIO();im.save(b,'PNG');return b.getvalue()
metal=png(tiles);particles=png(dust)
tpl=(root/'src/viewer.html').read_text(encoding='utf-8').replace('onresize=resize;resize();preset(0)',(root/'src/fx.js').read_text(encoding='utf-8')).replace('01</small>','02</small>').replace('钻石镐　·　Java 版','钻石镐　·　流光与星尘').replace('#152747','#101c32').replace('nav{position','nav{max-width:60vw;justify-content:flex-end;position').replace('nav{top:auto','nav{max-width:none;top:auto')
(out/'EmberFlow.html').write_text(tpl.replace('@lib','/*'+(root/'vendor/three.LICENSE').read_text(encoding='utf-8')+'*/\n'+(root/'vendor/three.js').read_text(encoding='utf-8')).replace('@model',json.dumps(model)).replace('@tex',base64.b64encode(metal).decode()))
game=deepcopy(model);game['textures']['dust']='minecraft:item/ember_dust'
for z in [7.31,8.69]:
 game['elements'].append({'from':[-3,7.28,z],'to':[19,18.28,z],'shade':False,'faces':{side:{'texture':'#dust','uv':([0,0,16,16] if side=='south' else [16,0,0,16])} for side in ['north','south']}})
for version,num in [('1.21.4',46),('1.21.5',55)]:
 with zipfile.ZipFile(out/('EmberFlow-'+version+'.zip'),'w',8) as z:
  z.writestr('pack.mcmeta',json.dumps({'pack':{'pack_format':num,'description':'Cobalt Ember | Animated 3D Pickaxe'}}))
  z.writestr('assets/minecraft/models/item/diamond_pickaxe.json',json.dumps(game,indent=2))
  z.writestr('assets/minecraft/items/diamond_pickaxe.json',json.dumps({'model':{'type':'minecraft:model','model':'minecraft:item/diamond_pickaxe'}}))
  for n,im,w,h in [('head',metal,512,512),('dust',particles,256,128)]:
   path='assets/minecraft/textures/item/ember_'+n+'.png'
   z.writestr(path,im);z.writestr(path+'.mcmeta',json.dumps({'animation':dict(width=w,height=h,frametime=1,interpolate=False)}))
