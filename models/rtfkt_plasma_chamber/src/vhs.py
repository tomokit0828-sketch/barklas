"""素材連番 → VHSテープ風の映像+音。 vhs.py indir out.mp4 [stills_dir] / vhs.py --test indir out.png f1,f2,..."""
import sys,os,glob,math,subprocess
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import gaussian_filter1d as gf, gaussian_filter as g2, map_coordinates
HERE=os.path.dirname(os.path.abspath(__file__)); W,H=640,480; FPS=30; IGN=9.2; OFF=20.3; END=21.7; TAIL=2.2
F=ImageFont.truetype(HERE+'/fonts/VT323-Regular.ttf',34)
STAMP=('AM  3:12','JAN. 17 1998')       # 画面の日付(演出)。変えるときはここ
def bump(t,c,w): return math.exp(-((t-c)/w)**2)
def glitch(t):
    """トラッキング乱れ・電磁ノイズの強さ"""
    g=.9*bump(t,.15,.35)+.35*bump(t,5.1,.12)+1.0*bump(t,IGN+.05,.22)+.45*bump(t,11.7,.1)+.3*bump(t,14.0,.15)+.5*bump(t,16.3,.12)
    if t>17.6: g+=.25+.5*max(0,math.sin(t*9.7)*math.sin(t*4.1))
    return g+1.3*bump(t,OFF+.05,.25)+max(0,(t-21.2)*3)
def focus(t): return .5+2.6*bump(t,9.5,.35)+1.8*bump(t,14.6,.28)*(1+math.sin(t*20))+2.0*bump(t,18.3,.25)
def rf(t): return IGN-.1<t<OFF+.3
def stamp(t): return STAMP
def rgb2yiq(a): return a@np.array([[.299,.596,.211],[.587,-.274,-.523],[.114,-.322,.312]])
def yiq2rgb(a): return a@np.array([[1,1,1],[.956,-.272,-1.106],[.621,-.647,1.703]])
def osd(t):
    im=Image.new('L',(W,H)); d=ImageDraw.Draw(im)
    A,B=stamp(t); d.text((44,H-104),A,255,F); d.text((44,H-76),B,255,F)
    if t<3.4: d.text((44,34),'PLAY',255,F); d.polygon([(112,43),(112,61),(126,52)],255); d.text((W-88,34),'SP',255,F)
    return np.asarray(im,float)/255
def load(p): return np.asarray(Image.open(p).convert('RGB').resize((W,H),Image.BICUBIC),float)/255
def tape(a,b,t,rng,play=True):
    """a=現フィールド, b=次フィールド"""
    x=a.copy(); x[1::2]=.45*a[1::2]+.55*b[1::2]                                     # インターレース
    foc=focus(t); x=g2(x,(foc*.7,foc*.7,0))        # AFの迷い
    lum=x.max(2); hot=np.clip((lum-.86)/.14,0,1); x+=(hot.mean(0)**.8)[None,:,None]*np.array([.20,.17,.24])*min(1,1.2); bl=g2(hot,13)+.6*g2(hot,38); x+=bl[...,None]*np.array([.24,.18,.32])   # CCDスミアとハレーション
    dark=1-min(1,x.mean()*3.2); n=rng.normal(0,1,(H,W)); x+=(gf(n,.8,axis=1)*(.022+.045*dark))[...,None]+g2(rng.normal(0,1,(H,W,3)),(1,2.5,0))*(.05+.12*dark)   # 高感度ノイズ
    x=np.clip(x,0,1.15); q=rgb2yiq(x); Y,I,Q=q[...,0],q[...,1],q[...,2]
    o=osd(t); o=np.maximum(o,0); sh=np.roll(np.roll(o,2,0),2,1); Y=np.where(sh>.4,Y*.25,Y); Y=Y*(1-o)+.93*o; I=I*(1-o); Q=Q*(1-o)
    g=glitch(t); y=np.arange(H)
    Y=gf(Y,1.05,axis=1); Y=Y+.75*(Y-gf(Y,2.2,axis=1))                              # 帯域制限と輪郭強調
    Y+=.10*np.roll(Y-gf(Y,3,axis=1),7,1)                                          # ゴースト
    cn=lambda s:gf(gf(rng.normal(0,1,(H,W)),26,axis=1),.7,axis=0)*s
    I=np.roll(np.roll(g2(I,(1.3,6)),5,1),2,0)*1.12+cn(.075+.35*g); Q=np.roll(np.roll(g2(Q,(1.3,7)),5,1),2,0)*1.12+cn(.075+.35*g)
    Y=Y+gf(rng.normal(0,1,(H,W)),1.1,axis=1)*.030+rng.normal(0,.010,(H,1))
    # 時間軸のゆらぎ・トラッキング・ヘッド切替
    dx=gf(rng.normal(0,1,H),1.2)*.35+1.1*np.sin(y/61+t*5.2)*.5+gf(rng.normal(0,1,H),14)*2.2; dx+=np.exp(-y/9)*(3+16*g)*math.sin(t*13)
    band=np.zeros(H)
    if g>.08:
        for i in range(2):
            c=((t*(.55+.3*i)+.37*i)%1.15)*H; w=16+46*min(1,g); band+=np.exp(-((y-c)/w)**2)*min(1.4,g)
        dx+=band*(34*np.sin(y/7+t*31)+rng.normal(0,9,H))+g*5*np.sin(y/23+t*17)
    hs=np.clip((y-(H-11))/11,0,1); dx+=hs**1.3*(46+14*math.sin(t*3))+(hs>0)*rng.normal(0,3,H)
    X=np.arange(W)[None]+dx[:,None]; yy=np.repeat(y[:,None],W,1); vs=(g>1.05)*int(rng.integers(0,60))
    Y,I,Q=(map_coordinates(c,[(yy+vs)%H,X],order=1,mode='nearest') for c in (Y,I,Q))
    nb=np.clip(band*1.0+hs*.55-.25,0,1)[:,None]; st=gf(rng.normal(0,1,(H,W)),2.2,axis=1)*1.7; hit=(st>.75-.55*nb)*nb; Y=Y*(1-.45*nb)+hit*.8; I*=1-nb*.8; Q*=1-nb*.8
    for _ in range(rng.poisson(.7+7*g)):                                          # ドロップアウト
        r=int(rng.integers(0,H)); c=int(rng.integers(0,W)); L=int(rng.integers(12,110)); Y[r:r+1+(rng.random()<.3),c:c+L]=np.linspace(1,.4,len(Y[0,c:c+L]))*(.75+.25*rng.random())
    if rf(t): ph=t*2.3; Y*=1+.055*np.sin(6.283*(y/H*1.5+ph))[:,None]; Y+=(.012+.03*g)*np.sin(np.arange(W)[None]*1.9+y[:,None]*.7+t*90)  # 高周波の混信
    Y=.055+.90*np.tanh(np.clip(Y,0,2)*1.18)/math.tanh(1.18)*.99
    return np.clip(yiq2rgb(np.stack([Y,I,Q],-1))*np.array([1.0,.985,1.0]),0,1)
def out(a):
    a=np.array(a); a[1::2]*=.965; im=Image.fromarray((a*255+.5).astype('uint8')).resize((1440,1080),Image.BICUBIC); return im
def tailframe(k,rng):
    """録画終わり: 砂嵐→青画面"""
    t=k/FPS
    if t<.55:
        n=gf(rng.normal(0,1,(H,W)),1.0,axis=1)*.42+.34; n+=.25*np.sin(np.arange(H)/38+t*40)[:,None]*.5; a=np.repeat(np.clip(n,0,1)[...,None],3,2)
    else:
        a=np.zeros((H,W,3))+np.array([.05,.07,.42]) ; a+=gf(rng.normal(0,1,(H,W)),2,axis=1)[...,None]*.02
        im=Image.new('L',(W,H)); ImageDraw.Draw(im).text((44,34),'STOP',255,F); o=g2(np.asarray(im,float)/255,(.4,.9))[...,None]; a=a*(1-o)+.9*o
    return np.clip(a,0,1)
def sound(n):
    """合成音: ハム, ポンプ, 残響, 点火, 高周波の混信, テープヒス"""
    sr=48000; N=int(n/FPS*sr); t=np.arange(N)/sr; r=np.random.default_rng(3); no=lambda:r.normal(0,1,N); ss=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
    lp=lambda x,f:np.fft.irfft(np.fft.rfft(x)/(1+(np.fft.rfftfreq(N,1/sr)/f)**4),N); hp=lambda x,f:x-lp(x,f)
    P=[8.0,3.5,5.5]; near=.45+.55*ss(t/6)
    hum=sum(a*np.sin(6.283*60*h*t+h) for h,a in ((1,.05),(2,.11),(3,.03),(4,.05),(6,.02),(10,.008)))*.42*(1-.6*ss((t-IGN)/.1))
    pump=(np.maximum(0,np.sin(6.283*24.6*t+.6*np.sin(6.283*.4*t)))**5*.30*(1+.4*lp(no(),6)*40/40)+.05*np.sin(6.283*49.2*t))*near; pump=lp(pump+lp(no(),700)*.05*(1+np.sin(6.283*24.6*t)),1400)
    turbo=(.012*np.sin(6.283*(812*t+.8*np.sin(t*1.3)))+.006*np.sin(6.283*1624*t))*near
    d=t-IGN; on=(d>0)*(t<OFF+.08); lev=on*(.25+.45*ss(d/1.5)+.5*ss((t-14.5)/4)); buzz=np.sign(np.sin(6.283*120*t+.5*np.sin(6.283*3*t)))*.5+np.sin(6.283*(240+18*ss((t-14)/6))*t)*.4+hp(no(),2500)*.35*np.maximum(0,np.sin(6.283*120*t)); buzz=lp(hp(buzz,90),5200)*lev*.17*(1+.35*np.sin(t*37)*(t>17.6))
    ev=np.zeros(N)
    def clunk(at,a,f=70,k=9): 
        q=t-at; m=q>0; ev[m]+=a*(np.sin(6.283*f*q[m])*np.exp(-q[m]*k)+.6*np.sin(6.283*f*3.7*q[m])*np.exp(-q[m]*k*3)+r.normal(0,.5,m.sum())*np.exp(-q[m]*70))
    for a,b,f in ((IGN-.62,.25,240),(IGN-.33,.3,220),(IGN-.06,.5,150),(IGN,1.5,46),(IGN+.35,.35,310),(IGN+.8,.3,290),(IGN+1.5,.4,120),(17.6,.45,90),(OFF,1.2,55),(OFF+.1,.5,190)): clunk(a,b,f,7 if b>1 else 16)
    step=np.zeros(N); T0=0.3
    while T0<21.3:                                                               # カメラ側の足音(姿は映らない)
        mv=1 if (T0<7.2 or 9.35<T0<10.6 or 12.3<T0<14.6 or 17.2<T0<21.2) else 0
        if mv: q=t-T0; m=(q>0)&(q<.25); step[m]+=(r.normal(0,1,m.sum())*np.exp(-q[m]*55)*.10+np.sin(6.283*92*q[m])*np.exp(-q[m]*38)*.16)*r.uniform(.6,1.1)
        T0+=1/1.85*r.uniform(.92,1.08)*(.72 if T0>17.2 or 9.35<T0<10.6 else 1)
    step=lp(step,2600); rust=lp(hp(no(),500),3500)*np.clip(lp(no(),1.2)*160,0,1)*.02
    dry=hum+pump+turbo+buzz+ev*.55+step; L=int(sr*1.9); ir=r.normal(0,1,L)*np.exp(-np.arange(L)/sr*3.4); ir=np.fft.irfft(np.fft.rfft(ir)/(1+(np.fft.rfftfreq(L,1/sr)/2600)**2),L); ir/=np.sqrt((ir**2).sum()); M=1<<int(np.ceil(np.log2(N+L))); wet=np.fft.irfft(np.fft.rfft(dry,M)*np.fft.rfft(ir,M),M)[:N]
    x=dry*.75+wet*.38+rust; g=np.array([glitch(q) for q in np.arange(0,n)/FPS]); g=np.interp(t,np.arange(n)/FPS,g); x*=1-.55*np.clip(g-.3,0,.9); x+=hp(no(),1800)*(.010+.05*np.clip(g,0,1.2))+(np.sin(6.283*59.94*t)>.97)*.05*np.clip(g,0,1)
    env=lp(np.abs(x),2.5); x=x/(.10+env)**.55*.62; x=np.tanh(x*1.5)                                            # 自動録音レベル
    x=lp(hp(x,85),6500); wow=t+.0011*np.sin(6.283*.7*t)+.00018*np.sin(6.283*7*t); x=np.interp(wow,t,x)
    e=END; x[t>e]=0; m=(t>e)&(t<e+.55); x[m]=lp(no(),7000)[m]*.16; x+=lp(no(),5000)*.0035; q=t-e-.55; m=q>0; x[m]+=.35*np.sin(6.283*110*q[m])*np.exp(-q[m]*45)
    return (np.clip(x*.8/np.abs(x).max()*1.05,-1,1)*32767).astype('<i2'),sr
def one(f):
    src,st,keep,NF=JOB; rng=np.random.default_rng(f)
    if f>=NF: return np.asarray(out(tailframe(f-NF,rng))).tobytes()
    a=load(f'{src}/{f:04d}.png'); b=load(f'{src}/{f+1:04d}.png'); im=out(tape(a,b,f/FPS,rng))
    if st and f in keep: im.save(f'{st}/vhs_{f:04d}.png')
    return np.asarray(im).tobytes()
def run(src,dst,st,keep,snd=None):
    global JOB
    import imageio_ffmpeg,wave
    from multiprocessing import get_context
    NF=int(END*FPS); NT=NF+int(TAIL*FPS); JOB=(src,st,keep,NF)
    x,sr=(snd or sound)(NT); w=wave.open(dst+'.wav','wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(x.tobytes()); w.close()
    p=subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(),'-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1440x1080','-r',str(FPS),'-i','-','-i',dst+'.wav','-c:v','libx264','-preset','medium','-crf','21','-maxrate','14M','-bufsize','20M','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-shortest','-movflags','+faststart',dst],stdin=subprocess.PIPE)
    with get_context('fork').Pool(4) as pool:
        for b in pool.imap(one,range(NT),chunksize=4): p.stdin.write(b)
    p.stdin.close(); p.wait(); os.remove(dst+'.wav'); print('done',NT)
if __name__=='__main__':
    if sys.argv[1]=='--test':
        ims=[]
        for f in map(int,sys.argv[4].split(',')): a=load(f'{sys.argv[2]}/{f:04d}.png'); ims.append(Image.fromarray((tape(a,a,f/FPS,np.random.default_rng(f))*255).astype('uint8')))
        s=Image.new('RGB',(W*3,H*-(-len(ims)//3))); [s.paste(m,(i%3*W,i//3*H)) for i,m in enumerate(ims)]; s.save(sys.argv[3]); sys.exit()
    run(sys.argv[1],sys.argv[2],sys.argv[3] if len(sys.argv)>3 else None,{45,205,272,292,372,470,548,600})
