"""found.py の EXR 連番 → 自動露出 → ビデオカメラ/監視カメラ → mp4。効果は機材で実際に起きるものだけで、出来事に合わせた画面の乱れは入れない。
found_tape.py indir out.mp4 [sound.wav]   |   --test indir out.png f1,f2,..   |   --stills indir outdir f1,f2,.."""
import os,sys,math,subprocess,numpy as np,OpenEXR
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import gaussian_filter as gf,gaussian_filter1d as g1
from story import *
W,H=640,480; HERE=os.path.dirname(os.path.abspath(__file__)); FN=os.environ.get('FONT') or HERE+'/fonts/Anybody-UltraExpandedBlack.ttf'; FT=ImageFont.truetype(FN,19); FS=ImageFont.truetype(FN,15)
def rd(p):
    with OpenEXR.File(p) as f: c=f.channels(); a=(c['RGB'].pixels if 'RGB' in c else c['RGBA'].pixels[...,:3]).astype('f4')
    return np.nan_to_num(np.clip(a,0,200))
src=lambda f,v:f-f%3 if v=='B' else f
yy,xx=np.mgrid[-1:1:360j,-1:1:480j]; CW=np.exp(-(xx**2+yy**2)*1.1); CW/=CW.sum()
def meter(a): y=a@np.array([.299,.587,.114]); y=y[:360,:480] if y.shape==(360,480) else np.asarray(Image.fromarray(y.astype('f4')).resize((480,360))); k=np.percentile(y,96); return float((np.minimum(y,k)*CW).sum())+1e-5
MAXG=dict(A=95,B=26,C=30)
def gains(d,fs,view=None):
    """自動露出: 測光値を約0.3秒(明)/0.9秒(暗)遅れで追う。光量不足のときは増感の上限で止まる"""
    G={}; g=None; last=None
    for f in fs:
        t=tau(f); v=view or shot(t); tg=min(MAXG.get(v,40),.23/meter(rd(f'{d}/{src(f,v):04d}.exr')))
        if v!=last: g=tg
        k=1-math.exp(-1/FPS/(.28 if tg<g else .85)); g*=(tg/g)**k; G[f]=g; last=v
    return G
RY=np.array([[.299,.596,.211],[.587,-.274,-.523],[.114,-.322,.312]]); YR=np.array([[1,1,1],[.956,-.272,-1.106],[.621,-.647,1.703]])
def label(a,t,v):
    im=Image.new('L',(W,H)); d=ImageDraw.Draw(im); s=int(3*3600+11*60+38+t+PRE)
    if v=='B': d.text((22,16),f'CAM 2   98-01-17  {s//3600:02d}:{s//60%60:02d}:{s%60:02d}',font=FS,fill=255)
    elif v=='A': d.text((40,H-76),f'AM {s//3600:2d}:{s//60%60:02d}',font=FT,fill=255); d.text((40,H-52),'JAN.17 1998',font=FT,fill=255)
    else: s-=74; d.text((W-172,H-52),f'{s//3600:2d}:{s//60%60:02d}:{s%60:02d}',font=FT,fill=255)
    m=np.asarray(im,float)/255; m=gf(m,.6)[...,None]; sh=np.roll(m,(2,2),(0,1)); a=a*(1-.55*sh*(1-m)); return a*(1-m*.92)+m*.86
def tape(lin,g,t,v,osd=True):
    r=np.random.default_rng(int(round((t+PRE)*FPS))*3+ord(v[0])); a=lin*g
    if a.shape[:2]!=(H,W): a=np.stack([np.asarray(Image.fromarray(a[...,i]).resize((W,H),Image.BICUBIC)) for i in range(3)],-1).clip(0)
    hi=np.clip(a-1.6,0,8); a=a+.10*gf(hi,(3,3,0))+.035*gf(hi,(14,14,0))+.012*hi.mean(0,keepdims=True)          # にじみと CCD の縦の滲み
    a=1-np.exp(-1.25*a); a=np.clip(a,0,1)**(1/2.2); a=.028+.95*a
    n=.007+.0042*math.sqrt(max(g,1))*(1.5 if v=='B' else 1); q=a@RY; Y,C=q[...,0],q[...,1:]
    ir=v=='B' and t>19.8; C=C*(0 if ir else .45 if v=='B' else .9)
    Y=Y+r.normal(0,1,(H,W))*n*.55+g1(r.normal(0,1,(H,W)),1.3,axis=1)*n*1.25*(1.15-Y)
    if v!='B': C=C+gf(r.normal(0,1,(H,W,2)),(1.2,6,0))*n*4.5
    if osd: b=label(np.repeat(Y[...,None],3,2),t,v)[...,0]; C=C*(1-np.clip(np.abs(b-Y)*4,0,1))[...,None]; Y=b
    Y=g1(Y,.75 if v!='B' else 1.25,axis=1); Y=Y+.55*(Y-g1(Y,2.2,axis=1)); C=np.roll(g1(g1(C,5.5,axis=1),1.0,axis=0),3,1)      # 輝度は約330本、色はその1/6
    j=g1(r.normal(0,1,H),7)*.55+g1(r.normal(0,1,H),40)*1.2                                                      # 走査線の横揺れ(1画素未満)
    if v!='B': k=np.arange(H)-(H-7); j=j+np.where(k>0,k*3.2+r.normal(0,1.5,H),0)                                # 下端のヘッド切替
    x=np.arange(W)[None]-j[:,None]; i=np.floor(x).astype(int); f=x-i; R=np.arange(H)[:,None]; w=lambda Z:Z[R,i.clip(0,W-1)]*(1-f)+Z[R,(i+1).clip(0,W-1)]*f; Y=w(Y); C=np.stack([w(C[...,0]),w(C[...,1])],-1)
    if v!='B':
        for _ in range(r.poisson(.16)): y0,x0,l=r.integers(0,H-3),r.integers(0,W-60),r.integers(12,70); Y[y0,x0:x0+l]+=.5*np.linspace(1,0,len(Y[y0,x0:x0+l]))
    else: Y=Y+.012*np.sin(np.arange(H)[:,None]/H*6.28*1.5+t*2.4)                                                  # 電源のうなりによる明るさの帯
    return np.clip(np.concatenate([Y[...,None],C],-1)@YR,0,1)
def big(a): return Image.fromarray((a*255).astype('uint8')).resize((1440,1080),Image.BICUBIC)
def frame(d,f,g): v=shot(tau(f)); return tape(rd(f'{d}/{src(f,v):04d}.exr'),g,tau(src(f,v)),v)
def _w(a): return big(frame(*a)).tobytes()
def write(out,it,wav=None,crf='17'):
    import imageio_ffmpeg; c=[imageio_ffmpeg.get_ffmpeg_exe(),'-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1440x1080','-r',str(FPS),'-i','-']+(['-i',wav] if wav else [])+['-c:v','libx264','-preset','fast','-crf',crf,'-pix_fmt','yuv420p']+(['-c:a','aac','-b:a','192k'] if wav else [])+['-movflags','+faststart',out]; p=subprocess.Popen(c,stdin=subprocess.PIPE)
    for b in it: p.stdin.write(b)
    p.stdin.close(); assert p.wait()==0
if __name__=='__main__':
    a=sys.argv
    if a[1] in('--test','--stills'):
        fs=list(map(int,a[4].split(','))); d=a[2]; o=[]
        for f in fs: v=shot(tau(f)); g=min(MAXG[v],.23/meter(rd(f'{d}/{src(f,v):04d}.exr'))); o.append(big(frame(d,f,g)))
        if a[1]=='--stills': os.makedirs(a[3],exist_ok=True); [m.save(f'{a[3]}/{f:04d}.png') for f,m in zip(fs,o)]
        else:
            s=Image.new('RGB',(640*4,480*-(-len(o)//4))); [s.paste(m.resize((640,480)),(i%4*640,i//4*480)) for i,m in enumerate(o)]; s.save(a[3])
    else:
        from multiprocessing import Pool
        G=gains(a[1],range(N))
        with Pool(4) as p: write(a[2],p.imap(_w,((a[1],f,G[f]) for f in range(N)),8),a[3] if len(a)>3 else None)
