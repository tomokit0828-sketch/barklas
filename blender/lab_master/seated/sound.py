# every sound is a recording, only cut, sped up or slowed down, filtered and placed: real keyboard, real servo motors, real 3D printer, real door
import numpy as np,random,glob,subprocess,os,sys; from scipy.io import wavfile; from scipy.signal import butter,sosfilt,fftconvolve
SR=48000; W='snd/'; sys.path.insert(0,'.'); import bpy,rig
def load(p):
    d=subprocess.run(['ffmpeg','-loglevel','error','-i',p,'-ar',str(SR),'-ac','1','-f','f32le','-'],capture_output=True).stdout; a=np.frombuffer(d,'f').astype('d'); return a/np.abs(a).max()
def filt(a,k,f): return sosfilt(butter(2,f,k,fs=SR,output='sos'),a)
order=[(0,72),(72,150),(216,264),(150,216)]; MAP={}; n=0
for a,b in order:
    for f in range(a,b): MAP[f]=n; n+=1
L=int((n/24+.0)*SR); mix=np.zeros((L+SR*2,2)); send=np.zeros(L+SR*2)
def at(f): i=int(f); return (MAP[i]+f-i)/24 if i in MAP else None
def put(a,t,g,pan=0.,wet=.15):
    i=int(t*SR); a=a[:len(mix)-i]*g; l,r=np.cos((pan+1)*np.pi/4),np.sin((pan+1)*np.pi/4); mix[i:i+len(a),0]+=a*l; mix[i:i+len(a),1]+=a*r; send[i:i+len(a)]+=a*wet
def speed(a,r): x=np.arange(0,len(a)-1,r); return np.interp(x,np.arange(len(a)),a)
def fade(a,i=.004,o=.03): a=a.copy(); i,o=int(i*SR),int(o*SR); a[:i]*=np.linspace(0,1,i); a[-o:]*=np.linspace(1,0,o); return a
def loopable(a,x=.06): x=int(x*SR); b=a[:-x].copy(); k=np.sqrt(np.linspace(0,1,x)); b[:x]=b[:x]*k+a[-x:]*k[::-1]; return b
pr=load(W+'loop_3d_printer.wav'); door=load(W+'perc_door.wav'); r1,r3,r5=(load(W+f'mehackit_robot{i}.wav') for i in(1,3,5))
servo=loopable(r5[int(.03*SR):int(.95*SR)]); whir=loopable(r3[int(.10*SR):int(.42*SR)],.05); prn=loopable(pr[int(1*SR):int(6*SR)],.2)
def motor(src,a,b,lo,hi,g,pan,wet=.2):          # runs as fast as the part really moves
    N=int((b-a+4)/24*SR); f=a+np.arange(N)/SR*24; k=np.array([rig.go(x,a,b) for x in np.linspace(a,a+N/SR*24,400)]); v=np.abs(np.gradient(k)); v=np.interp(np.linspace(0,1,N),np.linspace(0,1,400),v/v.max()); pos=np.cumsum(lo+(hi-lo)*v)%(len(src)-1); s=np.interp(pos,np.arange(len(src)),src)*np.clip(v*1.6,0,1)**.7; put(fade(s,.02,.06),at(a),g,pan,wet)
def clunk(f,g,rate,pan=0): put(fade(speed(door[int(.12*SR):],rate),.002,.2),at(f)-.03,g,pan,.3)
# the machines in the room, once the screens are on
hum=filt(np.tile(speed(prn,.5),4)[:L+SR],'low',420); e=np.interp(np.arange(len(hum))/SR,[0,.45,1.2,2.8,5.8,7,9.72,10.15,L/SR+1],[0,0,.10,.10,.13,.09,.09,0,0]); put(hum*e,0,.9,0,.0)
KB=lambda k,u:load(f'snd/keys/{k}-{u}.wav')
sp=KB('39',1); 
for f,g in((12,.5),(15,.6),(18,.9)): put(speed(sp,.62),at(f),g*.5,.25,.35)          # the screens' relays
put(fade(speed(r1,.8)),at(18),.10,.3,.3)
for i,(f,k) in enumerate(((44,'3b'),(47,'3c'),(50,'1c'),(54,'3d'),(57,'3e'),(60,'3f'))): put(speed(KB(k,1),.8+.05*i),at(f),.42,(-1)**i*.35,.3)          # lamps strike
put(fade(speed(r3,1.35)),at(49.5),.34,0,.25); clunk(50.5,.16,1.3)          # the head comes up
# the seat
motor(prn,76,122,.35,.85,.55,-.1); motor(servo,84,126,.45,.95,.34,-.25); motor(whir,90,130,.45,.9,.20,.15); motor(servo,100,137,.7,1.45,.20,.35); motor(prn,108,146,.8,1.5,.30,.1)
for f,g,r,p in((75.5,.22,1.1,0),(116,.42,.62,-.1),(120,.24,.9,-.25),(124,.20,1.2,.1),(131,.22,1.4,.35),(139,.30,1.0,.1)): clunk(f,g,r,p)
# typing, stroke by stroke as the fingers do it

try: from pose import STROKES
except Exception: src=open('pose.py').read(); a=src.index('import random\ndef _strokes'); b=src.index('def stroke('); ns={}; exec(src[a:b],ns); STROKES=ns['STROKES']
hand={'l':['1e','1f','20','21','2c','2d','2e','10','11','12','13'],'r':['24','25','26','27','31','32','33','16','17','18','19']}; rnd=random.Random(3)
for t,nm in STROKES:
    u=at(t)
    if u is None or t>262: continue
    k='39' if 'Thumb' in nm else rnd.choice(hand[nm[0]]); g={True:.95,False:.55}[t>=242] if t>=216 else .42; g*=rnd.uniform(.75,1.05); p=(-.3 if nm[0]=='l' else .3)*(-1 if t<216 or t>=242 else 1)
    put(KB(k,1),u,g,p,.10); put(KB(k,0),u+.105+rnd.uniform(-.015,.02),g*.65,p,.10)
# everything dies: the screens' relays, then lamp after lamp, the head sinks
for f,g in((186,.8),(189,.6)): put(speed(sp,.55),at(f),g*.5,.2,.4)
for i,(f,k) in enumerate(((194,'3f'),(197,'3e'),(200,'3d'),(203,'3c'),(206,'3b'),(209,'1c'))): put(speed(KB(k,0),.95-.06*i),at(f),.36,(-1)**i*.35,.4)
put(fade(speed(r3,.8),.02,.2),at(200),.13,0,.3)
# the room: the tail of the door's own echo as reverberation
ir=door[int(.35*SR):int(1.5*SR)]*np.exp(-np.arange(int(1.5*SR)-int(.35*SR))/SR*5); ir=filt(ir,'high',150); ir/=np.sqrt((ir**2).sum()); d2=np.roll(ir,331); mix[:,0]+=fftconvolve(send,ir)[:len(mix)]*.35; mix[:,1]+=fftconvolve(send,d2)[:len(mix)]*.35
for c in(0,1): mix[:,c]=filt(mix[:,c],'high',38)
m=mix[:L]; m[-int(.25*SR):]*=np.linspace(1,0,int(.25*SR))[:,None]; m=np.tanh(m/np.percentile(np.abs(m),99.95)*.9)*.8; wavfile.write('mix_raw.wav',SR,(m*32767).astype('int16'))
print(n,L/SR)
