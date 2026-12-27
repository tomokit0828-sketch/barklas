"""検証映像: 同じ瞬間を A/B/C/線画で並べる → 半速 → 時間を止めて周回(線画→粘土→完成)。 making.py verdir filmdir out.mp4 [sound.wav]"""
import os,sys,wave,numpy as np
from PIL import Image,ImageDraw,ImageFont
from found_tape import *
import found_tape as ft
F0,F1=630,750; FL=ImageFont.truetype(HERE+'/fonts/VT323-Regular.ttf',34)
def pick(v,f):      # 検証用に描いた分が無ければ本編のコマを使う
    f=src(f,v); return next(p for p in (f'{ver}/{v}/{f:04d}.exr',f'{film}/{f:04d}.exr') if os.path.exists(p))
def flat(a,g): a=np.clip(a*g,0,None); a=1-np.exp(-1.25*a) if g!=1 else a.clip(0,1); return np.asarray(Image.fromarray((a.clip(0,1)**(1/2.2)*255).astype('uint8')).resize((W,H),Image.BICUBIC),float)/255
def tag(im,x,y,s): d=ImageDraw.Draw(im); w=d.textlength(s,font=FL); d.rectangle((x,y,x+w+16,y+38),fill=(12,12,14)); d.text((x+8,y+1),s,font=FL,fill=(235,235,235))
def quad(a):
    f,g=a; t=tau(f); im=Image.new('RGB',(1440,1080))
    for i,(v,s) in enumerate((('A','A  HANDHELD'),('B','B  CCTV'),('C','C  TRIPOD'),('W','A  WIREFRAME'))):
        q=flat(rd(f'{ver}/W/{f:04d}.exr'),1) if v=='W' else tape(rd(pick(v,f)),g[v],tau(src(f,v)),v,osd=False); x,y=i%2*720,i//2*540; im.paste(Image.fromarray((q*255).astype('uint8')).resize((718,538),Image.BICUBIC),(x+1,y+1)); tag(im,x+14,y+14,s)
    return im.tobytes()
def orbit(a):
    f,g=a; rng=lambda x:os.path.exists(x); L=[(k,f'{ver}/{k}/{f:04d}.exr') for k in('O','OC','OF')]; L=[(k,flat(rd(p),g if k=='OF' else 1)) for k,p in L if rng(p)]; im=L[0][1]; s=L[0][0]
    if len(L)>1:
        x0=80 if L[0][0]=='O' else 160; c=int(W*ss((f-x0+.5)/9)); im=im.copy(); im[:,:c]=L[1][1][:,:c]; im[:,max(0,c-1):c+1]=1; s=L[1][0] if c>W/2 else s
    im=Image.fromarray((im*255).astype('uint8')).resize((1440,1080),Image.BICUBIC); tag(im,28,28,{'O':'FROZEN TIME / WIREFRAME','OC':'FROZEN TIME / CLAY','OF':'FROZEN TIME / FINAL'}[s]); return im.tobytes()
if __name__=='__main__':
    ver,film,out=sys.argv[1:4]
    from multiprocessing import Pool
    G={}
    for v in 'ABC':
        g=None
        for f in range(F0,F1): tg=min(MAXG[v],.23/meter(rd(pick(v,f)))); k=1-math.exp(-1/FPS/(.28 if g and tg<g else .85)); g=tg if g is None else g*(tg/g)**k; G.setdefault(f,{})[v]=g
    go=float(np.median([.23/meter(rd(f'{ver}/OF/{f:04d}.exr')) for f in range(165,240,15)])); q=[(f,G[f]) for f in range(F0,F1)]; wav=None
    if len(sys.argv)>4:
        w=wave.open(sys.argv[4]); sr=w.getframerate(); x=np.frombuffer(w.readframes(w.getnframes()),'<i2'); y=x[int(F0/FPS*sr):int(F1/FPS*sr)].astype(float); y[-2400:]*=np.linspace(1,0,2400); y=np.concatenate([y,np.zeros(int(16*sr))]).astype('<i2'); wav=out+'.wav'; w=wave.open(wav,'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(y.tobytes()); w.close()
    with Pool(4) as p:
        A=p.map(quad,q,4); O=p.map(orbit,[(f,go) for f in range(240)],4); write(out,iter(A+[a for a in A for _ in(0,1)]+O),wav)
    if wav: os.remove(wav)
