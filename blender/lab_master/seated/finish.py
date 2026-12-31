# the last step: a very faint grain, nothing else (no sharpening, no scaling); also measures jumps between neighbours
import sys,os,subprocess,numpy as np,OpenImageIO as oi
ORDER=[*range(0,150),*range(216,264),*range(150,216)]; F=[f for f in ORDER if os.path.exists(f'out/{f:04d}.png')]
p=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','24','-i','-','-i','mix.wav','-map','0:v','-map','1:a','-c:a','aac','-b:a','256k','-shortest','-c:v','libx264','-profile:v','high','-crf','15','-preset','medium','-x264-params','aq-mode=3','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-vf','scale=out_color_matrix=bt709','-movflags','+faststart',sys.argv[1]],stdin=subprocess.PIPE)
rng=np.random.default_rng(7); bank=[rng.normal(0,1,(2000,1200,1)).astype('f') for _ in range(4)]; S={}; W=[]
for i,f in enumerate(F):
    a=oi.ImageBuf(f'out/{f:04d}.png').get_pixels(oi.FLOAT)[:,:,:3]; a=a*np.float32(.74) if f>=242 else a; a=a*np.float32(min(1,f/10)) if f<10 else a; S[f]=a[::4,::4].copy(); W.append(f)
    y,x=rng.integers(0,80),rng.integers(0,120); n=bank[i%4][y:y+1920,x:x+1080]
    p.stdin.write((np.clip(a+n*(.0035+.004*np.sqrt(np.clip(a,0,1))),0,1)*255+.5).astype('uint8').tobytes())
p.stdin.close(); p.wait()
d=[float(np.abs(S[a]-S[b]).mean()*255) for a,b in zip(W,W[1:]+W[:1])]
print(len(F),'frames; loop step %.2f (before %.2f %.2f, after %.2f %.2f)'%(d[-1],d[-3],d[-2],d[0],d[1]))
print('largest',sorted(((round(v,1),W[i]) for i,v in enumerate(d)),reverse=True)[:12])
print('black corner',[round(float(S[k][:40,:40].mean()*255),2) for k in W[::33]]); print('missing',[f for f in ORDER if f not in S])
