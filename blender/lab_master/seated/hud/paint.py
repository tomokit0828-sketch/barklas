# the analysis screen, dot by dot, after the reference: same panels, own mask
import numpy as np,random,math,OpenImageIO as oi,sys; from PIL import Image,ImageDraw
W,H=720,430; BL=(0,0,168); BR=(0,85,255); CY=(0,170,255); RD=(150,0,0); RR=(255,0,0); LR=(255,90,90); WH=(255,255,255); YE=(255,176,0); GR=(0,72,0)
FONT={'0':'757','1':'262','2':'','3':''}
SEG={'0':('111','101','101','101','111'),'1':('010','110','010','010','111'),'2':('111','001','111','100','111'),'3':('111','001','011','001','111'),'4':('101','101','111','001','001'),'5':('111','100','111','001','111'),'6':('111','100','111','101','111'),'7':('111','001','001','010','010'),'8':('111','101','111','101','111'),'9':('111','101','111','001','111')}
def num(d,x,y,s,c=WH,k=2):
    for ch in s:
        for j,row in enumerate(SEG[ch]):
            for i,b in enumerate(row):
                if b=='1': d.rectangle((x+i*k,y+j*k,x+i*k+k-1,y+j*k+k-1),fill=c)
        x+=4*k
def txt(d,x,y,w,n,c,seed,gap=5):          # rows of tiny unreadable type
    r=random.Random(seed)
    for j in range(n):
        q=x; e=x+w*(r.uniform(.55,1) if j==n-1 else r.uniform(.85,1))
        while q<e: m=r.choice((2,2,3,4,5)); d.rectangle((q,y+j*gap,min(q+m-1,e),y+j*gap+1),fill=c); q+=m+2
def box(d,x,y,w,h,f,o): d.rectangle((x,y,x+w,y+h),fill=f,outline=o); d.rectangle((x+1,y+1,x+w-1,y+h-1),outline=o)
def rnd(a,b,s): return random.Random(a*977+b*31+s).random()
def gauge(d,cx,cy,k,s):
    d.ellipse((cx-24,cy-24,cx+24,cy+24),fill=(0,0,0),outline=CY,width=3); d.ellipse((cx-19,cy-19,cx+19,cy+19),outline=BR,width=1); a=(k*15*(1 if s else -1)+s*80)%360; n=80+140*rnd(k//3,s,1)
    d.arc((cx-16,cy-16,cx+16,cy+16),a,a+n,fill=YE,width=4); d.arc((cx-16,cy-16,cx+16,cy+16),a+n,a+n+30,fill=(255,255,120),width=4)
    if (k//6+s)%2: d.ellipse((cx-9,cy-9,cx+9,cy+9),fill=YE); d.ellipse((cx-4,cy-4,cx+4,cy+4),fill=BR,outline=RR)
    else: d.pieslice((cx-9,cy-9,cx+9,cy+9),-a,-a+120,fill=RR); d.ellipse((cx-9,cy-9,cx+9,cy+9),outline=CY)
PAL=np.array([(0,0,0),(8,34,38),(20,66,66),(36,104,100),(84,140,136),(136,168,164),(180,188,180),(222,222,214),(255,255,255)],'f')
def head(k):
    b=[oi.ImageBuf(f'hud/h{k:02d}.exr',s,0) for s in range(4)]; P={c.split('.')[1]:q.get_pixels(oi.FLOAT) for q in b for c in q.spec().channelnames[:1]}; rgb=P['Combined']; a=rgb[...,3]>.5; pos=next(v for n,v in P.items() if 'osition' in n)[...,:3]; idx=next(v for n,v in P.items() if 'ndex' in n)[...,0]
    L=(rgb[...,:3]@np.array([.3,.6,.1]))**(1/2.2); lo,hi=np.percentile(L[a],[3,98]); v=np.clip((L-lo)/(hi-lo),0,1)*8
    by=np.array([[0,2],[3,1]])/4.-.375; v=np.clip(np.round(v+np.tile(by,(150,150))*.55),0,8).astype(int); im=PAL[v]
    im[(idx==1)&a]=(30,220,60); im[(idx==2)&a]=(235,60,60)
    # dark contour wherever the depth jumps
    dep=pos@np.array([-.6,.75,0.]); g=np.zeros_like(a); g[:-1]|=np.abs(np.diff(dep,axis=0))>.009; g[:,:-1]|=np.abs(np.diff(dep,axis=1))>.009; im[g&a]=(0,12,14)
    q=pos-np.array([0,.0,1.5]); az=np.floor((np.arctan2(q[...,0],-q[...,1])/math.radians(7.5))); el=np.floor(np.arctan2(q[...,2],np.hypot(q[...,0],q[...,1]))/math.radians(7.5)); w=np.zeros_like(a)
    for m in(az,el): w[:-1]|=np.diff(m,axis=0)!=0; w[:,:-1]|=np.diff(m,axis=1)!=0
    left=pos[...,0]<-.012; wi=np.zeros_like(im); wi[...]=(0,0,40); wi[w]=(0,96,255); wi[g]=(90,190,255); wi[(idx==1)]=(0,190,40); im=np.where(left[...,None],wi,im); return im.astype('uint8'),a
def frame(k):
    im=Image.new('RGB',(W,H),(0,0,0)); d=ImageDraw.Draw(im)
    for x in range(8,W,20): d.line((x,0,x,H),fill=(0,0,140))
    for y in range(12,H,20): d.line((0,y,W,y),fill=(0,0,140))
    # green plane behind the head
    x0,x1=214,404; yt=lambda x:92-(x-x0)*.22; yb=lambda x:326-(x-x0)*.22
    d.polygon([(x0,yt(x0)),(x1,yt(x1)),(x1,yb(x1)),(x0,yb(x0))],fill=(0,8,0))
    for i in range(0,20): x=x0+i*10; d.line((x,yt(x),x,yb(x)),fill=GR)
    for j in range(0,25): y=j*9.75; d.line((x0,yt(x0)+y,x1,yt(x1)+y),fill=GR)
    h,a=head(k); ox,oy=214,36; A=np.array(im); A[oy:oy+300,ox:ox+300][a]=h[a]; im=Image.fromarray(A); d=ImageDraw.Draw(im)
    # left column
    d.rectangle((10,12,77,36),fill=RD,outline=RR); [d.line((36+i*7,12,36+i*7,36),fill=RR) for i in range(6)]; [d.line((36,12+i*6,77,12+i*6),fill=RR) for i in range(4)]; txt(d,14,16,18,4,LR,1)
    d.rectangle((10,40,24,56),fill=BL,outline=CY); [d.rectangle((13+i*5,43+j*5,15+i*5,45+j*5),fill=CY) for i in range(2) for j in range(2)]; d.rectangle((26,41,66,55),fill=BL,outline=BR); txt(d,30,45,30,2,CY,2)
    d.rectangle((83,14,152,68),fill=(0,0,30),outline=BR); [d.line((83,14+i*11,152,14+i*11),fill=(90,0,0)) for i in range(1,5)]; [d.line((83+i*14,14,83+i*14,68),fill=(90,0,0)) for i in range(1,5)]
    c=lambda f,p,A_: [(85+i*3,41+A_*math.sin(i*f+p+k*math.pi/12)) for i in range(22)]; d.line(c(.35,0,13),fill=BR); d.line(c(.22,2,17),fill=CY)
    d.rectangle((12,59,130,218),fill=BL,outline=BR); txt(d,16,64,40,2,CY,3); gauge(d,48,96,k,0); gauge(d,48,150,k,1)
    for y,s,col in((75,4,RD),(130,5,YE)): d.rectangle((79,y,124,y+13),fill=BL,outline=CY); txt(d,83,y+4,36,2,CY,s); txt(d,79,y+17,44,3,WH,s+9,4); d.rectangle((75,y+31,124,y+42),fill=col)
    d.rectangle((66,177,126,213),fill=RD,outline=RR); d.rectangle((70,181,108,195),fill=RR if k%8<5 else RD); txt(d,88,204,34,1,LR,7); d.rectangle((18,192,59,212),fill=BR,outline=CY); txt(d,22,196,32,3,CY,8)
    for j in range(6):
        y=224+j*16; d.rectangle((14,y+4,16,y+6),fill=WH); n=int(rnd(k//4,j%3,5)*8999+1000); num(d,20,y,'%d%d'%(6-j//2,(j*3+1)%10)); num(d,37,y,str(n))
    d.rectangle((84,288,130,346),fill=(0,0,60),outline=CY); txt(d,90,293,34,3,BR,11); d.rectangle((90,312,124,322),outline=BR); txt(d,90,327,34,3,BR,12)
    d.rectangle((16,334,75,346),fill=RD,outline=RR); txt(d,20,338,50,1,LR,13)
    # spectrum
    d.rectangle((16,349,132,417),fill=(0,0,0),outline=WH); X=np.arange(18,131)
    for x in X:
        t=356+9*math.sin(x*.09+k*math.pi/12)+5*math.sin(x*.23-k*math.pi/6)
        for y in range(max(351,int(t)),416): u=(y-t)/(416-t); cl=((255,0,0),(255,96,0),(255,200,0),(255,255,0),(120,255,0),(0,230,60),(0,200,220),(0,80,255))[min(7,int(u*8))]; im.putpixel((int(x),y),cl)
    # top and right
    d.rectangle((158,18,237,44),fill=(0,0,60),outline=BR); d.rectangle((163,23,190,34),fill=(0,0,255)); txt(d,196,25,38,2,BR,14); txt(d,163,38,68,1,BR,15)
    R=236; d.rectangle((354+R,17,402+R,45),fill=RD,outline=LR); d.rectangle((358+R,21,366+R,28),fill=RR); txt(d,370+R,22,26,2,LR,16); txt(d,358+R,34,40,2,LR,17)
    box(d,404+R,17,66,90,BL,CY); txt(d,412+R,22,50,2,WH,18,4); d.rectangle((413+R,30,441+R,98),fill=(0,0,0),outline=WH)
    for y in range(32,97): u=(y-32)/65; d.line((421+R,y,433+R,y),fill=(int(200*(1-u)**2),int(255-40*u),int(255*(1-u))))
    n1,n2=(rnd(k//4,q,9) for q in(1,2)); [d.polygon([(441+R,34+60*q),(436+R,31+60*q),(436+R,37+60*q)],fill=WH) for q in(n1,n2)]; num(d,444+R,36,str(int(n1*899+100))); num(d,444+R,74,str(int(n2*899+100))); txt(d,446+R,54,18,2,CY,19); txt(d,446+R,92,18,2,CY,20)
    d.rectangle((430+R,110,467+R,204),fill=BL,outline=CY); d.rectangle((434+R,115,443+R,118),fill=RR); txt(d,434+R,123,28,5,CY,21,7); d.rectangle((434+R,155,462+R,161),fill=BR); d.rectangle((435+R,165,453+R,200),fill=RD,outline=LR); txt(d,438+R,170,12,6,LR,22)
    d.rectangle((418+R,296,465+R,378),fill=BL,outline=CY); cx,cy=442+R,319; d.ellipse((cx-17,cy-17,cx+17,cy+17),fill=(0,0,0),outline=CY,width=2); d.arc((cx-12,cy-12,cx+12,cy+12),k*15,k*15+190,fill=YE,width=5); txt(d,424+R,343,36,3,CY,23); d.rectangle((424+R,361,459+R,373),fill=(0,0,120))
    d.rectangle((338+R,340,414+R,362),fill=(0,0,60),outline=BR); txt(d,343+R,346,46,3,BR,24); d.rectangle((395+R,344,411+R,358),outline=BR)
    # bottom bar
    d.rectangle((135,367,441+R,416),fill=BL,outline=BR)
    for y,s in((375,1),(387,2)):
        d.rectangle((140,y,330,y+8),fill=(0,0,0),outline=WH); e=60+int(110*rnd(k//2,s,3))
        for x in range(e): u=x/170; d.line((144+x,y+2,144+x,y+6),fill=(255,int(255*min(1,u*2)),0) if u<.5 else (int(255*(2-2*u)),255,0) if u<.8 else (0,200,255))
        txt(d,338,y,34,2,WH,30+s,4)
    txt(d,392,371,34,2,WH,33); d.rectangle((392,383,423,392),fill=RD,outline=LR); d.line((407,383,407,392),fill=LR); d.rectangle((432,373,668,392),fill=(0,0,50)); d.line((432,378,668,378),fill=(200,0,0)); d.line([(432+i*3,382+7*math.sin(i*1.9+k)*math.sin(i*.37+k*math.pi/12)) for i in range(79)],fill=CY)
    d.rectangle((140,401,628,412),fill=(0,0,0),outline=WH); [d.line((144+i*8,407 if i%5 else 404,144+i*8,411),fill=WH) for i in range(60)]; x=160+k*17%440; d.polygon([(x-4,402),(x+4,402),(x,408)],fill=YE); x=560-k*13%380; d.polygon([(x-4,411),(x+4,411),(x,405)],fill=RR); d.rectangle((446+R,381,470+R,416),fill=RR,outline=LR); txt(d,450+R,386,16,5,LR,35)
    # call-outs to the parts, taking turns
    C=[((296,196),(226,254),0),((300,262),(222,282),1),((322,300),(228,330),0),((418,190),(486,236),1),((452,150),(500,176),0),((380,274),(494,268),1),((376,92),(478,84),2),((330,108),(228,84),2)]; 
    for i,((px,py),(qx,qy),kind) in enumerate(C):
        if not ((k+i*5)%24<15 if kind<2 else 7<=k<21): continue
        s=1 if qx>px else -1; ex=qx if s>0 else qx+36; d.rectangle((px-5,py-5,px+5,py+5),outline=WH,width=2) if i%2 else d.ellipse((px-7,py-7,px+7,py+7),outline=WH,width=2); d.line((px+s*6,py,(px+ex)//2,qy,ex,qy),fill=WH,width=2); d.rectangle((qx,qy-2,qx+36,qy+2),fill=(200,0,0) if i%2 else (0,0,0),outline=WH); txt(d,qx,qy+6,40,3,WH,40+i,4)
    for i,c_ in enumerate(((60,60,60),(190,190,190),(255,255,255),(150,150,150),(90,90,90),(40,40,40))): d.rectangle((i,i,W-1-i,H-1-i),outline=c_)
    return im
def border(im):
    d=ImageDraw.Draw(im)
    for i,c_ in enumerate(((60,60,60),(190,190,190),(255,255,255),(150,150,150),(90,90,90),(40,40,40))): d.rectangle((i,i,W-1-i,H-1-i),outline=c_)
    return im
if __name__=='__main__':
    sys.path.insert(0,'hud'); import eggs; S=[]
    for k in range(24):
        f=frame(k); v={q:border(eggs.hide(f.copy(),k,q)) for q in(1,2,3)}; t=[np.array(v[q].resize((W*2,H*2),0)) for q in(3,2,1)]; Image.fromarray(np.concatenate(t,1)).save(f'hud/screen_{k:02d}.png'); S+=[v[2]] if k in(2,12) else [v[1]] if k==9 else [v[3]] if k==20 else []
    o=Image.new('RGB',(W*2,H*2)); [o.paste(q,(i%2*W,i//2*H)) for i,q in enumerate(S)]; o.save('hud/sheet.png')
