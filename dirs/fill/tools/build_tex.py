# GeoCrazy relief texture in the world LAEA projection (centre -128,58), graded like the Antarctica/animals videos.
import sys, math, numpy as np, cv2, pickle
cv2.setNumThreads(4)
R=6371.0088; LON0,LAT0=-128.0,58.0
ne=cv2.imread('/home/claude/data/ne1.jpg',cv2.IMREAD_COLOR)[:,:,::-1].copy(); HH,WW=ne.shape[:2]
G=pickle.load(open('/home/claude/fill/data/geo.pkl','rb'))
def inv(x,y):
    rho=np.hypot(x,y); c=2*np.arcsin(np.clip(rho/(2*R),-1,1)); p0=math.radians(LAT0)
    sc,cc=np.sin(c),np.cos(c)
    lat=np.arcsin(np.clip(cc*math.sin(p0)+np.where(rho>0,y*sc*math.cos(p0)/np.maximum(rho,1e-9),0),-1,1))
    lon=LON0+np.degrees(np.arctan2(x*sc,rho*math.cos(p0)*cc-y*math.sin(p0)*sc))
    return (lon+540)%360-180,np.degrees(lat),c
def grade(rgb):
    hsv=cv2.cvtColor(rgb,cv2.COLOR_RGB2HSV).astype(np.float32)
    hsv[...,1]*=1.45; hsv[...,2]*=0.9
    return cv2.cvtColor(np.clip(hsv,0,255).astype(np.uint8),cv2.COLOR_HSV2RGB)
# land mask from the raster itself (NE1 ocean is a flat blue-ish); use colour distance to its ocean tone
def build(x0,y0,x1,y1,kpp,name,q=92):
    w,h=int((x1-x0)/kpp),int((y1-y0)/kpp); out=np.empty((h,w,3),np.uint8); ang=np.empty((h,w),np.float32)
    for i in range(0,h,512):
        ys=y1-(np.arange(i,min(h,i+512))+0.5)*kpp; xs=x0+(np.arange(w)+0.5)*kpp
        X,Y=np.meshgrid(xs,ys); lon,lat,c=inv(X,Y)
        mx=((lon+180)/360*WW-0.5).astype(np.float32); my=((90-lat)/180*HH-0.5).astype(np.float32)
        out[i:i+512]=cv2.remap(ne,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP); ang[i:i+512]=c
    # ocean detection: NE1 water is blue dominant
    f=out.astype(np.int16); water=((f[...,2]>f[...,0]+12)&(f[...,2]>f[...,1]-6)).astype(np.uint8)
    water=cv2.medianBlur(water*255,5)
    land=(255-water).astype(np.float32)/255
    land=cv2.GaussianBlur(land,(0,0),0.8)
    gl=cv2.resize(cv2.GaussianBlur(cv2.resize(land,(w//4,h//4),interpolation=cv2.INTER_AREA),(0,0),max(1.5,30/kpp/4)),(w,h))
    OCEAN=np.array([18,52,92],np.float32); DEEP=np.array([12,34,66],np.float32)
    gl3=gl[...,None]
    sea=DEEP*(1-gl3)+OCEAN*gl3+gl3**2*np.array([20,34,40],np.float32)
    a=land[...,None]; res=grade(out).astype(np.float32)*a+sea*(1-a)
    # globe edge: fade to space beyond ~84 deg from centre
    edge=np.clip((ang-math.radians(78))/math.radians(8),0,1)[...,None]
    res=res*(1-edge)+np.array([6,10,20],np.float32)*edge
    cv2.imwrite(f'/home/claude/fill/data/{name}.jpg',np.clip(res,0,255).astype(np.uint8)[:,:,::-1],[cv2.IMWRITE_JPEG_QUALITY,q])
    print(name,w,h,flush=True)
which=sys.argv[1:] or ['near','mid','far']
if 'near' in which: build(-5600,-2200,1400,3800,1.2,'tex_near')
if 'mid' in which: build(-6500,-4600,4800,3600,2.6,'tex_mid')
if 'far' in which: build(-11000,-11000,11000,11000,7.0,'tex_far')
