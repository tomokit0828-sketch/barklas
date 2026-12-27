"""found.py の音。sfx/ の実録音だけを使い、写しているカメラのマイク位置で聞こえ方を変える。監視カメラには音声がない。
PHYS=phys.npz python found_sound.py out.wav"""
import os,sys,wave,numpy as np
from scipy.signal import butter,sosfiltfilt,fftconvolve
from horror_sound import S,flt,spd,nrm,fade,s3,SR
from story import *; import story
def sound():
    L=int((END+PRE)*SR); t=np.arange(L)/SR-PRE; r=np.random.default_rng(31); u=r.uniform; room=np.zeros(L); near=np.zeros(L); cam=np.zeros(L); hum=np.zeros(L)
    on=lambda a,b,x=.02,y=.02:s3((t-a)/x)*(1-s3((t-b)/y))
    def put(bus,x,at,g):
        i=int((at+PRE)*SR); x=x[max(0,-i):]; i=max(0,i); m=min(len(x),len(bus)-i)
        if m>0: bus[i:i+m]+=g*x[:m]
    def bed(names,rate,g=1.3):
        o=np.zeros(L); q=[nrm(spd(S(k),rate)) for k in names]; h=int(g*SR); w=np.sin(np.linspace(0,np.pi,h)); i=-h//2
        while i<L:
            s=q[r.integers(len(q))]; k=min(h,len(s)); a=r.integers(0,len(s)-k+1); y=s[a:a+k]*(w if k==h else np.sin(np.linspace(0,np.pi,k))); put(o,y,i/SR-PRE,1); i+=k//2
        return o/(np.sqrt((o**2).mean())+1e-9)
    def rnd(f): k=int(L/SR*1000)+2; y=sosfiltfilt(butter(2,f,'lp',fs=1000,output='sos'),r.normal(0,1,k+4000))[2000:2000+k]; y=(y-y.min())/(y.max()-y.min()); return np.interp(t+PRE,np.arange(k)/1000,y)
    def vv(k,q): x=nrm(fade(spd(S(k),q),b=.2)); m=int(1.1*SR); return np.pad(x[:m],(0,max(0,m-len(x))))
    vessel=nrm(vv('default_place_node_metal.1',.34)+vv('default_dug_metal.1',.27)+vv('default_place_node_metal.2',.45))
    def body(x,w=.6): y=nrm(fftconvolve(x,vessel))*w; y[:len(x)]+=nrm(x)*(1-w); return nrm(y)
    # 動いている工場: 冷却機・巻取機のモーター・古い蛍光灯。停電で順に消える
    m=flt(bed(('morph_machine14','morph_machine9'),.8,1.1),50,2600)*.030; w=flt(bed(('morph_machine9',),1.7,.45),160,4200)*.013*(.7+.3*np.sin(6.283*.58*t)); k=int((PLOFF+PRE)*SR); d=int(1.7*SR); q=np.linspace(0,1,d); pos=k+np.cumsum((1-q)**1.6)
    for b in (m,w): room[:k]+=b[:k]; room[k:k+d]+=np.interp(pos,np.arange(L),b)*(1-q)**1.1
    lamp=flt(bed(('ambi_haunted_hum',),1.0,2),95,900)*.006; left=1-sum(.2*s3((t-x)/.02) for x in ROWS); near+=lamp*left
    amb=.008*flt(bed(('morph_stormwind',),.62,2.5),45,800)*(.5+rnd(.25))
    # 足音: 手持ちカメラの歩行の位相そのもの
    tt,P,Y_,I_,R_,Z_,st,foot=story.sim()
    for i in np.where((np.diff(foot)<-.5)&(st[1:]>.22)&(tt[1:]<DROP-.05))[0]:
        x=spd(S(f'default_metal_footstep.{r.integers(1,4)}'),u(.55,.72)); put(cam,fade(flt(x,60,900)),tt[i],.20*st[i]*u(.7,1.2)); put(near,fade(flt(x,150,2500)),tt[i],.05*st[i]*u(.7,1.2))
    sp=np.abs(np.gradient(Y_,1/HZ)); T=-4.8        # 持ち手のきしみ: 速く振ったときほど出る
    while T<DROP:
        a=min(1,sp[int((T+PRE)*HZ)]/1.6)
        if u()<.12+.8*a: x=spd(S(('doors_fencegate_close','doors_glass_door_close','doors_door_close')[r.integers(3)]),u(1.1,1.7)); i=r.integers(0,len(x)//2); put(cam,fade(flt(x[i:i+int(u(.04,.14)*SR)],180,2600),.01,.04),T,(.03+.17*a)*u(.5,1.2))
        T+=u(.12,.45)
    def thud(at,g,p): x=np.zeros(int(.6*SR)); put(x,flt(spd(S('drum_tom_lo_hard'),.62*p),None,500),-PRE,.6); put(x,flt(spd(S('doors_door_close'),.55*p),60,1400),-PRE,.8); put(x,flt(spd(S('default_dug_metal.2'),.6*p),120,3000),-PRE+.003,.35); put(room,fade(body(x,.26),b=.3),at,g)
    thud(THUD[0],.55,1.); thud(THUD[1],.75,.93)
    def slam(at,g,p): x=np.zeros(int(2.2*SR)); put(x,flt(spd(S('tnt_explode'),.55*p),30,900),-PRE,1); put(x,flt(spd(S('doors_steel_door_close'),.42*p),50,2600),-PRE,.8); put(x,spd(S('drum_heavy_kick'),.55*p),-PRE,.8); put(x,flt(spd(S('doors_fencegate_close'),.7),300,6000),-PRE+.05,.35); put(room,body(x,.28),at,g)
    slam(SLAM[0],2.1,.95); slam(SLAM[1],2.9,.8)
    for j,g in ((0,1),(1,.7),(2,.45),(3,.25)): put(room,fade(flt(spd(S('doors_fencegate_close'),.8+.1*j),250,5000)),SLAM[1]+.24*(j+1),.22*g)        # 除振ばねの揺り返し(2.1Hz ≒ 0.48s、往復で2回鳴る)
    x=spd(S('default_break_glass.2'),.8); put(room,fade(flt(x,900,9000)),SLAM[1]+.03,.35)
    for i,q in enumerate(ROWS): put(room,body(spd(S('doors_steel_door_open'),.75-.03*i),.3),q-.03,.42+.05*i)                              # 灯りの列ごとの開閉器
    put(room,body(spd(S('doors_steel_door_open'),.5),.4),PLOFF-.04,.8)
    call=lambda p,c:fade(flt(spd(S('misc_crow'),p),60,c),.06,.35)
    def crawl(a,b,g0,g1,d0,d1,lo,bus):
        T=a
        while T<b:
            p=(T-a)/(b-a); c=u()
            if c<.6: x=spd(S(f'default_tool_breaks.{r.integers(1,4)}'),u(.45,1.1)); i=r.integers(0,int(len(x)*.75)); x=x[i:i+int(u(.02,.11)*SR)]
            else: x=spd(S(f'env_sounds_lava.{r.integers(1,3)}'),u(.8,1.7)); i=r.integers(0,max(1,len(x)-SR//3)); x=x[i:i+int(u(.08,.3)*SR)]
            put(bus,fade(flt(nrm(x),lo),.004,.03),T,(g0+(g1-g0)*p)*u(.25,1)); T+=1/(d0+(d1-d0)*p)*u(.3,1.8)
    drag=flt(bed(('default_dig_metal','fire_fire.1'),.55,.3),110,2600)*(rnd(2.2)**2)
    near+=drag*.09*on(26.5,29.6,.3,1.6); crawl(27.0,30.2,.22,.05,14,4,150,near); crawl(30.2,35.6,.02,.09,2,5,150,near)       # 遠ざかって、こちらの後ろへ回る
    put(cam,fade(spd(S('doors_glass_door_close'),1.9)),LAMP-.03,.20); put(near,call(.17,600),33.35,.17); put(near,body(spd(S('default_dug_metal.1'),.6),.3),34.9,.14)
    near+=drag*.05*on(34.4,36.3,.8,.2); put(near,call(.145,1700),SEEN+.10,1.5); crawl(SEEN-.2,DROP+1.0,.3,.35,18,22,90,near)
    # カメラの落下: 剛体計算の速度変化が大きい瞬間に鳴らす
    q=np.load(os.environ['PHYS'])['rb_cam'][:,:3]; a=np.linalg.norm(np.diff(q,2,axis=0),axis=1)*FPS; f0=int((DROP+PRE)*FPS)+3; hits=[]
    for f in range(f0,min(len(a)-1,f0+75)):
        if a[f]>.35 and a[f]>=a[f-1] and a[f]>a[f+1]: hits.append((tau(f+1),float(a[f])))
    print('camera impacts',[(round(x,2),round(y,2)) for x,y in hits])
    for x,g in hits[:6]:
        g=min(1.5,g*.45)
        for k_,p,c in (('doors_door_close',1.,1.),('drum_heavy_kick',.8,.8),('doors_glass_door_close',1.35,.7)): put(cam,fade(spd(S(k_),p*u(.95,1.15))),x,g*c)
    crawl(CREEP-.4,END,.10,.75,9,38,120,cam); near+=drag*.10*on(CREEP-.3,END,.5,.01); put(cam,call(.12,2400),YANK-1.05,.55)
    dr=flt(bed(('default_dig_metal','fire_fire.1','doors_door_open'),.75,.16),160,3800); cam+=dr*(rnd(9)**2*1.6+.15)*.30*on(YANK,END,.03,.01); put(cam,fade(spd(S('doors_door_close'),.8)),YANK,1.1); put(cam,fade(spd(S('doors_glass_door_close'),.9)),YANK+.21,.7)
    # 部屋: 直接音と残響の比を距離で
    import pyroomacoustics as pra
    mt=pra.Material({'coeffs':[.16,.15,.17,.20,.24,.32,.45],'center_freqs':[125,250,500,1000,2000,4000,8000]},.25); ds=(.8,1.5,3.,6.); H_=[]
    for dd in ds:
        R=pra.ShoeBox([12.4,14,4.7],fs=SR,materials=mt,max_order=14,air_absorption=True); R.add_source([4.2,9,1.4]); R.add_microphone([4.2-.25*dd,9-.968*dd,1.5]); R.compute_rir(); h=R.rir[0][0]; h=h[max(0,np.argmax(np.abs(h))-40):]; l=len(h); tl=r.normal(0,1,int(2.2*SR)); q=np.arange(len(tl))/SR; tl=flt(tl,90,2600)*np.exp(-q*5); c=int(.16*SR); lv=np.sqrt((h[c-2400:c+2400]**2).mean())/(np.sqrt((tl[c-2400:c+2400]**2).mean())+1e-12); h_=np.zeros(max(l,len(tl))); h_[:l]+=h*(1-s3((np.arange(l)/SR-.10)/.12)); h_[:len(tl)]+=tl*lv*s3((q-.08)/.12); h_/=np.sqrt((h_[:240]**2).sum()); h_[240:]*=.72; H_.append(h_)
    pa=np.linalg.norm(P-np.array([0,0,1.35]),axis=1); da=np.interp(t,tt,pa); C_=np.array([shot(x) for x in np.arange(-PRE,END,.01)]); sh=C_[np.minimum(((t+PRE)*100).astype(int),len(C_)-1)]; dm=np.where(sh=='C',3.2,da); dn=np.interp(t,(-9,34,36.5,38.6,40.9,50),(3,3.2,3.2,2,.8,.8))
    out=np.zeros(L)
    for bus,d in ((room,dm),(near,dn)):
        for i,dd in enumerate(ds): w=np.interp(np.log(d),np.log(ds),np.eye(4)[i]); out+=fftconvolve(bus*w,H_[i])[:L]*(1.6/dd)**.55
    x=out+cam*(sh!='C')+amb
    # カメラのマイクと自動音量
    x=flt(flt(x,95),None,9000); x+=.35*flt(x,2200,5200)+.0010*bed(('vinyl_hiss',),1,2)+.0014*flt(bed(('morph_machine9',),2.2,.6),700,4000); x=np.tanh(x*1.15)/1.15
    b=48; e=np.abs(x[:L//b*b]).reshape(-1,b).max(1); g=np.empty(len(e)); v=2.6; hold=0
    for i,z in enumerate(np.minimum(2.6,(.34/np.maximum(e,1e-4))**.72)):
        if z<v: v+=(z-v)*.008; hold=160
        elif hold: hold-=1
        else: v+=(z-v)*.0026
        g[i]=v
    x*=np.interp(np.arange(L),np.arange(len(g))*b,g); x=np.where(np.abs(x)>.6,np.sign(x)*(.6+.36*np.tanh((np.abs(x)-.6)/.36)),x); x=flt(x,None,8200,1); x=np.interp(t+.0005*(rnd(.8)-.5)+.0001*(rnd(7)-.5),t,x)
    # 監視カメラ: 音声なし。再生機のうなりだけ
    cc=.010*flt(bed(('ambi_haunted_hum',),1.0,2),48,420)+.004*bed(('vinyl_hiss',),.8,2); x=np.where(sh=='B',cc,x); x=x/np.abs(x).max()*.93; return (np.clip(x,-1,1)*32767).astype('<i2')
if __name__=='__main__':
    x=sound(); w=wave.open(sys.argv[1],'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(x.tobytes()); w.close(); y=x/32767; print('s:dB',[(round(i/2-PRE,1),int(20*np.log10(np.sqrt((y[i*SR//2:(i+1)*SR//2]**2).mean())+1e-6))) for i in range(int(2*(END+PRE)))])
