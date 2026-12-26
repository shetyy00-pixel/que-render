# Short «How many COUNTRIES fit in the USA?» (1080x1920, 60 fps)
#   render.py still hoja.jpg t1 t2 …  |  render.py video parte.mp4 t0 t1  |  render.py claves
import math,sys,json,functools,subprocess,pickle,os
import numpy as np,cv2; cv2.setNumThreads(1)
from PIL import Image,ImageDraw,ImageFont
HERE=os.path.dirname(os.path.abspath(__file__));AS=HERE+'/as';DA=HERE+'/data'
WD,HT,FPS=1080,1920,60;DARK=(27,22,44);CREAM=(255,247,228);KM=2.0;X0,Y1=-5600,6200
TL=json.load(open(DA+'/timeline.json'));LINES=TL['lines'];LN={l['id']:l for l in LINES};END,TOTAL=TL['end'],TL['total'];NF=int(round(TOTAL*FPS))
F_L,F_R=f'{AS}/lucky.ttf',f'{AS}/rubik.ttf'
cl=lambda v,a=0.,b=1.:max(a,min(b,v));lerp=lambda a,b,u:a+(b-a)*u
w_=lambda i,k:LN[i]['words'][k][1];S=lambda i:LN[i]['t0'];E=lambda i:LN[i]['t1']
def ease(v): v=cl(v);return v*v*(3-2*v)
def eout(v,p=3): return 1-(1-cl(v))**p
def back(v,s=1.7): v=cl(v);return 1+(s+1)*(v-1)**3+s*(v-1)**2
@functools.lru_cache(None)
def font(p,s):
    f=ImageFont.truetype(p,s)
    if p==F_R: f.set_variation_by_axes([900])
    return f
def over(fr,spr,M,alpha=1.,tint=None):
    """pega un sprite RGBA con homografía M sólo en su caja"""
    h,w=spr.shape[:2];q=np.array([[0,0,1],[w,0,1],[w,h,1],[0,h,1.]]).T;v=M@q;v=v[:2]/v[2]
    x0,y0=max(0,int(v[0].min())-1),max(0,int(v[1].min())-1);x1,y1=min(WD,int(v[0].max())+2),min(HT,int(v[1].max())+2)
    if x1<=x0 or y1<=y0 or alpha<=0: return
    s=cv2.warpPerspective(spr,np.array([[1,0,-x0],[0,1,-y0],[0,0,1.]])@M,(x1-x0,y1-y0),flags=cv2.INTER_LINEAR)
    a=s[...,3:].astype(np.float32)*(alpha/255);c=s[...,:3].astype(np.float32)
    if tint is not None: c=c*(1-tint[1])+np.array(tint[0],np.float32)*tint[1]
    r=fr[y0:y1,x0:x1];r[:]=(r*(1-a)+c*a).astype(np.uint8)
def lod(rgba):
    o=[rgba]
    for _ in range(2):
        q=o[-1];h,w=q.shape[0]//2*2,q.shape[1]//2*2
        if min(h,w)<8: break
        a=q[:h,:w,3:].astype(np.float32)/255;pm=cv2.resize(np.dstack([q[:h,:w,:3]*a,a]).astype(np.float32),None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA)
        o.append(np.dstack([(pm[...,:3]/np.maximum(pm[...,3:],1e-3)).clip(0,255),pm[...,3]*255]).astype(np.uint8))
    return o
def np4(im): return np.array(im.convert('RGBA'))
def blit(fr,spr,x,y,scale=1.,alpha=1.,rot=0.,anchor=(.5,.5),sx=1.,sy=1.):
    if alpha<=.004 or scale<=.01: return
    h,w=spr.shape[:2]
    if scale<.5: 
        q=max(scale*1.0,.02);spr=cv2.resize(spr,None,fx=q,fy=q,interpolation=cv2.INTER_AREA);h2,w2=spr.shape[:2];kx,ky=scale*w/w2,scale*h/h2;h,w=h2,w2
    else: kx=ky=scale
    a=math.radians(rot);c,n=math.cos(a),math.sin(a);kx*=sx;ky*=sy;ax,ay=anchor[0]*w,anchor[1]*h
    over(fr,spr,np.array([[c*kx,-n*ky,x-c*kx*ax+n*ky*ay],[n*kx,c*ky,y-n*kx*ax-c*ky*ay],[0,0,1.]]),alpha)
@functools.lru_cache(None)
def txt(s,size,fill=(255,255,255),stroke=8,path=F_L,grad=None):
    f=font(path,size);b=f.getbbox(s,stroke_width=stroke);W,H=b[2]-b[0]+20,b[3]-b[1]+26;o=(-b[0]+8,-b[1]+6)
    im=Image.new('RGBA',(W,H));d=ImageDraw.Draw(im);d.text((o[0]+2,o[1]+8),s,font=f,fill=DARK+(200,),stroke_width=stroke,stroke_fill=DARK+(200,));d.text(o,s,font=f,fill=fill,stroke_width=stroke,stroke_fill=DARK)
    if grad:
        m=Image.new('L',(W,H));ImageDraw.Draw(m).text(o,s,font=f,fill=255);t=np.linspace(0,1,H)[:,None,None];g=(np.array(grad[0])*(1-t)+np.array(grad[1])*t).repeat(W,1).astype(np.uint8);im.paste(Image.fromarray(g),(0,0),m)
    return np4(im)
@functools.lru_cache(None)
def pill(s,code=None,size=34,bg=CREAM,col=DARK):
    f=font(F_R,size);w=int(f.getlength(s));p=int(size*.5);h=int(size*1.55);fx=int(size*1.5) if code else 0;im=Image.new('RGBA',((w+2*p+fx+12)*2,(h+14)*2));d=ImageDraw.Draw(im)
    d.rounded_rectangle([8,14,(w+2*p+fx+10)*2,(h+10)*2],24,fill=DARK+(150,));d.rounded_rectangle([4,4,(w+2*p+fx+6)*2,(h+4)*2],24,fill=bg,outline=DARK,width=7);im=im.resize((im.width//2,im.height//2),Image.LANCZOS);d=ImageDraw.Draw(im)
    if code: g=Image.open(f'{AS}/flags/{code}.png').resize((int(size*1.3),int(size*.95)),Image.LANCZOS);q=(p,(h-g.height)//2+3);im.paste(g,q);d.rectangle([q[0]-1,q[1]-1,q[0]+g.width,q[1]+g.height],outline=DARK,width=2)
    d.text((p+fx+4,h/2+3),s,font=f,fill=col,anchor='lm');return np4(im)
@functools.lru_cache(None)
def emo(ch,s=128):
    im=Image.new('RGBA',(150,150));ImageDraw.Draw(im).text((6,6),ch,font=ImageFont.truetype(f'{AS}/NotoColorEmoji.ttf',109),embedded_color=True);return np4(im.crop(im.getbbox()).resize((s,s),Image.LANCZOS))
@functools.lru_cache(None)
def eyes(e,look=0,mouth=0):
    """ojos grandes de dibujo animado (lienzo 420x330, distancia entre ojos 150)"""
    k=3;im=Image.new('RGBA',(420*k,330*k));d=ImageDraw.Draw(im);D=DARK
    for s in(-1,1):
        cx,cy=(210+s*74)*k,130*k;rx,ry=(66*k,76*k) if e in('susto','sudor') else (64*k,66*k)
        if e=='ciego' or e=='feliz':
            if e=='feliz': d.arc([cx-50*k,cy-40*k,cx+50*k,cy+60*k],195,345,fill=(255,255,255),width=26*k);d.arc([cx-46*k,cy-36*k,cx+46*k,cy+56*k],198,342,fill=D,width=15*k)
            else: d.ellipse([cx-rx,cy-ry*.35,cx+rx,cy+ry*.35],fill=(255,255,255),outline=D,width=9*k);d.line([cx-rx+6*k,cy,cx+rx-6*k,cy],fill=D,width=9*k)
            continue
        d.ellipse([cx-rx,cy-ry,cx+rx,cy+ry],fill=(255,255,255),outline=D,width=9*k)
        r=(20 if e=='susto' else 27)*k;px=cx+look*24*k-s*6*k;py=cy+(6 if e!='normal' else 16)*k
        d.ellipse([px-r,py-r*1.1,px+r,py+r*1.1],fill=D);d.ellipse([px-r*.6,py-r*.75,px-r*.05,py-r*.2],fill=(255,255,255))
        if e in('normal','chulo'):
            d.chord([cx-rx,cy-ry,cx+rx,cy+ry],187,353,fill=(228,222,226),outline=D,width=9*k)
        if e in('chulo','enfado'): d.line([cx-s*62*k,cy-(48 if e=='chulo' else 40)*k,cx+s*62*k,cy-(88 if e=='chulo' else 98)*k],fill=D,width=17*k)
        if e in('sudor',): d.line([cx-s*52*k,cy-104*k,cx+s*50*k,cy-84*k],fill=D,width=12*k)
    if e in('sudor','susto'):
        for x,y,r in((352,70,15),(66,96,11)): d.polygon([(x*k,(y-2.1*r)*k),((x-r)*k,y*k),((x+r)*k,y*k)],fill=(130,205,255));d.ellipse([(x-r)*k,(y-r)*k,(x+r)*k,(y+r)*k],fill=(130,205,255),outline=D,width=3*k)
    x,y=210,252
    if mouth: d.ellipse([(x-36)*k,(y-34)*k,(x+36)*k,(y+34)*k],fill=(130,24,34),outline=D,width=8*k);d.chord([(x-24)*k,(y+2)*k,(x+24)*k,(y+28)*k],180,360,fill=(238,104,112))
    elif e=='feliz': d.chord([(x-46)*k,(y-50)*k,(x+46)*k,(y+34)*k],0,180,fill=(130,24,34),outline=D,width=8*k)
    elif e=='susto': d.ellipse([(x-15)*k,(y-18)*k,(x+15)*k,(y+18)*k],fill=(130,24,34),outline=D,width=6*k)
    elif e=='chulo': d.arc([(x-44)*k,(y-46)*k,(x+44)*k,(y+16)*k],25,150,fill=D,width=10*k)
    return np4(im.resize((420,330),Image.LANCZOS))
def polvo(fr,x,y,u,R):
    if not 0<=u<.4: return
    q=u/.4;ov=fr.copy()
    for j in range(8):
        d=(j-3.5)/3.5;r=int(R*(.13+.14*q)*(1.1-.3*abs(d)));p=(int(x+d*R*(.8+1.3*eout(q))),int(y-R*.25*eout(q)*(1.2-abs(d))));cv2.circle(ov,p,r,(246,238,220),-1,cv2.LINE_AA)
    cv2.addWeighted(ov,.8*(1-q),fr,1-.8*(1-q),0,fr)
@functools.lru_cache(None)
def sombra(): 
    a=np.zeros((60,200),np.uint8);cv2.ellipse(a,(100,30),(80,18),0,0,360,255,-1,cv2.LINE_AA);a=cv2.GaussianBlur(a,(0,0),4);return np.dstack([np.full((60,200,3),(12,14,30),np.uint8),a])
@functools.lru_cache(None)
def estrella():
    im=Image.new('RGBA',(180,180));ImageDraw.Draw(im).polygon([(90+(76 if i%2==0 else 34)*math.sin(i*math.pi/5),90-(76 if i%2==0 else 34)*math.cos(i*math.pi/5)) for i in range(10)],fill=(255,222,60),outline=DARK,width=10);return np4(im.resize((60,60),Image.LANCZOS))
@functools.lru_cache(None)
def num(n):
    f=font(F_L,150);s=str(n);w=int(f.getlength(s))+20;im=Image.new('RGBA',(w,170));ImageDraw.Draw(im).text((w/2,150),s,font=f,fill=(222,30,44),anchor='ms',stroke_width=3,stroke_fill=(140,10,24));return np4(im)
def chunks(ws):
    o=[];c=[]
    for w in ws:
        if c and (len(c)>=3 or len(' '.join(x[0] for x in c+[w]))>17): o.append(c);c=[]
        c.append(w)
        if w[0][-1] in '!?…' and w is not ws[-1]: o.append(c);c=[]
    if c: o.append(c)
    return o
@functools.lru_cache(None)
def sub(ws,hi):
    size=84
    while sum(font(F_R,size).getlength(w)+24 for w in ws)>980: size-=4
    f=font(F_R,size);L=[f.getlength(w) for w in ws];W=int(sum(L)+22*(len(ws)-1)+50);im=Image.new('RGBA',(W,140));d=ImageDraw.Draw(im)
    for q in(1,0):
        x=25
        for i,w in enumerate(ws):
            if q: d.text((x+2,76),w,font=f,fill=DARK,stroke_width=11,stroke_fill=DARK,anchor='lm')
            else: d.text((x,68),w,font=f,fill=(255,214,40) if i==hi else (255,255,255),stroke_width=9,stroke_fill=DARK,anchor='lm')
            x+=L[i]+22
    return np4(im)
def draw_subs(fr,t):
    for a,b,c in SUBS:
        if a<=t<b:
            hi=max([0]+[i for i,w in enumerate(c) if t>=w[1]-.04]);u=(t-a)/.12;blit(fr,sub(tuple(w[0] for w in c),hi),540,1445,.85+.15*back(u) if u<1 else 1);return
D=pickle.load(open(DA+'/sil.pkl','rb'));BIG=D['big'];PCS=D['pcs'];CITY=D['city']
rd=lambda f:cv2.imread(f)[...,::-1].copy()
def mips(a):
    m=[a]
    for _ in range(2): q=m[-1];m.append(cv2.resize(q[:q.shape[0]//2*2,:q.shape[1]//2*2],None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA))
    return m
ST,FL=[mips(rd(f'{DA}/{k}.jpg')) for k in('st','fl')]
# ---------------------------------------------------------------- tiempos clave
T_FR=w_('fr',0)-.10;T_GB=S('gb')-.02;T_JP=S('jp')-.02;T_IT=S('it')-.02;T_DE=S('de')-.02;T_OUT=w_('u3',2)-.02;T_IN=w_('u3',5)-.05
T_AK=w_('u4',4)+.12;T_AKF=S('u5')-.05;T_VA=S('va')-.12;RESET=END-.12
LAND=dict(FRA=T_FR,GBR=T_GB,JPN=T_JP,ITA=T_IT,DEU=T_DE);OUT_={k:T_OUT+.05*i for i,k in enumerate(('GBR','FRA','DEU','ITA','JPN'))}
# lluvia de países pequeños: primero los 48 estados, luego Alaska
def lluvia(ri,a,b):
    q={}
    for i,p in enumerate(PCS):
        if p['ri']==ri: q.setdefault(p['k'],[]).append(i)
    ks=sorted(q,key=lambda k:-max(PCS[i]['area'] for i in q[k]));r=np.random.default_rng(3+ri);ks=sorted(ks,key=lambda k:ks.index(k)+r.uniform(-9,9));n=len(ks)
    for j,k in enumerate(ks):
        for i in q[k]: PCS[i]['t']=a+(b-a)*(j/max(1,n-1))**.85
main={}
for i,p in enumerate(PCS):
    if p['k'] not in main or p['area']>PCS[main[p['k']]]['area']: main[p['k']]=i
lluvia(0,T_IN+.18,S('u4')+.35);lluvia(1,T_AK+.12,T_AKF)
for k,i in main.items():  # los trozos sueltos (islas) caen con su país o al abrirse su zona
    for p in PCS:
        if p['k']==k and p['ri']==PCS[i]['ri']: p['t']=PCS[i]['t']
CNT=sorted((PCS[i]['t'],k) for k,i in main.items());NC=len(CNT);assert NC==112
ORDP=sorted(range(len(PCS)),key=lambda i:PCS[i]['t'])
# ---------------------------------------------------------------- cámara
IN=(60,-330,.222);ALL=(-900,1150,.150)
CAM=[(T_FR-.30,T_FR+.12,60,-820,.40),(T_GB-.36,T_GB+.05,-1500,330,.40),(T_JP-.34,T_JP+.12,1500,-230,.38),(T_IT-.34,T_IT+.05,300,-560,.40),(T_DE-.34,T_DE+.12,500,360,.42),
     (S('ca')-.30,S('ca')+.12,-150,650,.205),(S('u3')-.2,S('u3')+.25,*IN),(T_IN,T_IN+.5,40,-250,.226),(T_AK-.35,T_AK+.1,-2450,3250,.34),(S('u5')-.22,S('u5')+.3,*ALL),(T_VA-.2,T_VA+.25,240,-1250,.37),(S('u6')-.05,S('u6')+.45,60,-420,.226),(S('u7')-.1,S('u7')+.3,60,-250,.215),(END-.2,TOTAL-.05,*IN)]
HITS=[(.10,24),(T_FR,16),(T_GB,12),(T_IT,12),(w_('it',2),12),(E('u2')-.55,18),(T_OUT,14),(S('u5'),12),(T_VA,5)]
def camera(t):
    c=list(IN);last=0
    for a,b,x,y,s in CAM:
        if t<a: break
        u=ease((t-a)/(b-a));ls=math.log(c[2]*(1.014 if last else 1));c=[lerp(c[0],x,u),lerp(c[1],y,u),math.exp(lerp(ls,math.log(s),u))];last=b
    if t>last and t<END-.2: c[2]*=1+.014*(1-math.exp(-(t-last)))
    dx=dy=0
    for k,A in HITS:
        u=t-k
        if 0<=u<.35: q=A*(1-u/.35)**2;dx+=q*math.sin(u*95+1);dy+=q*math.cos(u*77)
    if T_IN+.2<t<S('u4')+.4 or T_AK+.1<t<T_AKF: dx+=2.5*math.sin(t*83);dy+=2.5*math.cos(t*71)
    return c[0],c[1],c[2],dx,dy
TI=math.radians(24);FO=2900.;CYS=900
def Hmat(cam):
    cx,cy,s,dx,dy=cam;A=np.array([[s,0,-cx*s],[0,-s,cy*s],[0,0,1.]]);c,n=math.cos(TI),math.sin(TI)
    return np.array([[1,0,540+dx],[0,1,CYS+dy],[0,0,1.]])@np.array([[1,0,0],[0,c,0],[0,-n/FO,1]])@A
def pt(H,x,y): v=H@np.array([x,y,1.]);return v[0]/v[2],v[1]/v[2]
PX2KM=lambda k,x0=0,y0=0:np.array([[KM*k,0,X0+(x0+.5*k)*KM],[0,-KM*k,Y1-(y0+.5*k)*KM],[0,0,1.]])
Tr=lambda dx,dy:np.array([[1,0,dx],[0,1,dy],[0,0,1.]])
def warp(m,H,sc):
    r=1/(sc*KM);l=0 if r<1.5 else 1 if r<3 else 2
    return cv2.warpPerspective(m[l],H@PX2KM(2**l),(WD,HT),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=(22,84,140))
# ---------------------------------------------------------------- mapa con los países ya caídos
class Comp:
    def __init__(s): s.m=[a.copy() for a in ST];s.n=0
    def upto(s,t):
        while s.n<len(ORDP) and PCS[ORDP[s.n]]['t']<=t:
            d=PCS[ORDP[s.n]];s.n+=1;h,w=d['rgba'].shape[:2];x0,y0=d['x0'],d['y0'];a=d['rgba'][...,3:].astype(np.float32)/255
            r=s.m[0][y0:y0+h,x0:x0+w];r[:]=r*(1-a)+d['rgba'][...,:3]*a
            bx0,by0,bx1,by1=x0//4*4,y0//4*4,(x0+w+3)//4*4,(y0+h+3)//4*4
            for l in(1,2):
                k=2**l;q=s.m[l-1][by0*2//k:by1*2//k,bx0*2//k:bx1*2//k];s.m[l][by0//k:by1//k,bx0//k:bx1//k]=cv2.resize(q,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA)
_c=[None,-1]
def base(t):
    if t<T_IN: return ST
    if _c[0] is None or t<_c[1]: _c[0]=Comp()
    _c[0].upto(t);_c[1]=t;return _c[0].m
_L={}
def LODS(k,d):
    if k not in _L: _L[k]=lod(d['rgba'])
    return _L[k]
def sil(fr,H,sc,k,d,dx=0,dy=0,s=1.,rot=0.,lift=0.,alpha=1.,tint=None,sh=0.):
    """silueta con bandera; dx,dy en km; lift en px hacia arriba"""
    r=1/(sc*s*KM);L=LODS(k,d);l=min(len(L)-1,0 if r<1.5 else 1 if r<3 else 2);fx,fy=d['face'];a=math.radians(rot);c,n=math.cos(a),math.sin(a)
    M=Tr(fx+dx,fy+dy)@np.array([[c*s,n*s,0],[-n*s,c*s,0],[0,0,1.]])@Tr(-fx,-fy);B=H@M@PX2KM(2**l,d['x0'],d['y0'])
    if sh>0:
        q=L[min(len(L)-1,l+1)] if len(L)>l+1 else L[l];kk=min(len(L)-1,l+1) if len(L)>l+1 else l;over(fr,q,Tr(6+lift*.10,8+lift*.14)@H@M@PX2KM(2**kk,d['x0'],d['y0']),sh*alpha,((10,14,34),1.))
    over(fr,L[l],Tr(0,-lift)@B,alpha,tint)
# ---------------------------------------------------------------- bolas
VISTAS={};_s={};DRY=False
def clave(q,cara,mirar=0,boca=-1,parp=0,paso=-1,dir=1,manos='n',sudor=0):
    k=dict(q=q,cara=cara,mirar=mirar,boca=boca,parp=parp,paso=paso,dir=dir,manos=manos if paso<0 else 'n',sudor=sudor,ira=0,hd=0);i='_'.join(str(v) for v in k.values()).replace('-','m');VISTAS[i]=dict(k,id=i);return i
def bola(fr,i,cx,cy,R,rot=0,sx=1,sy=1,alpha=1):
    if DRY: return
    if i not in _s:
        if len(_s)>160: _s.clear()
        _s[i]=cv2.imread(f'{HERE}/png/{i}.png',-1)[...,[2,1,0,3]]
    s=_s[i];blit(fr,s,cx,cy,R/100*380/s.shape[0],alpha,rot,(.5,230/380),sx,sy)
def who(t): return next((l['quien'] for l in LINES if l['t0']-.03<=t<=l['t1']+.02),None)
NIV=np.load(DA+'/niv.npy')
def boca(q,t):
    if who(t)!=q: return -1
    v=NIV[min(len(NIV)-1,int(t*15))];return 0 if v<.02 else 1 if v<.07 else 2 if v<.14 else 3
gesto=lambda g,t:[x for x in g if x[0]<=t or x is g[0]][-1][1:]
OJO={'neutral','feliz','nervioso','chulo'}
def pose(fr,q,X,Y,R,t,cara,manos,mira,alt=0,sx=1,sy=1,rot=0,paso=-1,dir=1,sem=0,sombr=1):
    b=boca(q,t)
    if b>0: alt+=.05*R*b;rot+=2.5*math.sin(t*17)
    if sombr: z=cl(1-alt/900,.25,1);blit(fr,sombra(),X,Y,R/100*1.15*z,.55*z)
    par=1 if cara in OJO and b<0 and (t+sem)%2.7<.1 else 0
    bola(fr,clave(q,cara,mira,b,par,paso,dir,manos,1 if cara in('nervioso','miedo') else 0),X,Y-1.18*R-alt,R,rot,sx,sy)
def caida(u,R,H0):   # caer desde arriba, aplastarse y rebotar
    if u<0: q=1+u/.34;return H0*(1-q*q),.9,1.13
    k=math.exp(-u*9)*math.cos(u*30);return (max(0,.42*R*math.sin(math.pi*(u-.10)/.32)) if .10<u<.42 else 0),1+.3*k,1-.36*k
class Act:
    def __init__(s,q,k,x,y,t,modo,g,fuera,vuela,dx=0,r=330,rmax=116,dur=.75): s.__dict__.update(locals());s.t0=t-(.34 if modo=='cae' else dur)
ACT=[Act('fr','FRA',-300,-215,T_FR,'cae',[(0,'grito','arriba',0),(T_FR+.3,'feliz','jarra',1),(w_('fr',3),'chulo','jarra',1),(S('u1')+.1,'neutral','n',1),(w_('u1',1),'triste','cara',1),(S('ca'),'neutral','n',0),(T_OUT-.35,'miedo','arriba',0)],OUT_['FRA'],(-.3,1)),
 Act('gb','GBR',-960,330,T_GB,'cae',[(0,'grito','arriba',0),(T_GB+.35,'feliz','alto',1),(w_('gb',3),'risa','arriba',0),(S('ca'),'neutral','n',1),(T_OUT-.35,'miedo','arriba',0)],OUT_['GBR'],(-1,-.5)),
 Act('jp','JPN',2130,-150,T_JP,'anda',[(0,'feliz','n',-1),(T_JP,'risa','arriba',0),(E('jp'),'feliz','n',-1),(S('ca'),'neutral','n',-1),(T_OUT-.35,'miedo','arriba',0)],OUT_['JPN'],(1,-.5),dx=1500),
 Act('it','ITA',-10,-40,T_IT,'cae',[(0,'grito','arriba',0),(T_IT+.3,'nervioso','cara',-1),(w_('it',2),'risa','arriba',-1),(E('it'),'feliz','jarra',0),(S('ca'),'neutral','n',0),(T_OUT-.35,'miedo','arriba',0)],OUT_['ITA'],(.5,1)),
 Act('de','DEU',-110,330,T_DE,'anda',[(0,'feliz','n',1),(T_DE,'feliz','senal',1),(w_('de',3),'risa','arriba',0),(E('de'),'feliz','jarra',0),(S('ca'),'neutral','n',0),(T_OUT-.35,'miedo','arriba',0)],OUT_['DEU'],(.4,-1),dx=-1300)]
def draw_bigs(fr,H,t,sc):
    for a in ACT:
        d=BIG[a.k]
        if t<a.t0 or t>a.fuera+.8: continue
        u=t-a.t
        if t<a.fuera:
            if a.modo=='cae':
                q=cl(1+u/.34) if u<0 else 1;sil(fr,H,sc,a.k,d,s=lerp(1.5,1,q*q) if u<0 else 1+.05*math.exp(-u*9)*math.sin(u*30),lift=900*(1-q*q),sh=.5,alpha=cl((1+u/.34)*4) if u<0 else 1,tint=((255,255,255),.6*(1-u/.12)) if 0<=u<.12 else None)
            else: q=1-cl(-u/a.dur);sil(fr,H,sc,a.k,d,dx=a.dx*(1-q),lift=9*abs(math.sin(u*22)) if u<0 else 0,sh=.5)
        else:
            v=(t-a.fuera)/.8;sil(fr,H,sc,a.k,d,dx=a.vuela[0]*3300*v,dy=-a.vuela[1]*2600*v,rot=400*v*(1 if a.vuela[0]>0 else -1),s=1+.35*math.sin(math.pi*v),lift=320*math.sin(math.pi*v),alpha=1-cl((v-.6)/.4),sh=.3)
def draw_acts(fr,H,t,sc):
    for a in ACT:
        if t<a.t0 or t>a.fuera+.8: continue
        X,Y=pt(H,a.x,a.y);R=cl(a.r*sc,62,a.rmax);u=t-a.t;cara,manos,mira=gesto(a.g,t);alt=0;sx=sy=1;paso=-1
        if t>=a.fuera:
            v=(t-a.fuera)/.8;x=X+a.vuela[0]*1100*v;y=Y-1.18*R+a.vuela[1]*1000*v-380*math.sin(math.pi*v);bola(fr,clave(a.q,'grito',0,3,0,-1,1,'arriba'),x,y,R*(1+.3*math.sin(math.pi*v)),800*v*(1 if a.vuela[0]>0 else -1))
            for j in range(6):
                if v<.5: e=j*1.05+a.x;d=R*(.6+2*eout(v/.5));blit(fr,estrella(),X+d*math.cos(e),Y-R+d*.8*math.sin(e),(1-v/.5)*R/85,1,rot=v*400+j*40)
            continue
        if a.modo=='cae': alt,sx,sy=caida(u,R,950)
        elif u<0: X=pt(H,a.x+a.dx*(-u/a.dur),a.y)[0];paso=int(-u*22)%8
        pose(fr,a.q,X,Y,R,t,cara,manos,mira,alt,sx,sy,0,paso,-1 if a.dx>0 else 1,a.x)
        if a.modo=='cae': polvo(fr,X,Y,u,R)
# Estados Unidos: saltos entre sitios del mapa
GULF=(560,-1700);AKP=(-2950,2150);CEN=(40,-560)
SALTOS=[(T_FR-.28,T_FR+.14,(780,-1420)),(T_GB-.3,T_GB+.1,(-2330,-420)),(T_JP-.3,T_JP+.1,(2300,-1080)),(T_IT-.3,T_IT+.1,(1270,-1640)),(T_DE-.3,T_DE+.1,(1260,820)),(S('ca')-.25,S('ca')+.12,GULF),(T_AK-.36,T_AK+.06,AKP),(S('u5')-.2,S('u5')+.3,GULF),(END-.2,TOTAL-.06,CEN)]
GU=[(0,'grito','arriba',0),(.5,'risa','jarra',0),(1.1,'chulo','jarra',0),(T_FR-.2,'grito','arriba',-1),(T_FR+.3,'neutral','jarra',-1),(S('u1'),'risa','senali',-1),(w_('u1',1),'risa','arriba',-1),(T_GB,'feliz','n',-1),(T_JP,'neutral','n',1),(T_IT,'feliz','n',-1),(w_('it',2),'miedo','cara',-1),(T_DE,'feliz','n',1),
    (S('ca'),'neutral','n',0),(S('ca')+.75,'miedo','arriba',0),(S('u2'),'risa','arriba',0),(S('u3'),'enfado','senali',0),(w_('u3',3),'feliz','arriba',0),(T_IN+.3,'risa','arriba',0),(S('u4'),'neutral','cara',0),(w_('u4',1),'chulo','alto',0),(T_AK,'risa','arriba',0),(S('u5'),'risa','arriba',0),(T_VA,'neutral','n',-1),(S('u6'),'risa','senali',-1),(w_('u6',1),'risa','arriba',-1),(S('u7'),'feliz','alto',0),(END-.2,'grito','arriba',0)]
def draw_us(fr,H,t,sc):
    p=CEN;alt=0;fly=False;tl=.10
    for a,b,q in SALTOS:
        if t<a: break
        u=cl((t-a)/(b-a));e=ease(u);fly=u<1;tl=b if not fly else tl;P0=p;p=(lerp(P0[0],q[0],e),lerp(P0[1],q[1],e));alt=420*math.sin(math.pi*u) if fly else 0
    X,Y=pt(H,*p);R=lerp(132,cl(sc*430,92,132),ease((t-.6)/.5)*(1-ease((t-END+.2)/.2)));sx=sy=1
    if t<.45 or t>END: 
        u=(t if t<END else t-TOTAL)-.10;alt,sx,sy=caida(u,R,330)
    elif not fly: _,sx,sy=caida(t-tl,R,0)
    if t>=END-.2 and t<=END: alt=420*math.sin(math.pi*cl((t-END+.2)/.2))
    cara,manos,mira=gesto(GU,t)
    if S('u5')+.3<t<E('u5'): alt=.55*R*abs(math.sin((t-S('u5'))*7.5))
    pose(fr,'us',X,Y,R,t,cara,manos,mira,alt,sx,sy,sem=.7);polvo(fr,X,Y,t-tl if not fly else -1,R)
# Canadá baja andando, prueba a entrar y rebota
CA0=(250,2050);TB=w_('u2',1)
def draw_canada_sil(fr,H,t,sc):
    a,b=S('ca')-.1,TB+.75
    if not a<t<b: return
    d=BIG['CAN'];q=ease((t-S('ca')-.55)/.75);k=0;l=0
    if t>TB: v=(t-TB)/.75;q=1-eout(v,2);l=260*math.sin(math.pi*v)
    x=.012*math.sin(t*40) if .98<q and t<TB else 0
    sil(fr,H,sc,'CAN',d,dx=150*q,dy=-2150*q,s=1+x+.05*math.sin(math.pi*q),lift=60*q+l,sh=.5*q,alpha=(ease((t-a)/.2)*(1-ease((t-b+.2)/.2)))*lerp(1,.93,q),tint=((255,60,60),.35*abs(math.sin(t*16))) if q>.98 else None)
def draw_canada(fr,H,t,sc):
    a,b=S('ca')-.62,S('u3')+.25
    if not a<t<b: return
    q=ease((t-S('ca')-.55)/.75);x,y=CA0[0],CA0[1]-1500*q;R=112;alt=rot=0;paso=-1;cara,manos,mira='nervioso','alto',0
    if t<S('ca')-.05: u=(S('ca')-.05-t)/.57;x+=2300*u;paso=int(u*13)%8;cara='feliz'
    if q>.97: cara,manos='nervioso','cara'
    X,Y=pt(H,x,y)
    if t>TB: v=(t-TB)/.8;X+=150*v;Y-=1350*v*(1.1-.1*v)+200*math.sin(math.pi*min(1,v));rot=620*v;bola(fr,clave('ca','grito',0,3,0,-1,1,'arriba'),X,Y-1.18*R,R*(1+.2*math.sin(math.pi*min(1,v))),rot);return
    pose(fr,'ca',X,Y,R,t,cara,manos,mira,alt,paso=paso,dir=-1)
def draw_rain(fr,H,t,sc):
    if not T_IN<t<S('u5')+.3: return
    for i in ORDP:
        p=PCS[i];u=t-p['t']
        if -.30<u<0: q=1+u/.30;sil(fr,H,sc,('p',i),p,s=1+1.3*(1-q),lift=820*(1-q*q),rot=(40 if i%2 else -40)*(1-q),sh=.35*q,alpha=cl(q*5))
        elif 0<=u<.14 and p['area']>8000: sil(fr,H,sc,('p',i),p,s=1+.06*math.sin(u/.14*math.pi),tint=((255,255,255),.65*(1-u/.14)))
def draw_eyes(fr,H,t,sc):
    if not T_IN<t<RESET: return
    for i in ORDP:
        p=PCS[i]
        if t<p['t']+.05: break
        z=cl(p['fr']*sc*.95/140,0,.5)
        if z<.085: continue
        X,Y=pt(H,*p['face'])
        if not(-60<X<WD+60 and 150<Y<HT+60): continue
        fz=S('u5')<t<E('u5')+.1;b=(t+i*.37)%3.7<.13;e='feliz' if fz else 'ciego' if b else 'susto' if t<p['t']+.5 else 'normal'
        blit(fr,eyes(e,0,0),X,Y-(8*abs(math.sin(t*8+i)) if fz else 0),z,1-cl((t-RESET+.25)/.2),anchor=(.5,.42))
# Vaticano: bola diminuta con lupa de números
VAP=(-120,-1640)
def draw_va(fr,H,t,sc):
    if not T_VA-.34<t<S('u7')+.1: return
    X,Y=pt(H,*VAP);R=46;u=t-T_VA;alt,sx,sy=caida(u,R,900);cara,manos=('feliz','alto') if t<S('u6')+.3 else ('miedo','arriba')
    if t>S('u7')-.12: alt=1500*((t-S('u7')+.12)/.22)**2;cara='risa'
    pose(fr,'va',X,Y,R,t,cara,manos,1,alt,sx,sy);polvo(fr,X,Y,u,R)
# ---------------------------------------------------------------- mapa: marcas y rótulos
def tag(fr,a,b,im,x,y,rot=0):
    if a<t_<b: u=t_-a;blit(fr,im,x,y,back(u/.22) if u<.22 else 1,1-cl((t_-b+.15)/.15),rot=rot)
t_=0
@functools.lru_cache(None)
def ficha(n,v,code,hi=False):
    f1,f2=font(F_R,34),font(F_L,56);w=int(max(f1.getlength(n)+64,f2.getlength(v)))+52;im=Image.new('RGBA',(w*2+16,280));d=ImageDraw.Draw(im);d.rounded_rectangle([10,16,w*2+8,274],34,fill=DARK+(150,));d.rounded_rectangle([5,5,w*2,262],34,fill=(255,226,90) if hi else CREAM,outline=DARK,width=9);im=im.resize((w+8,140),Image.LANCZOS);d=ImageDraw.Draw(im);tw=f1.getlength(n)+58;x=(w-tw)/2
    g=Image.open(f'{AS}/flags/{code}.png').convert('RGB').resize((46,32),Image.LANCZOS);im.paste(g,(int(x),20));d.rectangle([x-1,19,x+46,52],outline=DARK,width=2);d.text((x+58,37),n,font=f1,fill=(120,76,40),anchor='lm');d.text((w/2,96),v,font=f2,fill=(222,30,44),anchor='mm');return np4(im)
def draw_marks(fr,H,t,sc):
    global t_;t_=t
    a,b=S('u1')-.05,T_GB-.25
    if a<t<b:   # contorno de Texas
        k=ease((t-a)/.15)*(1-ease((t-b+.15)/.15))
        for c in D['texas']:
            v=H@np.column_stack([c,np.ones(len(c))]).T;p=np.round((v[:2]/v[2]).T*16).astype(np.int32);ov=fr.copy();cv2.fillPoly(ov,[p],(255,214,40),cv2.LINE_AA,4);z=.28+.14*math.sin(t*16);cv2.addWeighted(ov,z*k,fr,1-z*k,0,fr);cv2.polylines(fr,[p],True,DARK,20,cv2.LINE_AA,4);cv2.polylines(fr,[p],True,(255,226,60),11,cv2.LINE_AA,4)
    tag(fr,w_('fr',3),b,ficha('FRANCE','213,000 sq mi','fr'),240,318);tag(fr,w_('u1',1),b,ficha('TEXAS','269,000 sq mi','us',True),840,318)
    def city(k,s,a,b,ox,oy,fly=None):
        if not a<t<b: return
        x,y=pt(H,*CITY[k]);R=int(13*back(cl((t-a)/.2)));cv2.circle(fr,(int(x),int(y)),R+5,DARK,-1,cv2.LINE_AA);cv2.circle(fr,(int(x),int(y)),R,(232,38,52),-1,cv2.LINE_AA)
        if fly and t>fly: v=(t-fly)/.8;blit(fr,pill(s,None,44),x+ox+260*v,y+oy+900*v*v-420*v,1+.4*v,1-cl((v-.7)/.3),rot=700*v)
        else: tag(fr,a,b,pill(s,None,44),x+ox,y+oy)
    city('sea','Seattle',T_GB+.1,T_JP-.2,-150,60);city('nola','New Orleans',T_IT+.05,T_DE-.25,-60,75,w_('it',2)+.08);city('wis','Wisconsin',T_DE+.05,S('ca')-.2,-40,-215)
    if w_('de',0)-.05<t<S('ca')-.2:
        x,y=pt(H,ACT[4].x,ACT[4].y);u=t-w_('de',0)+.05;blit(fr,emo('🍺',150),x-170,y-150-(50*abs(math.sin((t-w_('de',3))*9)) if t>w_('de',3) else 0),back(cl(u/.2)),1-cl((t-S('ca')+.35)/.15),rot=10*math.sin(t*9))
    if T_GB+.25<t<T_JP-.1:   # nube y lluvia sobre Seattle
        x,y=pt(H,-1590,520);k=ease((t-T_GB-.25)/.2)*(1-ease((t-T_JP+.35)/.2));y-=330
        for j in range(26):
            q=((t*2.1+j*.383)%1);X=x-150+(j*67%300)-30*q;Yy=y+45+330*q;cv2.line(fr,(int(X),int(Yy)),(int(X-6),int(Yy+26)),(150,215,255),5,cv2.LINE_AA)
        blit(fr,emo('☁️'[0],260),x,y,1.25*k,k,sx=1.3)
# ---------------------------------------------------------------- marcador y textos
@functools.lru_cache(None)
def hud(code,n,alert=False):
    im=Image.new('RGBA',(2040,360));d=ImageDraw.Draw(im);d.rounded_rectangle([16,22,2030,350],44,fill=DARK+(150,));d.rounded_rectangle([8,8,2022,332],44,fill=(255,196,196) if alert else CREAM,outline=DARK,width=12);im=im.resize((1020,180),Image.LANCZOS);d=ImageDraw.Draw(im)
    g=Image.open(f'{AS}/flags/{code}.png').convert('RGB').resize((150,104),Image.LANCZOS);im.paste(g,(34,34));d.rounded_rectangle([31,31,186,140],10,outline=DARK,width=5);d.text((212,60),"DOESN'T FIT!" if alert else 'COUNTRIES INSIDE',font=font(F_R,46),fill=(200,20,40) if alert else (120,76,40),anchor='lm')
    s=40
    while font(F_R,s).getlength(n)>560: s-=2
    d.text((212,116),n,font=font(F_R,s),fill=DARK,anchor='lm');return np4(im)
NB=dict(FRA=('fr','France'),GBR=('gb','United Kingdom'),JPN=('jp','Japan'),ITA=('it','Italy'),DEU=('de','Germany'))
def draw_hud(fr,t):
    T0=1.62;a=cl((t-T0)/.25)*(1-cl((t-RESET)/.2))
    if a<=0: return
    ev=[(LAND[k],*NB[k]) for k in LAND] if t<T_OUT else [(x,PCS[main[k]]['c'],PCS[main[k]]['n']) for x,k in CNT];q=[e for e in ev if e[0]<=t];n=len(q);c,nm=(q[-1][1],q[-1][2]) if q else ('us','United States');al=False
    if t<T_OUT and S('ca')+1.15<t<TB+.5: c,nm,al='ca','Canada',True
    if T_AKF+.1<t: c,nm='us','whole countries, real size'
    nm=dict([('Federated States of Micronesia','Micronesia')]).get(nm,nm);y=48-60*(1-eout((t-T0)/.25));blit(fr,hud(c,nm,al),540,y+90,1,a);u=(t-q[-1][0])/.25 if q else 1;blit(fr,num(n),908 if n>99 else 932,y+82,(.92 if n>99 else 1)+.18*math.sin(math.pi*cl(u)),a)
Y=((255,250,180),(255,205,30));G=((190,255,190),(60,214,110));B_=((255,255,255),(150,205,255));RR=((255,190,170),(255,70,70))
@functools.lru_cache(None)
def title():
    im=Image.new('RGBA',(1060,470))
    for s,z,g,y in(('HOW MANY',104,Y,0),('COUNTRIES',132,B_,98),('FIT IN THE',84,Y,232)): b=Image.fromarray(txt(s,z,stroke=11,grad=g));im.alpha_composite(b,((1060-b.width)//2,y))
    f=font(F_L,170);x=530-f.getlength('USA?')/2;d=ImageDraw.Draw(im)
    for q in(1,0):
        xx=x
        for c,k in zip('USA?',((255,80,90),(255,255,255),(90,150,255),(255,225,60))):
            if q: d.text((xx+2,466),c,font=f,fill=DARK,stroke_width=13,stroke_fill=DARK,anchor='ls')
            else: d.text((xx,456),c,font=f,fill=k,anchor='ls',stroke_width=2,stroke_fill=(255,255,255))
            xx+=f.getlength(c)
    return np4(im)
GRANDE=[(.10,.5,'BOOM!',850,1010,150,Y,9),(T_FR,.55,'PLOP!',800,520,150,Y,8),(T_GB,.5,'SPLASH!',330,470,130,B_,8),(w_('it',2),.6,'KICK!',830,600,160,Y,8),(TB,.65,'BOING!',540,560,170,Y,-7),(T_OUT,.6,'OUT!',540,420,180,RR,-6),(S('u5'),E('u5')+.05-S('u5'),'112 COUNTRIES!',540,350,128,G,-3),(w_('u6',1),S('u7')-.1-w_('u6',1),'×20,000,000',540,350,140,Y,-3)]
def draw_big(fr,t):
    for a,Du,s,x,y,z,g,r in GRANDE:
        u=t-a
        if 0<=u<Du: blit(fr,txt(s,z,stroke=11,grad=g),x,y,back(u/.22) if u<.22 else 1+.02*math.sin(u*9),1-cl((u-Du+.18)/.18),rot=r)
def draw_confetti(fr,t):
    u=t-S('u5')
    if not 0<=u<2.6: return
    g=np.random.default_rng(5);C=[(255,214,60),(255,90,90),(90,200,255),(120,230,120),(255,255,255)]
    for j in range(120):
        x,vy,vx,d0,sp=g.uniform(-40,1120),g.uniform(420,800),g.uniform(-60,60),g.uniform(0,.8),g.uniform(3,8);q=u-d0
        if q<0: continue
        k=1-cl((u-2.2)/.4);cv2.fillPoly(fr,[cv2.boxPoints(((x+vx*q+30*math.sin(q*3+j),-30+vy*q),(15*k,max(2,16*k*abs(math.cos(q*sp+j)))),math.degrees(q*sp))).astype(np.int32)],C[j%5],cv2.LINE_AA)
SEA=[('⛵',-2750,-500,.9),('🐋',-3300,700,1.2),('⛵',2650,-500,.9),('🐬',1050,-1850,.8),('⛵',2350,-1250,.9),('🐋',-2500,-1900,1.2),('⛵',-1700,-2600,1),('🐋',-3600,2100,1.1),('⛵',-2950,2050,.8),('🐬',-2600,150,.9),('🐋',2900,-2300,1.2),('⛵',-4300,1200,1)]
def draw_sea(fr,H,t,sc):
    for i,(c,x,y,z) in enumerate(SEA):
        X,Yy=pt(H,x+60*math.sin(t*.5+i),y)
        if -80<X<1160 and 200<Yy<1960: blit(fr,emo(c),X,Yy+4*math.sin(t*2.4+i),z*cl(sc*2.3,.3,.75),.95,rot=7*math.sin(t*2+i))
SUBS=[]
for l in LINES:
    cs=chunks([(w[0].replace('...','…'),*w[1:]) for w in l['words']])
    for j,c in enumerate(cs): SUBS.append((c[0][1]-.06 if j else l['t0']-.03,cs[j+1][0][1]-.06 if j+1<len(cs) else l['t1']+.08,c))
_y,_x=np.mgrid[0:HT:4,0:WD:4].astype(np.float32);VIG=(cv2.resize(np.clip(1.04-.28*(((_x-540)/760)**2+((_y-960)/1250)**2),0,1),(WD,HT))*255).astype(np.uint8)[...,None].repeat(3,2)
def frame(t):
    cam=camera(t);sc=cam[2];H=Hmat(cam);f=1-ease((t-T_FR+.32)/.3) if t<RESET else ease((t-RESET)/.4)
    fr=warp(FL,H,sc) if f>=1 else warp(base(t),H,sc)
    if 0<f<1: fr=cv2.addWeighted(warp(FL,H,sc),f,fr,1-f,0)
    draw_sea(fr,H,t,sc);draw_bigs(fr,H,t,sc);draw_rain(fr,H,t,sc);draw_canada_sil(fr,H,t,sc);draw_eyes(fr,H,t,sc);fr=cv2.multiply(fr,VIG,scale=1/255)
    draw_marks(fr,H,t,sc);draw_acts(fr,H,t,sc);draw_us(fr,H,t,sc);draw_canada(fr,H,t,sc);draw_va(fr,H,t,sc);draw_confetti(fr,t);draw_big(fr,t);draw_hud(fr,t)
    a=1-cl((t-1.45)/.18) if t<RESET else cl((t-RESET-.05)/.25);z=1-.0*t+.05*math.exp(-abs(t-.12)*9)
    if a>0: blit(fr,title(),540,285,.94*z,a)
    if S('u7')<t<RESET+.2: u=t-S('u7');a=1-cl((t-RESET)/.18);blit(fr,pill('How many fit in yours?',None,60,(255,214,40)),540,320,back(u/.25) if u<.25 else 1+.03*math.sin(u*9),a);blit(fr,emo('👇'),540,430+10*math.sin(t*9),.8*back(cl(u/.25)),a)
    draw_subs(fr,t)
    for T,k in((.10,.4),(T_FR,.2),(TB,.3),(T_OUT,.3),(S('u5'),.35)):
        if 0<=t-T<.08: fr=cv2.addWeighted(fr,1-k*(1-(t-T)/.08),np.full_like(fr,255),k*(1-(t-T)/.08),0)
    return fr
if __name__=='__main__':
    if sys.argv[1]=='still':
        q=[cv2.resize(frame(float(x)),(432,768),interpolation=cv2.INTER_AREA) for x in sys.argv[3:]];n=6;q+=[np.zeros_like(q[0])]*(-len(q)%n);cv2.imwrite(sys.argv[2],np.vstack([np.hstack(q[i:i+n]) for i in range(0,len(q),n)])[...,::-1],[1,88])
    elif sys.argv[1]=='video':
        a,b=int(float(sys.argv[3])*FPS),min(NF,int(float(sys.argv[4])*FPS));p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','60','-i','-','-c:v','libx264','-preset','veryfast','-crf','10','-threads','2','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-vf','scale=out_color_matrix=bt709:out_range=tv',sys.argv[2]],stdin=subprocess.PIPE)
        for i in range(a,b): p.stdin.write(frame(i/FPS).tobytes())
        p.stdin.close();sys.exit(p.wait())
    elif sys.argv[1]=='claves':
        DRY=True;z=np.zeros((HT,WD,3),np.uint8)
        for i in range(NF): t=i/FPS;c=camera(t);H=Hmat(c);[f(z,H,t,c[2]) for f in(draw_acts,draw_us,draw_canada,draw_va)]
        json.dump(list(VISTAS.values()),open(HERE+'/claves.json','w'));print(len(VISTAS),'posturas')
    elif sys.argv[1]=='info': print(NF,T_FR,T_GB,T_JP,T_IT,T_DE,T_OUT,T_IN,T_AK,T_AKF,TB,CNT[:2],CNT[-2:])
