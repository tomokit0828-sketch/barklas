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
    sr=48000; N=int(n/FPS*sr); t=np.arange(N)/sr; r=np.random.default_rng(8); no=lambda:r.normal(0,1,N); ss=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1)); fr=np.fft.rfftfreq(N,1/sr)
    lp=lambda x,f:np.fft.irfft(np.fft.rfft(x)/(1+(fr/f)**4),N); hp=lambda x,f:x-lp(x,f); on=lambda a,b,e=.03:ss((t-a)/e)*(1-ss((t-b)/e)); S=lambda f:np.sin(6.283*f*t); P=lambda f:np.sin(6.283*np.cumsum(f)/sr)
    X=np.zeros(N)
    def hit(at,a,f,k,br=.6,ins=(1,2.76,5.4,8.9)):
        q=t-at; m=(q>0)&(q<3); q=q[m]; X[m]+=a*(sum(np.sin(6.283*f*h*q)*np.exp(-q*k*(1+.5*i))/(1+i) for i,h in enumerate(ins))+br*r.normal(0,1,len(q))*np.exp(-q*60))
    # 低い持続音: だんだん不協和に
    drone=(S(41)+.8*S(43.3)+.4*S(61.7)*ss((t-8)/8)+.35*S(65.1)*ss((t-14)/6))*(.05+.05*ss((t-5)/9)); air=lp(no(),260)*.10*(1+.5*S(.21)); hum=.018*S(120)+.010*S(180)
    # 心拍(画面の放電の脈と同じ式)
    bpm=50+18*ss((t-7)/6)+60*ss((t-15)/8); ph=np.cumsum(bpm/60)/sr%1; T_=60/bpm; q1=ph*T_; q2=(ph-.28)*T_; hb=np.sin(6.283*52*q1)*np.exp(-q1*16)+np.where(q2>0,.75*np.sin(6.283*46*q2)*np.exp(-np.maximum(q2,0)*18),0); hb*=.16+.42*ss((t-6)/8)
    for i,k in enumerate(KNOCK): hit(k,.75 if i<3 else .95,88,9)                            # 内側から叩く音
    # 眼
    wet=lambda a,b,g_:hp(lp(no(),2600),350)*np.clip(lp(no(),9)*90,0,1)*on(a,b,.05)*g_; X+=sum(wet(q,q+.45,.45) for q in SLAMS)+wet(LIFT+.6,BLACK,.16)+wet(BLACK+.3,BURST,.28)+wet(BURST,30,.22)
    def shriek(a,b,g_,f0,bend=1): 
        e=on(a,b,.012)*np.exp(-np.maximum(0,t-a)*bend); mod=lp(no(),38)*22; return np.tanh(sum(P(f0*m*(1+.05*np.sin(6.283*7.3*t)+.04*mod)) for m in (1,1.059,1.414,1.498,2.12,2.83))*.7+hp(no(),2500)*.5)*e*g_
    X+=shriek(SNAP,SNAP+.95,1.15,740,1.6); 
    for q_,a_ in zip(SLAMS,(1.25,1.5,1.7)): hit(q_,a_,44,5,1.3); hit(q_+.01,.45*a_,410,14,1.0)
    for i in range(16): hit(SNAP+.02+.045*i*r.uniform(.6,1.4),.22,r.uniform(1900,4200),26,.7)       # ガラスのひび
    hit(DARK,1.0,55,7); 
    # 上半球: ボルトが飛び、金属が軋む
    for i in range(9): hit(DARK+.18+.09*i+r.uniform(0,.04),.35,r.uniform(700,1500),16,.8)
    cr=np.sign(P(62+30*lp(no(),2)*14+26*ss((t-LIFT)/3)))*.5; sq=P(410+140*ss((t-LIFT)/2.2)+60*lp(no(),5)*10); X+=lp(hp(cr*(.4+np.abs(lp(no(),14))*16),70),2400)*on(LIFT-.1,18.6,.2)*.38+sq*np.abs(lp(no(),11))*7*on(LIFT+.1,18.4,.2)*.24; X+=hp(no(),1500)*on(LIFT,BLACK,.3)*.10*np.exp(-np.maximum(0,t-LIFT)*.7)
    ris=ss((t-17.2)/2.1)*(t<BLACK); X+=sum(P(f*(1+.35*ss((t-17.2)/2.1))) for f in (220,233,311,330,466))*.085*ris
    sil=1-.93*on(BLACK,BURST,.02)                                                            # 完全な静寂に近い間
    q_=BLACK+.35
    while q_<BURST-.12: p_=(q_-BLACK)/(BURST-BLACK); hit(q_,.05+.20*p_,r.uniform(240,620),34,1.8); q_+=(.16-.115*p_)*r.uniform(.5,1.4)      # 近づいてくる爪音のような音
    for q_ in (19.93,20.43): hit(q_,.35,60,10,.5)
    # 触手
    X+=shriek(BURST,BURST+1.5,1.25,587,.9); hit(BURST,1.7,34,3,1.4); gr=lp(np.sign(P(47+9*lp(no(),3)*14))*.6+lp(no(),500)*1.5,620)*(.55+np.abs(lp(no(),7))*12); X+=gr*(on(BURST,30,.1)*(.22+.25*ss((t-DRAG)/1.8))+.10*on(LIFT+1,BLACK,.5))
    T0=.4                                                                                   # 足音
    while T0<24.2:
        rn=T0>21; mv=T0<6.9 or 8<T0<11.9 or DARK<T0<15.9 or 18<T0<18.9 or rn
        if mv: q=t-T0; m=(q>0)&(q<.25); X[m]+=(r.normal(0,1,m.sum())*np.exp(-q[m]*55)*.10+np.sin(6.283*90*q[m])*np.exp(-q[m]*36)*.17)*(1.9 if rn or DARK<T0<16 else 1)
        T0+=(1/2.9 if rn or DARK<T0<16 else 1/1.75)*r.uniform(.92,1.08)
    hit(FALL,1.4,120,11,2.2); hit(FALL+.17,.6,260,18,1.6); hit(FALL+.33,.4,340,22,1.2)          # 落下
    X+=lp(hp(no(),250),3000)*on(DRAG,29.6,.05)*(.10+.32*np.abs(lp(no(),16))*9)*ss((t-DRAG+.1)/.5); hit(DRAG,1.0,70,8,1.2); hit(27.95,.5,95,10,1.5)
    X+=shriek(28.9,30,1.0,392,0)*ss((t-28.9)/.9); hit(JUMP,1.4,31,2.5,1.2)
    dry=(drone+air+hum+hb)*sil*(t<30)+X; L=int(sr*2.4); ir=r.normal(0,1,L)*np.exp(-np.arange(L)/sr*2.6); ir=np.fft.irfft(np.fft.rfft(ir)/(1+(np.fft.rfftfreq(L,1/sr)/2300)**2),L); ir/=np.sqrt((ir**2).sum()); M=1<<int(np.ceil(np.log2(N+L))); x=dry*.8+np.fft.irfft(np.fft.rfft(dry,M)*np.fft.rfft(ir,M),M)[:N]*.34
    gl=np.interp(t,np.arange(n)/FPS,[min(1.3,glitch(q)) for q in np.arange(n)/FPS]); x+=hp(no(),1800)*(.007+.05*gl)*(t<30)
    env=np.maximum(lp(np.abs(x),1.6),0); x=x/(.16+env)**.35*.52; x=np.tanh(x*1.25); x=lp(hp(x,34),6800); x=np.interp(t+.0011*np.sin(6.283*.7*t)+.0002*np.sin(6.283*7*t),t,x)
    e=30.0; x[t>=e]=0; m=(t>=e)&(t<e+.55); x[m]=lp(no(),7000)[m]*.16; tl=t-e; h2=lp(no(),5000)*.003; x+=h2*(tl>.55); q=tl-.55; m=(q>0)&(q<.4); x[m]+=.3*np.sin(6.283*110*q[m])*np.exp(-q[m]*45)
    for at,a,f in ((2.1,.8,88),(2.55,.8,88),(3.0,.95,82)): q=tl-at; m=(q>0)&(q<.5); x[m]+=a*(np.sin(6.283*f*q[m])+.4*np.sin(6.283*f*2.76*q[m])*np.exp(-q[m]*8))*np.exp(-q[m]*11)
    cr2=hp(lp(no(),3200),500)*np.clip(lp(no(),13)*90,0,1)*ss((tl-1.8)/2.4)*(tl>1.7)*.30; x+=cr2; x[tl>4.55]=0; return (np.clip(x/np.abs(x).max()*.92,-1,1)*32767).astype('<i2'),sr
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
