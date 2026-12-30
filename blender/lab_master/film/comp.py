# put the wearer into the laboratory, let the lamps bloom, grade, write the film.  comp.py out.mp4 [frames...]
import bpy,OpenImageIO as oi,glob,os,sys,numpy as np,cv2,subprocess
from PIL import Image
sys.path.insert(0,'.'); import shots,plasma; from v import rd
W,H=1080,1920; rs=lambda a,i=cv2.INTER_CUBIC: cv2.resize(a,(W,H),interpolation=i)
K={k:{int(p[-8:-4]):rd(p)[:,:,:3] for p in glob.glob(f'bg/{k}_*.exr')} for k in('off','on')}; tone=lambda a:(np.clip(a/(a+.15),0,1)*255).astype(np.uint8)
def flow(a,b): g=lambda x:cv2.cvtColor(tone(x),cv2.COLOR_RGB2GRAY); return cv2.calcOpticalFlowFarneback(g(a),g(b),None,.5,5,41,4,7,1.5,cv2.OPTFLOW_FARNEBACK_GAUSSIAN)
F={}
def plate(k,f):
    n,a,b=shots.shot(f); q=sorted(i for i in K[k] if a<=i<b); lo=max(i for i in q if i<=f); hi=min([i for i in q if i>=f] or [lo])
    if lo==hi: return K[k][lo]
    A,B=K[k][lo],K[k][hi]; t=(f-lo)/(hi-lo)
    if (k,lo) not in F: F[k,lo]=(flow(A,B),flow(B,A))
    ab,ba=F[k,lo]; h,w=A.shape[:2]; y,x=np.mgrid[0:h,0:w].astype(np.float32); mv=lambda im,d,s:cv2.remap(im,x-d[...,0]*s,y-d[...,1]*s,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    return mv(A,ab,t)*(1-t)+mv(B,ba,1-t)*t
def agx(c):          # soft shoulder that lets very bright colour run to white
    M=np.array([[.8425,.0784,.0792],[.0423,.8786,.0792],[.0424,.0784,.8791]],np.float32); I=np.linalg.inv(M).astype(np.float32); x=np.clip((np.log2(np.maximum(c@M.T,1e-10))+12.47393)/16.5,0,1); x2=x*x; x4=x2*x2
    y=15.5*x4*x2-40.14*x4*x+31.96*x4-6.868*x2*x+.4298*x2+.1191*x-.00232; l=(y@np.array([.2126,.7152,.0722],np.float32))[...,None]; y=l+(np.maximum(y,0)**1.06-l)*1.22; return np.clip(np.clip(y@I.T,0,1)**2.2,0,1)
def parts(p):
    o={}
    for k in range(oi.ImageBuf(p).nsubimages): b=oi.ImageBuf(p,k,0); a=b.get_pixels(oi.FLOAT); o.update({n.split('.')[-2]+'.'+n.split('.')[-1] if '.' in n else n:a[:,:,i] for i,n in enumerate(b.spec().channelnames)}); o.update({f'{k}.{n}':a[:,:,i] for i,n in enumerate(b.spec().channelnames)}); sizes=None
    z=next(v for n,v in o.items() if n.endswith(('Z','.V'))); v=[next(x for n,x in o.items() if n.endswith(c)) for c in 'RGBA']; return np.dstack(v).astype(np.float32),z
def layers(p):
    if oi.ImageBuf(p).nsubimages>1: return parts(p)
    b=oi.ImageBuf(p); n=list(b.spec().channelnames); a=b.get_pixels(oi.FLOAT); g=lambda e:a[:,:,next(i for i,k in enumerate(n) if k.endswith(e))]; return np.dstack([g('Combined.'+c) for c in 'RGBA']).astype(np.float32),next(g(e) for e in('Depth.Z','Depth.V','Z') if any(k.endswith(e) for k in n))
def frame(f):
    p=next(p for p in(f'fgy/{f:04d}.exr',f'fgx/{f:04d}.exr') if os.path.exists(p)); x,z=layers(p) if 204<=f<288 else (rd(p).astype(np.float32),None); a0=x[:,:,3]; a1=cv2.GaussianBlur(cv2.medianBlur(a0,5),(0,0),1.5); e=cv2.GaussianBlur(((a0>.02)&(a0<.98)).astype(np.float32),(0,0),1.5); e=np.clip(e*2.5,0,1); a=np.clip(rs(a0*(1-e)+a1*e,cv2.INTER_LINEAR),0,1)[...,None]; c=np.maximum(rs(x[:,:,:3],cv2.INTER_LANCZOS4),0); c+= .35*(c-cv2.GaussianBlur(c,(0,0),1.6)); c=np.maximum(c,0); p=shots.power(f); b=plate('off',f)*(1-p); b=b+plate('on',f)*p if p>0 else b
    img=c+rs(b.astype(np.float32))*{'A':1.1,'B':.75,'C':.5,'D':1.1,'E':1.1,'G':1.1,'H':1.1}[shots.shot(f)[0]]*(1-a)
    if z is not None: img=img+plasma.draw(f,z)*.9
    hot=np.maximum(img-.75*(1+3*p),0); hot=np.minimum(hot,6); bl=0
    s=cv2.resize(hot,(W//4,H//4),interpolation=cv2.INTER_AREA)
    for sg,k in((2.2,.20),(8,.12),(26,.09)): bl=bl+cv2.GaussianBlur(s,(0,0),sg)*k
    img=img+rs(bl,cv2.INTER_LINEAR); y,xx=np.mgrid[0:H,0:W].astype(np.float32); r=((xx/W-.5)**2*1.1+(y/H-.5)**2*.9); img=img*(1-.75*r)[...,None]; ex=2.**(.15*p+{'A':1.25,'B':1.7,'C':2.4,'D':1.25,'E':1.25,'G':1.25,'H':1.25}[shots.shot(f)[0]]*(1-p)); o=agx(img*ex); o=np.where(o<.0031308,o*12.92,1.055*np.maximum(o,1e-9)**(1/2.4)-.055)
    o=o+np.random.default_rng(f).normal(0,.0085,(H,W,1)); return (np.clip(o,0,1)*255+.5).astype(np.uint8)
if __name__=='__main__':
    if len(sys.argv)>2:
        Image.fromarray(np.concatenate([cv2.resize(frame(int(i)),(540,960),interpolation=cv2.INTER_AREA) for i in sys.argv[2:]],1)).save(sys.argv[1]); sys.exit()
    q=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-',*(['-i','snd.wav','-c:a','aac','-b:a','192k'] if os.path.exists('snd.wav') else []),'-c:v','libx264','-crf','18','-preset','slow','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',sys.argv[1]],stdin=subprocess.PIPE)
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(4) as ex:
        for im in ex.map(frame,shots.ORDER): q.stdin.write(im.tobytes())
    q.stdin.close(); q.wait()
