"""horror.py の連番 → VHSテープ+音。 horror_tape.py indir out.mp4 stills_dir | --test indir out.png f1,f2.. | --sound out.wav"""
import sys,math
import numpy as np
from PIL import Image,ImageDraw
import vhs; from vhs import bump,gf,g2,W,H,FPS
KNOCK=(7.0,7.45,7.9,10.6,10.85); SLAMS=(12.9,13.9,14.55); SNAP=13.9; DARK=15.0; LIFT=15.9; BLACK=19.3; BURST=20.9; FALL=24.65; DRAG=27.5; JUMP=29.45
vhs.END=30.0; vhs.TAIL=5.4
ss_=lambda x:max(0,min(1,x))**2*(3-2*max(0,min(1,x)))
def glitch(t):
    if t>31: return .10
    g=.8*bump(t,.1,.3)+.3*bump(t,3.3,.1)+sum(.35*bump(t,k+.03,.07) for k in KNOCK)+.55*bump(t,SLAMS[0]+.03,.09)+1.0*bump(t,SNAP+.05,.13)+.8*bump(t,SLAMS[2]+.03,.09)+.9*bump(t,DARK+.05,.25)+.4*bump(t,LIFT+.2,.3)+.8*bump(t,BLACK+.03,.10)+1.2*bump(t,BURST+.03,.16)+.9*bump(t,FALL,.16)
    if LIFT<t<BLACK: g+=.12+.2*max(0,math.sin(t*7.7)*math.sin(t*3.1))
    if BURST<t<FALL: g+=.20+.35*max(0,math.sin(t*8.3)*math.sin(t*3.7))
    if t>DRAG: g+=.25+.45*max(0,math.sin(t*12.1)*math.sin(t*5.3))*(t<JUMP)
    return g+.4*ss_((t-29.3)/.6)+max(0,(t-29.88)*12)
vhs.glitch=glitch
vhs.focus=lambda t:.5+2.2*bump(t,9.1,.3)+1.5*bump(t,11.9,.25)*(1+math.sin(t*20))*.6+1.6*bump(t,16.9,.25)+2.4*bump(t,FALL+.2,.35)+.8*bump(t,28.2,.4)
vhs.rf=lambda t:LIFT<t<30
def stamp(t):
    """窓が割れた後、日付が壊れていく"""
    if t<SNAP: return vhs.STAMP
    r=np.random.default_rng(int(t*7)); a=list('AM  3:12'); b=list('JAN. 17 1998'); p=min(.75,.10+(t-SNAP)*.05)
    for s in (a,b):
        for i,c in enumerate(s):
            if c not in' .:' and r.random()<p: s[i]=str(r.integers(0,10)) if r.random()<.6 else '-'
    return ''.join(a),''.join(b)
vhs.stamp=stamp
_tail=vhs.tailframe; _fld=None
def field():
    """青画面を侵食する菌糸の網目(歪めたボロノイ境界)と画面端からの距離"""
    global _fld
    if _fld is None:
        from scipy.spatial import cKDTree
        r=np.random.default_rng(4); y,x=np.mgrid[0:H,0:W].astype(float); wx,wy=((g2(r.normal(0,1,(H,W)),s)*s*k) for s,k in ((14,34),(14,34))); wx+=g2(r.normal(0,1,(H,W)),4)*22; P=np.stack([y+wy,x+wx],-1).reshape(-1,2); o=[]
        for n in (70,420): d,_=cKDTree(r.uniform((-40,-40),(H+40,W+40),(n,2))).query(P,k=2); o.append((d[:,1]-d[:,0]).reshape(H,W))
        e=np.minimum(np.minimum(x,W-x)/W*1.33,np.minimum(y,H-y)/H)+g2(r.normal(0,1,(H,W)),26)*26*.30; _fld=(o[0],o[1],e)
    return _fld
def tail(k,rng):
    """砂嵐→青画面→テープの外側まで侵食が広がる"""
    t=k/FPS; a=_tail(k,rng)
    if t<1.7: return a
    if t>4.55: return a*0
    A,B,e=field(); room=(t-1.7)*.30+.14*ss_((t-3.6)/.8)-e-.04; big=np.clip((np.clip(room,0,.4)*42-A)*.7,0,1); sm=np.clip((np.clip(room-.05,0,.4)*26-B)*.7,0,1); full=np.clip((room-.30)*14,0,1); m=np.maximum(np.maximum(big,sm),full); m=g2(m,.7); sh=np.clip(np.roll(m,-2,0)-m,0,1); a=a*(1-m[...,None])+.012*m[...,None]+sh[...,None]*np.array([.18,.12,.34])
    hit=sum(bump(t,q+.02,.05) for q in (2.1,2.55,3.0)); a=np.roll(a,int(hit*7),0); return np.clip(a*(1+.25*hit),0,1)
vhs.tailframe=tail
def sound(n):
    import horror_sound; return horror_sound.sound(n)                                        # 音は horror_sound.py(実録音の加工)
if __name__=='__main__':
    a=sys.argv
    if a[1]=='--test':
        fs=list(map(int,a[4].split(','))); s=Image.new('RGB',(W*3,H*-(-len(fs)//3)))
        for i,f in enumerate(fs):
            if f>=900: im=tail(f-900,np.random.default_rng(f))
            else: q=vhs.load(f'{a[2]}/{f:04d}.png'); im=vhs.tape(q,q,f/FPS,np.random.default_rng(f))
            s.paste(Image.fromarray((np.clip(im,0,1)*255).astype('uint8')),(i%3*W,i//3*H))
        s.save(a[3])
    elif a[1]=='--sound':
        import wave; x,sr=sound(int(vhs.END*FPS)+int(vhs.TAIL*FPS)); w=wave.open(a[2],'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(x.tobytes()); y=x/32767; print([round(float(np.sqrt((y[i*sr//2:(i+1)*sr//2]**2).mean())),2) for i in range(int(len(y)/sr*2))])
    else: vhs.run(a[1],a[2],a[3],{140,255,390,420,440,560,614,636,790,882},sound)
