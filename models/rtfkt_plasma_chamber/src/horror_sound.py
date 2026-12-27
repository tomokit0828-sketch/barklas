"""ホラー版の音。sfx/ の実録音を、ホールの残響 → ビデオカメラのマイクと自動音量 → VHS の順に通す。
音楽・ドローン・合成の悲鳴は使わない。  python horror_sound.py out.wav"""
import os,sys,wave,numpy as np,soundfile as sf,soxr
from scipy.signal import butter,sosfilt,sosfiltfilt,fftconvolve
SR=48000; D=os.path.dirname(os.path.abspath(__file__))+'/sfx/'; FPS=30
KNOCK=(7.0,7.45,7.9,10.6,10.85); SLAMS=(12.9,13.9,14.55); DARK=15.0; LIFT=15.9; BLACK=19.3; BURST=20.9; HIT=24.65; DRAG=27.5; END=30.0
# カメラと装置の距離 [m](horror.py の K に合わせた値)
DIST=[(0,6.4),(3.6,5.0),(6.8,3.8),(8.6,3.4),(10.2,2.2),(11.8,1.5),(14.6,1.4),(15.7,3.7),(18.8,3.5),(21.1,3.7),(22,4.6),(23.4,5.7),(27.5,6.1),(28.45,4.4),(28.9,3.0),(29.3,1.6),(29.7,.7),(36,.7)]
C={}
def S(n):
    if n not in C:
        p=D+n; p+='.flac' if os.path.exists(p+'.flac') else '.ogg'; x,s=sf.read(p,always_2d=True); x=soxr.resample(x.mean(1),s,SR); C[n]=x/np.abs(x).max()
    return C[n]
def flt(x,lo=None,hi=None,o=2):
    if lo: x=sosfilt(butter(o,lo,'hp',fs=SR,output='sos'),x)
    if hi: x=sosfilt(butter(o,hi,'lp',fs=SR,output='sos'),x)
    return x
def spd(x,r): return soxr.resample(x,SR*r,SR) if abs(r-1)>1e-3 else x           # 回転数を変える(遅い=低く長い)
def nrm(x): return x/(np.abs(x).max()+1e-9)
def fade(x,a=.002,b=.03):
    x=x.copy(); a=int(a*SR); b=min(len(x)//2,int(b*SR)); x[:a]*=np.linspace(0,1,a); x[-b:]*=np.linspace(1,0,b)**2; return x
def s3(x): x=np.clip(x,0,1); return x*x*(3-2*x)
def sound(n):
    N=int(n/FPS*SR); t=np.arange(N)/SR; r=np.random.default_rng(12); room=np.zeros(N); cam=np.zeros(N); amb=np.zeros(N)
    on=lambda a,b,u=.05,v=.05:s3((t-a)/u)*(1-s3((t-b)/v)); u=r.uniform
    def put(bus,x,at,g):
        i=int(at*SR); x=x[max(0,-i):]; i=max(0,i); m=min(len(x),len(bus)-i)
        if m>0: bus[i:i+m]+=g*x[:m]
    def bed(names,rate,g=1.3):                                                    # 短い録音を継ぎ目なく並べる
        o=np.zeros(N); src=[nrm(spd(S(k),rate)) for k in names]; h=int(g*SR); w=np.sin(np.linspace(0,np.pi,h)); i=-h//2
        while i<N:
            s=src[r.integers(len(src))]; k=min(h,len(s)); a=r.integers(0,len(s)-k+1); y=s[a:a+k]*(w if k==h else np.sin(np.linspace(0,np.pi,k))); put(o,y,i/SR,1); i+=k//2
        return o/(np.sqrt((o**2).mean())+1e-9)
    slow=lambda x,f:sosfiltfilt(butter(2,f,'lp',fs=1000,output='sos'),x)
    def rnd(f):                                                                   # 0..1 のゆっくりした不規則な揺れ
        k=int(N/SR*1000)+2; y=slow(r.normal(0,1,k+4000),f)[2000:2000+k]; y=(y-y.min())/(y.max()-y.min()); return np.interp(t,np.arange(k)/1000,y)
    # 鋼の容器の鳴り: 金属を叩いた録音を遅回ししたもの
    vessel=nrm(sum(nrm(fade(spd(S(k),q),b=.2))[:int(1.1*SR)] if len(spd(S(k),q))>=1.1*SR else np.pad(nrm(fade(spd(S(k),q),b=.2)),(0,int(1.1*SR)-len(spd(S(k),q)))) for k,q in (('default_place_node_metal.1',.34),('default_dug_metal.1',.27),('default_place_node_metal.2',.45))))
    def body(x,w=.6): y=fftconvolve(x,vessel); y=nrm(y)*w; y[:len(x)]+=nrm(x)*(1-w); return nrm(y)
    # --- 地の音 ---
    amb+=.010*flt(bed(('morph_stormwind',),.62,2.5),45,900)*(.5+rnd(.25))*(1-.8*on(BLACK,BURST,.12,.01))                                             # 外の風
    hum=flt(bed(('morph_machine14','morph_machine9'),.8,1.1),50,2600)*.022+flt(bed(('ambi_haunted_hum',),.5,3),70,1500)*.007
    k=int(DARK*SR); m_=int(1.5*SR); q=np.linspace(0,1,m_); pos=k+np.cumsum((1-q)**1.6); room[:k]+=hum[:k]; room[k:k+m_]+=np.interp(pos,np.arange(N),hum)*(1-q)**1.2   # 停電で回転が落ちて止まる
    # --- 足音と、カメラを持つ手の音 ---
    T=.5
    while T<24.1:
        run=T>21 or DARK<T<15.8; mv=T<6.8 or 8.1<T<11.6 or run or 17.9<T<18.7
        if mv: x=spd(S(f'default_metal_footstep.{r.integers(1,4)}'),u(.55,.72)); put(cam,fade(flt(x,60,1500 if run else 800)),T,(.40 if run else .16)*u(.7,1.2)); put(room,fade(flt(x,150,2500)),T,(.10 if run else .03)*u(.7,1.2))
        if u()<(.8 if run else .28): x=spd(S(('doors_fencegate_close','doors_glass_door_close','doors_door_close')[r.integers(3)]),u(1.1,1.7)); a=r.integers(0,len(x)//2); put(cam,fade(flt(x[a:a+int(u(.05,.16)*SR)],180,2600),.01,.04),T+u(0,.3),(.22 if run else .05)*u(.5,1.2))
        T+=(1/2.9 if run else 1/1.75)*u(.9,1.1)
    # --- 内側から叩く音: 鈍く、毎回少し違う ---
    def knock(at,g,p):
        x=np.zeros(int(.6*SR)); put(x,flt(spd(S('drum_tom_lo_hard'),.62*p),None,500),0,.6); put(x,flt(spd(S('doors_door_close'),.55*p),60,1400),0,.8); put(x,flt(spd(S('default_dug_metal.2'),.6*p),120,3000),.003,.35); put(room,fade(body(x,.26),b=.3),at,g*1.5)
    for i,q in enumerate(KNOCK): knock(q,(.30,.24,.34,.33,.42)[i],u(.93,1.07))
    # --- 体当たり ---
    def slam(at,g,p,glass):
        x=np.zeros(int(2.2*SR)); put(x,flt(spd(S('tnt_explode'),.55*p),30,900),0,1); put(x,flt(spd(S('doors_steel_door_close'),.42*p),50,2600),0,.8); put(x,spd(S('drum_heavy_kick'),.55*p),0,.8); put(x,flt(spd(S('doors_fencegate_close'),.7),300,6000),.05,.35); put(room,body(x,.28),at,g); put(cam,fade(flt(spd(S('drum_heavy_kick'),.4),25,160)),at+.004,g*.5)
        for j in range(glass): x=spd(S(f'default_break_glass.{1+j%3}'),u(.55,.9)); put(room,fade(flt(x,700,9000)),at+.015+u(0,.12)*j,g*.42*u(.5,1))
    slam(SLAMS[0],1.05,1.05,0); slam(SLAMS[1],1.5,.92,3); slam(SLAMS[2],2.3,.8,4)
    for _ in range(16): q=SLAMS[1]+.25+u(0,1)**1.7*1.5; x=spd(S(f'default_break_glass.{r.integers(2,4)}'),u(.8,1.4)); a=r.integers(0,int(len(x)*.7)); put(room,fade(flt(x[a:a+int(u(.02,.07)*SR)],1500),.001,.02),q,.10*u(.3,1))       # ひびが伸びる
    # --- 停電: 大きな遮断器が落ちる ---
    put(room,body(spd(S('doors_steel_door_open'),.6),.35),DARK-.05,.7); put(room,flt(spd(S('morph_door'),.7),60,4000),DARK-.95,.45)
    # --- 上半分が開く: 重い鋼が擦れて軋む ---
    creak=np.zeros(N); T=LIFT-.1
    while T<18.7:
        k_=('doors_door_open','doors_fencegate_open','doors_steel_door_open','default_dig_metal')[r.choice(4,p=(.45,.25,.15,.15))]; x=nrm(spd(S(k_),u(.16,.34))); put(creak,fade(x,.05,.25),T,u(.4,1)*(.6+.6*np.sin(np.pi*(T-LIFT+.1)/3))); T+=u(.22,.6)
    room+=.24*nrm(fftconvolve(creak,vessel)[:N])+.34*nrm(flt(creak,120,3800)); x=nrm(spd(S('ambi_glass_rub'),.21)); put(room,fade(flt(x[:int(3.0*SR)],90,2400),.8,.9),LIFT+.2,.11)
    for q in (LIFT+.05,LIFT+.4,LIFT+.62,17.05,18.62): put(room,body(spd(S(f'default_place_node_metal.{r.integers(1,3)}'),u(.4,.7)),.3),q,.35*u(.6,1.2))
    call=lambda p,cut:fade(flt(spd(S('misc_crow'),p),60,cut),.06,.35)                                                   # 奥で何かが鳴く(カラスの声の遅回し)
    put(room,call(.23,900),17.5,.16)
    # --- 繊維が裂け、ぬめりながら増える ---
    def crawl(a,b,g0,g1,d0,d1,lo,bus):
        T=a
        while T<b:
            p=(T-a)/(b-a); c=u()
            if c<.6: x=spd(S(f'default_tool_breaks.{r.integers(1,4)}'),u(.45,1.1)); a_=r.integers(0,int(len(x)*.75)); x=x[a_:a_+int(u(.02,.11)*SR)]
            else: x=spd(S(f'env_sounds_lava.{r.integers(1,3)}'),u(.8,1.7)); a_=r.integers(0,max(1,len(x)-SR//3)); x=x[a_:a_+int(u(.08,.3)*SR)]
            put(bus,fade(flt(nrm(x),lo),.004,.03),T,(g0+(g1-g0)*p)*u(.25,1)); T+=1/(d0+(d1-d0)*p)*u(.3,1.8)
    crawl(LIFT+.8,BLACK,.02,.07,4,10,200,room); crawl(BURST+.1,END,.20,.24,13,20,90,room); crawl(26.0,END,.05,.5,8,34,150,cam)
    # --- 噴き出す ---
    slam(BURST,2.6,.62,4); wet=flt(bed(('env_sounds_lava.1','env_sounds_lava.2'),.55,.9),50,2600); tear=flt(bed(('fire_fire.1','fire_fire.2'),.42,.8),120,5000); e=on(BURST,END,.03,.01)*(.12+.88*np.exp(-np.maximum(0,t-BURST)*.75)+.9*s3((t-DRAG)/2))*(1-.6*on(HIT,DRAG,.2,.1)); room+=e*(.13*wet*(.4+1.2*rnd(3))+.075*tear*(.3+1.4*rnd(5)))
    put(room,call(.16,1500),BURST+.12,.75); put(room,call(.19,1200),23.1,.34)
    for q in (21.55,22.3,22.85,23.9,25.6,26.5,28.3,28.9): put(room,body(spd(S(('doors_steel_door_close','default_dug_metal.1')[r.integers(2)]),u(.28,.5)),.5),q,u(.25,.6))
    # --- カメラが床に落ちる(マイクへ直接) ---
    for q,k_,p,g in ((HIT,'doors_door_close',1.0,1.6),(HIT,'drum_heavy_kick',.8,1.2),(HIT+.004,'doors_glass_door_close',1.3,.9),(HIT+.19,'doors_glass_door_close',1.6,.55),(HIT+.31,'doors_fencegate_close',1.5,.3),(HIT+.43,'doors_door_close',1.8,.25)): put(cam,fade(spd(S(k_),p)),q,g)
    # --- 引きずられる: 樹脂のケースがコンクリートを擦る ---
    dr=flt(bed(('default_dig_metal','fire_fire.1','doors_door_open'),.75,.16),160,3800); j=(rnd(9)**2*1.6+.15); cam+=dr*j*.16*(on(DRAG,28.0,.04,.12)+on(28.12,29.2,.03,.2)); put(cam,fade(spd(S('doors_door_close'),.8)),DRAG,.8); put(cam,fade(spd(S('doors_glass_door_close'),.9)),28.12,.6)
    put(cam,call(.13,2200),28.75,.9); slam(29.45,2.2,.55,2)
    # --- 部屋: 直接音と残響の比が距離で変わる ---
    import pyroomacoustics as pra
    mat=pra.Material({'coeffs':[.16,.15,.17,.20,.24,.32,.45],'center_freqs':[125,250,500,1000,2000,4000,8000]},.25); out=np.zeros(N); ds=(.8,1.5,3.,6.); d=np.interp(t,*zip(*DIST))
    for i,dd in enumerate(ds):
        R=pra.ShoeBox([15,19,7.5],fs=SR,materials=mat,max_order=14,air_absorption=True); R.add_source([7.1,10.3,1.45]); R.add_microphone([7.1-.25*dd,10.3-.968*dd,1.5]); R.compute_rir(); h=R.rir[0][0]; i0=np.argmax(np.abs(h)); h=h[max(0,i0-40):]; L=len(h)
        tail=r.normal(0,1,int(2.6*SR)); q=np.arange(len(tail))/SR; tail=flt(tail,90,2600)*np.exp(-q*4.6); c=int(.16*SR); lv=np.sqrt((h[c-2400:c+2400]**2).mean())/(np.sqrt((tail[c-2400:c+2400]**2).mean())+1e-12); H=np.zeros(max(L,len(tail))); H[:L]+=h*(1-s3((np.arange(L)/SR-.10)/.12)); H[:len(tail)]+=tail*lv*s3((q-.08)/.12); H/=np.sqrt((h[:240]**2).sum()); H[240:]*=.72
        w=np.interp(np.log(d),np.log(ds),np.eye(4)[i]); w=np.where(d<ds[0],float(i==0),w); out+=fftconvolve(room*w,H)[:N]*(1.6/dd)**.55
    if '-v' in sys.argv:
        for n_,b_ in (('room',out),('cam',cam),('amb',amb)): print(n_,[round(20*np.log10(np.sqrt((b_[i*SR:(i+1)*SR]**2).mean())+1e-6)) for i in range(30)])
    duck=1-.96*on(BLACK,BURST,.10,.004)*(1-0); tick=np.zeros(N); crawl(BLACK+.45,BURST-.2,.02,.16,5,26,250,tick)       # 残響ごと断ち切る静けさ。這う音だけ残す
    x=(out+cam)*duck+amb+tick*on(BLACK,BURST-.12,.01,.03); x[t>=END]=0
    # --- ビデオカメラ: 小さなマイク、割れる前段、遅れて効く自動音量 ---
    x=flt(flt(x,95),None,9500); x+=.35*flt(x,2200,5200); x+=.0011*bed(('vinyl_hiss',),1,2)+.0016*flt(bed(('morph_machine9',),2.2,.6),700,4000)*(t<END); x=np.tanh(x*1.15)/1.15
    b=48; e=np.abs(x[:N//b*b]).reshape(-1,b).max(1); g=np.empty(len(e)); v=2.6; tgt=np.minimum(2.6,(.34/np.maximum(e,1e-4))**.72); hold=0
    for i,z in enumerate(tgt):
        if z<v: v+=(z-v)*.008; hold=160
        elif hold: hold-=1
        else: v+=(z-v)*.0026
        g[i]=v
    x*=np.interp(np.arange(N),np.arange(len(g))*b,g); x=np.where(np.abs(x)>.6,np.sign(x)*(.6+.36*np.tanh((np.abs(x)-.6)/.36)),x)
    # --- テープ: 音が抜ける・揺れる ---
    from horror_tape import glitch
    gl=np.interp(t,np.arange(n)/FPS,[glitch(q) for q in np.arange(n)/FPS]); drop=np.clip((gl*rnd(14)-.42)*2.2,0,.8)*(t<END); x=flt(x,None,8200,1)*(1-drop); x=np.interp(t+.0006*(rnd(.8)-.5)+.00012*(rnd(7)-.5)+.004*np.clip(gl-.7,0,.5)*rnd(6)*(t<END-.1),t,x)
    # --- 砂嵐 → 青い画面 ---
    x[t>=END]=0; h=nrm(bed(('morph_rain',),1.6,.5)); x+=.30*flt(h,500)*on(END,END+.55,.004,.006); put(x,fade(spd(S('doors_glass_door_close'),1.7)),END+.55,.22); x+=.0035*flt(bed(('vinyl_hiss',),1,2),200)*(t>END+.55)*.5
    y=np.zeros(N); z=np.zeros(N)
    for q,g in ((2.1,.55),(2.55,.62),(3.0,.95)): k=np.zeros(int(.9*SR)); put(k,flt(spd(S('doors_door_close'),.5),45,900),0,1); put(k,spd(S('drum_heavy_kick'),.6),0,.8); put(y,fade(nrm(k),b=.2),END+q,g)   # 叩く音はこちら側から: 残響なし
    crawl(END+2.0,END+4.5,.03,.55,5,48,200,z); x+=y+z*.8; x[t>END+4.55]=0
    x=flt(x,40); x=np.tanh(x*1.05); return (np.clip(x/np.abs(x).max()*.93,-1,1)*32767).astype('<i2'),SR
if __name__=='__main__':
    x,s=sound(1062); w=wave.open(sys.argv[1],'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(s); w.writeframes(x.tobytes()); w.close(); y=x/32767; print([round(20*np.log10(np.sqrt((y[i*s//2:(i+1)*s//2]**2).mean())+1e-6)) for i in range(70)])
