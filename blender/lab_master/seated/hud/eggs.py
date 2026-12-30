import os,numpy as np,cv2; from PIL import Image
U=os.environ['REFS']+'/'          # folder with the pictures that are hidden in the screens
def wire(name,w,c1,c0=(0,0,46)):          # white line drawing on black, cut out of its white ground, drawn again in dots
    a=np.array(Image.open(U+name).convert('L')); h0,w0=a.shape; b=(a>150).astype('uint8'); m=np.zeros((h0+2,w0+2),'uint8'); g=cv2.morphologyEx((a>225).astype('uint8'),cv2.MORPH_OPEN,np.ones((9,9),'uint8')).copy(); q=g.copy()
    for p in((0,0),(w0-1,0),(0,h0-1),(w0-1,h0-1)):
        if q[p[1],p[0]]==1: cv2.floodFill(q,m,p,2)
    out=cv2.dilate((q==2).astype('uint8'),np.ones((9,9),'uint8')); ins=1-out; ys,xs=np.where(ins); y0,y1,x0,x1=ys.min(),ys.max(),xs.min(),xs.max(); ln=(a/255.*ins)[y0:y1,x0:x1]; ins=ins[y0:y1,x0:x1].astype('f'); h=int(w*ln.shape[0]/ln.shape[1]); s=cv2.resize(ln.astype('f'),(w,h),interpolation=cv2.INTER_AREA); k=cv2.resize(ins,(w,h),interpolation=cv2.INTER_AREA)>.5
    loc=cv2.GaussianBlur(s,(0,0),5); v=np.clip((s-loc)*4+.35,0,1); v=np.round(v*4)/4; im=(np.array(c0)*(1-v[...,None])+np.array(c1)*v[...,None]); e=k&~cv2.erode(k.astype('uint8'),np.ones((3,3),'uint8')).astype(bool); im[e]=np.array(c1)*.6+100; return np.clip(im,0,255).astype('uint8'),k
def logo(w,part):
    a=np.array(Image.open(U+'2798a0f4-image.jpg').convert('RGB')).astype(int); m=(a.min(2)>170).astype('f'); H=m.shape[0]; m=m[:int(H*.65)] if part=='bolt' else m[int(H*.66):]; ys,xs=np.where(m>.5); m=m[ys.min():ys.max()+1,xs.min():xs.max()+1]; return cv2.resize(m,(w,max(1,round(w*m.shape[0]/m.shape[1]))),interpolation=cv2.INTER_AREA)>.45
def face(w,h):
    im=Image.open(U+'cd0d4e7c-image.png').convert('RGB'); bw=500; bh=bw*h/w; im=im.crop([int(v) for v in(238,175,238+bw,175+bh)]).resize((w,h),Image.LANCZOS); a=np.array(im).astype('f'); a=np.clip((a-128)*1.15+136,0,255); m=a.mean(2,keepdims=True); a=np.clip(m+(a-m)*1.35,0,255); return (np.round(a/17)*17).astype('uint8')
def put(im,a,k,x,y): A=np.array(im); h,w=k.shape; A[y:y+h,x:x+w][k]=a[k] if a.ndim==3 else a; return A
SH=[wire('c374e246-image.webp',150,(70,170,255)),wire('c374e246-image.webp',66,(70,170,255))]; VO=[wire('71296db7-image.png',58,(90,190,255)),wire('71296db7-image.png',21,(90,190,255))]
B1,B2,B3=logo(24,'bolt'),logo(16,'bolt'),logo(92,'bolt'); T1=logo(40,'text'); FA=face(38,50); FB=face(74,92)
def hide(im,k,scr):
    from PIL import ImageDraw; R=236; full=lambda s:np.ones(s,bool); W_=np.array([255,255,255])
    d=ImageDraw.Draw(im); d.rectangle((159,19,236,43),fill=(0,0,60)); im=Image.fromarray(put(im,W_,B1,163,24)); im=Image.fromarray(put(im,np.array([0,170,255]),T1,193,28))          # name plate, top
    im=Image.fromarray(put(im,FA,full(FA.shape[:2]),88,292)); d=ImageDraw.Draw(im); y=292+(k*3)%50; d.line((88,y,125,y),fill=(0,255,255)); d.rectangle((87,291,126,342),outline=(0,170,255))          # who is in the seat
    if k%8<6: im=Image.fromarray(put(im,W_,B2,450+R,392))
    if scr==1:
        a,m=SH[0]; im=Image.fromarray(put(im,a,m,500,286)); a,m=VO[1]; im=Image.fromarray(put(im,a,m,560,116))
    elif scr==3:
        a,m=VO[0]; im=Image.fromarray(put(im,a,m,560,122)); a,m=SH[1]; im=Image.fromarray(put(im,a,m,470,306))
    else:
        a,m=SH[1]; im=Image.fromarray(put(im,a,m,560,300)); a,m=VO[1]; im=Image.fromarray(put(im,a,m,604,128)); 
        if k in(12,13,18): im=Image.fromarray(put(im,np.array([0,60,190]),B3,520,190))          # the bolt flashes up in the grid
    return im
