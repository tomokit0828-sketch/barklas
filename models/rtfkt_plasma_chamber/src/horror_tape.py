"""horror.py の連番 → VHSテープ+音。 horror_tape.py indir out.mp4 stills_dir | --test indir out.png f1,f2.. | --sound out.wav"""
import sys,math
import numpy as np
from PIL import Image,ImageDraw
import vhs; from vhs import bump,gf,g2,W,H,FPS
KNOCK=(7.0,7.45,7.9,10.6,10.85); EYE=12.9; SNAP=13.9; DARK=15.0; LIFT=15.9; BLACK=19.3; BURST=20.9; FALL=24.65; DRAG=27.5; JUMP=29.45
vhs.END=30.0; vhs.TAIL=5.2
def glitch(t):
    if t>31: return .10
    g=.8*bump(t,.1,.3)+.3*bump(t,3.3,.1)+sum(.35*bump(t,k+.03,.07) for k in KNOCK)+.45*bump(t,EYE+.03,.08)+1.1*bump(t,SNAP+.07,.13)+.9*bump(t,DARK+.05,.25)+.4*bump(t,LIFT+.2,.3)+.8*bump(t,BLACK+.03,.10)+1.2*bump(t,BURST+.03,.16)+.9*bump(t,FALL,.16)
    if LIFT<t<BLACK: g+=.12+.2*max(0,math.sin(t*7.7)*math.sin(t*3.1))
    if BURST<t<FALL: g+=.20+.35*max(0,math.sin(t*8.3)*math.sin(t*3.7))
    if t>DRAG: g+=.25+.45*max(0,math.sin(t*12.1)*math.sin(t*5.3))*(t<JUMP)
    return g+.5*bump(t,JUMP+.02,.05)+max(0,(t-29.88)*12)
vhs.glitch=glitch
vhs.focus=lambda t:.5+2.2*bump(t,9.1,.3)+1.5*bump(t,11.9,.25)*(1+math.sin(t*20))*.6+1.6*bump(t,16.9,.25)+2.4*bump(t,FALL+.2,.35)+.8*bump(t,28.2,.4)
vhs.rf=lambda t:LIFT<t<30
def stamp(t):
    """眼と目が合った後、日付が壊れていく"""
    if t<SNAP: return vhs.STAMP
    r=np.random.default_rng(int(t*7)); a=list('AM  3:12'); b=list('JAN. 17 1998'); p=min(.75,.10+(t-SNAP)*.05)
    for s in (a,b):
        for i,c in enumerate(s):
            if c not in' .:' and r.random()<p: s[i]=str(r.integers(0,10)) if r.random()<.6 else '-'
    return ''.join(a),''.join(b)
vhs.stamp=stamp
_tail=vhs.tailframe
def tail(k,rng):
    """砂嵐→青画面→テープが勝手に再生を始める: 同じ時刻の、点いている眼"""
    t=k/FPS
    if t<2.5: return _tail(k,rng)
    a=np.zeros((H,W,3))+.012
    if 3.3<t<4.45:                                    # 暗闇に細く開く眼
        y,x=np.mgrid[0:H,0:W]; u=(x-W/2)/150; v=(y-H/2)/150; o=.62*min(1,(t-3.3)/.12)*(1-.0*t); lid=np.clip((o*(1-.6*u*u)-np.abs(v+.1*u))*14,0,1)*(np.abs(u)<1.25); d=np.hypot(u,v); th=np.arctan2(v,u); fib=.55+.45*np.sin(th*37+3*np.sin(th*5))*np.sin(th*23+1)
        ir=np.clip((.56-d)*12,0,1)*fib; pu=np.clip((1-(np.abs(u)/.075)**1.5-(np.abs(v)/.47)**1.5)*5,0,1); e=(ir*(1-pu)+.05*(d<1.1))*lid; a+=g2(e,1.2)[...,None]*np.array([.52,.33,1.0])*.9+g2(e,22)[...,None]*np.array([.2,.1,.5])
    if t>=4.5: a*=0; return a
    return vhs.tape(a,a,60.0+t if t<4.42 else 60.0,rng)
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
    wet=lambda a,b,g_:hp(lp(no(),2600),350)*np.clip(lp(no(),9)*90,0,1)*on(a,b,.05)*g_; X+=wet(EYE-.05,EYE+.5,.35)+wet(LIFT+.6,BLACK,.16)+wet(BLACK+.3,BURST,.28)+wet(BURST,30,.22)
    def shriek(a,b,g_,f0,bend=1): 
        e=on(a,b,.012)*np.exp(-np.maximum(0,t-a)*bend); mod=lp(no(),38)*22; return np.tanh(sum(P(f0*m*(1+.05*np.sin(6.283*7.3*t)+.04*mod)) for m in (1,1.059,1.414,1.498,2.12,2.83))*.7+hp(no(),2500)*.5)*e*g_
    X+=shriek(SNAP,SNAP+.95,1.15,740,1.6); hit(SNAP,1.5,38,3.5,1.2); hit(DARK,1.0,55,7); 
    # 上半球: ボルトが飛び、金属が軋む
    for i in range(9): hit(DARK+.18+.09*i+r.uniform(0,.04),.35,r.uniform(700,1500),16,.8)
    cr=np.sign(P(62+30*lp(no(),2)*14+26*ss((t-LIFT)/3)))*.5; sq=P(410+140*ss((t-LIFT)/2.2)+60*lp(no(),5)*10); X+=lp(hp(cr*(.4+np.abs(lp(no(),14))*16),70),2400)*on(LIFT-.1,18.6,.2)*.38+sq*np.abs(lp(no(),11))*7*on(LIFT+.1,18.4,.2)*.24; X+=hp(no(),1500)*on(LIFT,BLACK,.3)*.10*np.exp(-np.maximum(0,t-LIFT)*.7)
    ris=ss((t-17.2)/2.1)*(t<BLACK); X+=sum(P(f*(1+.35*ss((t-17.2)/2.1))) for f in (220,233,311,330,466))*.085*ris
    sil=1-.93*on(BLACK,BURST,.02)                                                            # 完全な静寂に近い間
    for i in range(11): hit(BLACK+.45+(0,.75,.55,.95,.7,1.1,1.0,1.2,1.15,1.28,1.3)[i],.10,r.uniform(300,520),30,1.4)
    # 触手
    X+=shriek(BURST,BURST+1.5,1.25,587,.9); hit(BURST,1.7,34,3,1.4); gr=lp(np.sign(P(47+9*lp(no(),3)*14))*.6+lp(no(),500)*1.5,620)*(.55+np.abs(lp(no(),7))*12); X+=gr*(on(BURST,30,.1)*(.22+.25*ss((t-DRAG)/1.8))+.10*on(LIFT+1,BLACK,.5))
    T0=.4                                                                                   # 足音
    while T0<24.2:
        rn=T0>21; mv=T0<6.9 or 8<T0<11.9 or DARK<T0<15.9 or 18<T0<18.9 or rn
        if mv: q=t-T0; m=(q>0)&(q<.25); X[m]+=(r.normal(0,1,m.sum())*np.exp(-q[m]*55)*.10+np.sin(6.283*90*q[m])*np.exp(-q[m]*36)*.17)*(1.9 if rn or DARK<T0<16 else 1)
        T0+=(1/2.9 if rn or DARK<T0<16 else 1/1.75)*r.uniform(.92,1.08)
    hit(FALL,1.4,120,11,2.2); hit(FALL+.17,.6,260,18,1.6); hit(FALL+.33,.4,340,22,1.2)          # 落下
    X+=lp(hp(no(),250),3000)*on(DRAG,29.6,.05)*(.10+.32*np.abs(lp(no(),16))*9)*ss((t-DRAG+.1)/.5); hit(DRAG,1.0,70,8,1.2); hit(27.95,.5,95,10,1.5)
    X+=shriek(JUMP,30,1.6,880,0); hit(JUMP,2.0,31,2.5,2)
    dry=(drone+air+hum+hb)*sil*(t<30)+X; L=int(sr*2.4); ir=r.normal(0,1,L)*np.exp(-np.arange(L)/sr*2.6); ir=np.fft.irfft(np.fft.rfft(ir)/(1+(np.fft.rfftfreq(L,1/sr)/2300)**2),L); ir/=np.sqrt((ir**2).sum()); M=1<<int(np.ceil(np.log2(N+L))); x=dry*.8+np.fft.irfft(np.fft.rfft(dry,M)*np.fft.rfft(ir,M),M)[:N]*.34
    gl=np.interp(t,np.arange(n)/FPS,[min(1.3,glitch(q)) for q in np.arange(n)/FPS]); x+=hp(no(),1800)*(.007+.05*gl)*(t<30)
    env=np.maximum(lp(np.abs(x),1.6),0); x=x/(.16+env)**.35*.52; x=np.tanh(x*1.25); x=lp(hp(x,34),6800); x=np.interp(t+.0011*np.sin(6.283*.7*t)+.0002*np.sin(6.283*7*t),t,x)
    e=30.0; x[t>=e]=0; m=(t>=e)&(t<e+.55); x[m]=lp(no(),7000)[m]*.16; tl=t-e; h2=lp(no(),5000)*.003; x+=h2*(tl>.55); q=tl-.55; m=(q>0)&(q<.4); x[m]+=.3*np.sin(6.283*110*q[m])*np.exp(-q[m]*45)
    for at,a,f in ((2.5,.25,150),(3.3,.55,50),(3.52,.4,45),(4.1,.55,50),(4.32,.4,45)): q=tl-at; m=(q>0)&(q<.5); x[m]+=a*np.sin(6.283*f*q[m])*np.exp(-q[m]*14)
    x[tl>4.5]=0; return (np.clip(x/np.abs(x).max()*.92,-1,1)*32767).astype('<i2'),sr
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
    else: vhs.run(a[1],a[2],a[3],{120,255,400,425,545,618,642,700,800,890},sound)
