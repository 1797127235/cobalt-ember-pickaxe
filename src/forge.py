import sys,math,io,json,base64,zipfile,pathlib

import numpy as np
from PIL import Image
root=pathlib.Path(__file__).resolve().parents[1]
out=root/'dist'
out.mkdir(exist_ok=True)
PALETTES={'cobaltEmber': [[0,0,0],[.05,.24,.56],[.18,.50,.85],[.92,.54,.22],[1,.78,.44]]}
def bayer(n):
 if n==2:return np.array([[0,2],[3,1]],dtype=float)
 b=bayer(n//2)
 return np.block([[4*b,4*b+2],[4*b+3,4*b+1]])
R=np.random.default_rng(315)
B=bayer(4)
pal=np.array([[2,3,9],[4,10,24],[7,24,58],*np.array(PALETTES['cobaltEmber'][1:3])*255,[114,177,254],[107,49,19],[214,117,44],[255,193,97],[255,223,154],[255,244,211]])
atlas=Image.new('RGB',(512,512),(3,6,14));pos=[2,2,0];cache={}
def uv(w,h,mat,side,flip):
 key=w,h,mat,side
 if key not in cache:
  W,H=max(3,round(w*11)),max(3,round(h*11))
  if pos[0]+W+2>512:pos[:]=[2,pos[1]+pos[2]+4,0]
  x,y=pos[:2];assert y+H+2<512,(x,y,W,H)
  pos[0]+=W+4;pos[2]=max(pos[2],H)
  j,i=np.mgrid[:H,:W];u=(i+.5)/W;v=(j+.5)/H
  edge=np.minimum.reduce([i,j,W-1-i,H-1-j])
  grain=R.normal(size=(H,W))
  noise=np.array(Image.fromarray(R.normal(size=(H//4+1,W//4+1)).astype('f')).resize((W,H),Image.Resampling.BICUBIC))
  s=.76*grain+.6*noise+B[j%4,i%4]/16
  a=1.2+s+.85*(edge<1)+.6*(side=='up')
  if mat=='blade':
   a+=.65+1.5*np.exp(-v*6)+.6*np.sin(8*u+3*v)-1.6*v
   a=np.where((j<=1)&(s>.35),8+s,a)
   a=np.where((j<4)&(s>1.35),7+s,a)
  if mat=='gold':a=7.9+s*.88-1.8*v+.7*np.cos(7*u)
  if mat=='rim':a+=1.6
  if mat=='core':a=10-5*np.hypot(u-.5,v-.5)+.76*s
  if mat=='wrap':a+=.5+1.4*(i==1)-1.0*(i>W*.72)
  if mat=='shaft':a+=1.2*np.cos(12*u)+.4*np.cos(41*v)
  if mat=='onyx':a-=.8
  if mat not in ['gold','core']:a=np.where((a>2.5)&(grain>1.91),8+noise,np.where(a>6,a,np.minimum(a,5)) if mat=='blade' else np.minimum(a,5))
  rgb=pal[np.clip(np.floor(a).astype(int),0,10)]
  tile=Image.fromarray(np.pad(rgb.astype('uint8'),((2,2),(2,2),(0,0)),mode='edge'))
  atlas.paste(tile,(x-2,y-2));cache[key]=[z/32 for z in [x,y,x+W,y+H]]
 a,b,c,d=cache[key];return [c,b,a,d] if flip else [a,b,c,d]
E=[]
def box(x,y,z,w,h,d,m,angle=0,flip=False):
 F={}
 for face in ['east','west','up','down','south','north']:
  s='side' if face in ('east','west') else ('front' if face in ('north','south') else face)
  F[face]={'texture':'#metal','uv':uv(d if s=='side' else w,d if s in ('up','down') else h,m,s,flip)}
 p=[x,y,z];dims=[w,h,d];e={'from':[round(t-r/2,5) for t,r in zip(p,dims)],'to':[round(t+r/2,5) for t,r in zip(p,dims)],'faces':F}
 if angle:e['rotation']={'origin':p,'axis':'z','angle':angle}
 E.append(e)
box(8,7.68,8,1.02,14.3,1.02,'shaft')
for j in range(8):
 box(8,1.95+.72*j,8,1.16,.49,1.15,'wrap')
for y in [.8,1.38,7.52,8.13,10.85,11.41,14.85]:
 box(8,y,8,1.4,.28,1.38,'gold')
box(8,1.09,8,1.56,.34,1.54,'onyx')
box(8,.5,8,1,.48,1,'rim')
box(8,7.84,8,1.56,.35,1.52,'onyx')
box(8,11.15,8,1.68,.34,1.63,'rim')
box(8,15.21,8,1.2,.48,1.22,'rim')
box(8,13.06,8,3.1,2.72,2.26,'onyx')
for sign in (-1,1):
 def wing(x,y,w,h,d,m,angle=0):
  box(8+sign*x,y,8,w,h,d,m,-sign*angle,sign<0)
 wing(2.3,13.13,2.44,2.08,1.8,'blade')
 wing(3.26,13.12,.33,2.29,1.95,'gold')
 wing(4.45,12.62,2.55,1.78,1.49,'blade',22.5)
 wing(5.66,11.9,1.88,1.4,1.23,'blade',45)
 wing(6.62,10.9,1.62,1.05,1,'blade',45)
 wing(7.33,9.82,1.54,.64,.69,'blade',45)
 wing(7.89,9.13,.98,.34,.4,'gold',45)
 wing(2.17,12.15,1.55,.29,1.9,'rim')
 wing(1.42,13.06,.25,2.83,2.43,'gold')
 wing(2.08,14.30,1.5,.4,1.53,'rim')
 wing(1.97,14.56,1.12,.16,1.3,'gold')
 wing(1.25,11.96,.9,.49,1.94,'rim',45)
 for size,depth,m in [(2.21,1.19,'rim'),(1.86,1.31,'onyx'),(1.44,1.42,'gold'),(1.12,1.53,'onyx'),(.74,1.64,'core')]:
  box(8,13.08,8+sign*depth,size,size,.17,m,45)
 for y in [1.08,7.84,11.15]:
  box(8,y,8+sign*.8,.43,.43,.16,'core',45)
 for j in range(3):
  box(8,10.37-j*.54,8+sign*.52,.26,.26,.065,'gold' if not j else 'rim',45)
def pose(r,t,s):return dict(rotation=r,translation=t,scale=[s]*3)
model=dict(gui_light='front',textures={'particle':'minecraft:item/ember_head','metal':'minecraft:item/ember_head'},elements=E,display={'gui':pose([14,-24,-38],[0,-.4,0],1.04),'ground':pose([0,0,-35],[0,3,0],.53),'fixed':pose([0,180,38],[0,0,0],.92)})
for hand,s in [('right',1),('left',-1)]:
 model['display']['firstperson_'+hand+'hand']=pose([0,-58*s,-18*s],[1.1,3.15,1],.78)
 model['display']['thirdperson_'+hand+'hand']=pose([0,-90*s,-12*s],[0,2.8,1],.89)
