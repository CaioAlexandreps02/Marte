import numpy as np, math, rasterio, json
from scipy.ndimage import gaussian_filter, map_coordinates
from PIL import Image
R=3396190.0; lon0=77.23378269317607; lat0=18.362535161135078
W,H=31.0,25.0; px=40  # px per km
d=rasterio.open(r'C:\Caio\Jogo Marte\ferramentas\terreno\cache\ctx_20m.tif'); z=d.read(1).astype(float)
z[z<-1e30]=np.nan
latc=lat0+ (H/2*1000)/R*180/math.pi; c=math.cos(math.radians(latc))
nx,nz=int(W*px),int(H*px)
xs=np.linspace(0,W,nx)*1000; zs=np.linspace(H,0,nz)*1000
X,Z=np.meshgrid(xs,zs)
lon=lon0+np.degrees(X/(R*c)); lat=lat0+np.degrees(Z/R)
ex=np.radians(lon)*R; ny=np.radians(lat)*R
col=(ex-d.bounds.left)/20.0; row=(d.bounds.top-ny)/20.0
valid=(col>=0)&(col<d.shape[1]-1)&(row>=0)&(row<d.shape[0]-1)
zf=np.where(np.isnan(z),np.nanmedian(z),z)
h=map_coordinates(zf,[row,col],order=1,mode='nearest')
nanm=map_coordinates(np.isnan(z).astype(float),[row,col],order=1,mode='nearest')>0.5
miss=(~valid)|nanm
# fill missing smoothly with blurred known + fade
known=np.where(miss,np.nan,h); fill=np.nanmedian(known)
hf=np.where(miss,fill,h); hb=gaussian_filter(hf,25); h=np.where(miss,hb,h)
hs=gaussian_filter(h,1.2); gy,gx=np.gradient(hs,1000/px); gy=-gy
s=np.arctan(np.hypot(gx,gy)*2.0); a=np.arctan2(-gx,gy); az=np.radians(360-315+90); el=np.radians(40)
shade=np.clip(np.sin(el)*np.cos(s)+np.cos(el)*np.sin(s)*np.cos(az-a),0,1)
n=(h-np.nanpercentile(h,1))/(np.nanpercentile(h,99)-np.nanpercentile(h,1)); n=np.clip(n,0,1)
pal=np.array([[74,42,26],[122,73,45],[143,91,57],[185,134,87],[201,166,125],[227,196,154]],float)/255
idx=n*(len(pal)-1); i=np.floor(idx).astype(int).clip(0,len(pal)-2); f=(idx-i)[...,None]
rgb=pal[i]*(1-f)+pal[i+1]*f
rgb=rgb*(0.35+0.85*shade[...,None])
lake=h<-2560
rgb[lake]=rgb[lake]*0.6+np.array([0.16,0.22,0.26])*0.4
rgb[miss]=rgb[miss]*0.75
img=(np.clip(rgb,0,1)*255).astype(np.uint8)
Image.fromarray(img).save(__import__('os').path.join(__import__('os').path.dirname(__file__),'mapa.png'))
print(img.shape, miss.mean())
