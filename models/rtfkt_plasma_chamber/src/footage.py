"""深夜の実験棟を家庭用ビデオカメラで撮った想定のワンカット(無人)。 footage.py outdir start step [w h samples]
出力は素材の連番。テープの劣化・音は vhs.py で付ける。"""
import sys,os,math,random
A=sys.argv[1:]; sys.argv=['experiment.py','full','none','-','480','360','8']
import experiment as E
import bpy; from mathutils import Vector
sc=E.sc; cP=E.cP; FPS=30; DUR=22.0; N=int(FPS*DUR); IGN=9.2; OFF=20.3
W,H,SPP=(int(x) for x in (A[3:6] or (480,360,8)))
for o in list(E.cE.objects):                                   # 容器内は外から見えないので放電管以外は省く
    if o.name!='ICP_discharge': bpy.data.objects.remove(o)
for o in list(cP.objects):
    if o.type=='LIGHT': bpy.data.objects.remove(o)
bs=lambda n: next(q for q in bpy.data.materials[n].node_tree.nodes if q.type=='BSDF_PRINCIPLED').inputs
random.seed(4); ss=lambda x:max(0,min(1,x))**2*(3-2*max(0,min(1,x)))
def hall_light(t):
    """天井灯: 点火の瞬間に落ち、数回ちらついて消える"""
    if t<IGN-.05: return 1-.25*(math.sin(t*61)>.97)
    d=t-IGN
    if d<1.5: return (.75 if (int(d*17)*7919%5) in(1,3) else .05)*(1-d/2.2)
    return .012
def plasma(t):
    d=t-IGN
    if d<0: return .5*(-.62<d<-.55)+.3*(-.33<d<-.28)
    v=1.9*math.exp(-d*5)+.55*ss(d/1.5)+.55*ss((t-14.5)/4); v*=1+.10*math.sin(t*37)+.08*math.sin(t*83+1)
    if t>17.8: v*=1.25+.55*math.sin(t*29)*math.sin(t*11)
    if t>OFF: v*=0 if t>OFF+.12 else 2.2
    return max(0,v)
def expo(t):
    """自動露出: 遅れて追従"""
    e=2.7
    if t>=IGN-.05: e=2.7+.55*ss((t-IGN-1.0)/2.2)-1.5*ss((t-IGN)/.35)*(1-ss((t-IGN-1.0)/2.0))
    e-=.75*ss((t-15.5)/3); 
    e-=1.05*ss((t-12.8)/1.9)*(1-ss((t-17.0)/1.0))      # 寄りでは白パネルに合わせて絞る
    if t>OFF+.1: e+=1.1*ss((t-OFF-.1)/.8)
    return e
# 位置, 注視点, 焦点距離
K=[(0,(-3.0,-6.5,1.50),(.9,.9,1.05),33),(1.6,(-2.7,-5.9,1.47),(.3,.6,1.25),33),(4,(-1.9,-4.5,1.52),(0,.1,1.30),33),(5.6,(-1.35,-3.65,1.50),(-.05,0,.95),34),(7,(-1.1,-3.2,1.52),(0,0,1.75),36),(8.4,(-1.05,-3.1,1.53),(0,0,2.08),62),(9.25,(-1.05,-3.08,1.53),(0,0,2.10),66),
 (9.7,(-1.15,-3.45,1.42),(.25,0,1.85),60),(10.6,(-1.25,-3.8,1.50),(-.05,0,1.95),36),(12.2,(-1.0,-3.45,1.50),(0,0,1.95),36),(14,(-.35,-2.7,1.50),(0,-.6,1.72),40),(15.2,(-.15,-2.45,1.55),(0,-.72,1.72),74),(16.8,(-.12,-2.42,1.55),(.01,-.72,1.72),78),
 (17.8,(-.2,-2.6,1.55),(0,-.2,2.0),50),(18.6,(-.7,-3.5,1.45),(.2,0,1.7),35),(19.5,(-1.0,-4.1,1.50),(-.1,0,1.55),33),(20.3,(-1.15,-4.4,1.47),(.05,0,1.50),33),(20.9,(-1.3,-4.7,1.30),(.3,-.5,.8),33),(21.4,(-1.5,-5.0,1.05),(-.9,-3.3,.05),33),(22.1,(-1.7,-5.2,.95),(-1.3,-3.9,0),33)]
flat=[(k[0],*k[1],*k[2],k[3]) for k in K]
def path(t):
    i=max(0,min(len(flat)-2,sum(1 for k in flat if k[0]<=t)-1)); p0,p1,p2,p3=flat[max(0,i-1)],flat[i],flat[i+1],flat[min(len(flat)-1,i+2)]; h=p2[0]-p1[0]; u=max(0,min(1,(t-p1[0])/h)); o=[]
    for j in range(1,8):
        m1=(p2[j]-p0[j])/(p2[0]-p0[0])*h; m2=(p3[j]-p1[j])/(p3[0]-p1[0])*h
        o.append((2*u**3-3*u*u+1)*p1[j]+(u**3-2*u*u+u)*m1+(3*u*u-2*u**3)*p2[j]+(u**3-u*u)*m2)
    return o
def wob(t,s): return sum(a*math.sin(t*f*6.283+s*(i+2)*1.7) for i,(f,a) in enumerate(((.31,.9),(.73,.6),(1.37,.35),(2.9,.16),(5.3,.07),(8.7,.035))))
k=bpy.data.cameras.new('CAM_handheld'); cam=bpy.data.objects.new('CAM_handheld',k); cP.objects.link(cam); sc.camera=cam; k.clip_start=.02; k.sensor_fit='HORIZONTAL'
k.dof.use_dof=True; k.dof.aperture_fstop=9
l=bpy.data.lights.new('Camera_lamp','SPOT'); l.spot_size=math.radians(62); l.spot_blend=.75; l.shadow_soft_size=.018; l.color=(1,.90,.76); lo=bpy.data.objects.new('Camera_lamp',l); lo.parent=cam; lo.location=(.02,.075,-.02); cP.objects.link(lo)
g=bpy.data.lights.new('Plasma_light','POINT'); g.color=(.42,.24,1); g.shadow_soft_size=.09; go=bpy.data.objects.new('Plasma_light',g); go.location=(0,-.0,2.17); cP.objects.link(go); go.visible_camera=False
g2=bpy.data.lights.new('Window_light','SPOT'); g2.color=(.50,.32,1); g2.shadow_soft_size=.03; g2.spot_size=1.5; g2.spot_blend=1; go2=bpy.data.objects.new('Window_light',g2); d=E.sph(-90,E.PL); go2.location=(E.C+d*1000)*E.S; E.look(go2,(E.C+d*2000)*E.S); cP.objects.link(go2); go2.visible_camera=False
bs('redglow')['Emission Strength'].default_value=.03; bs('cyan')['Emission Strength'].default_value=0; bs('h_led')['Base Color'].default_value=(.35,.35,.35,1); bs('h_ind')['Emission Strength'].default_value=1
for m in bpy.data.materials:      # 480線では見えない角丸め・遮蔽計算を省いて高速化
    nt=m.node_tree
    for n in list(nt.nodes):
        if n.type=='BEVEL': nt.nodes.remove(n)
        elif n.type=='AMBIENT_OCCLUSION': n.samples=1; n.only_local=True
bs('h_win')['Emission Strength'].default_value=.02; led=bs('h_led')['Emission Strength']; led0=6.5
lens=bs('lens'); lens['Emission Color'].default_value=(.46,.27,1,1)
val=next(q for q in bpy.data.materials['ICP_discharge'].node_tree.nodes if q.type=='VALUE').outputs[0]; bpy.data.materials['ICP_discharge'].node_tree.animation_data_clear()
sc.render.fps=FPS; sc.frame_start=0; sc.frame_end=N-1
r=sc.render; r.resolution_x=W; r.resolution_y=H; sc.cycles.samples=SPP; sc.cycles.max_bounces=4; sc.cycles.diffuse_bounces=2; sc.cycles.glossy_bounces=2; sc.cycles.transmission_bounces=4; sc.cycles.sample_clamp_indirect=3
r.use_motion_blur=False; r.image_settings.file_format='PNG'; sc.view_settings.look='AgX - Medium High Contrast'; r.use_persistent_data=True; r.threads_mode='FIXED'; r.threads=2
def pose(t):
    q=path(t); v=sum((a-b)**2 for a,b in zip(path(t+.05)[:3],path(t-.05)[:3]))**.5/.1; st=min(1,v/.8); ph=t*1.85*6.283   # 歩調
    p=Vector(q[:3])+Vector((.012*wob(t,1)+.014*st*math.sin(ph/2),.010*wob(t,2),.010*wob(t,3)+.020*st*abs(math.sin(ph/2)))); a=Vector(q[3:6]); D=(a-p).length
    a+=Vector((wob(t,4),0,wob(t,5)))*D*.0135*(1 if q[6]<50 else .6)
    if 0<t-IGN<.7: a+=Vector((math.sin(t*47),0,math.cos(t*39)))*.12*math.exp(-(t-IGN)*6)
    cam.location=p; E.look(cam,a); cam.rotation_euler.rotate_axis('Z',math.radians(1.5+1.3*wob(t,6)+1.0*st*math.sin(ph/2))); k.lens=q[6]; k.dof.focus_distance=max(.5,D-(.55 if q[6]<50 else .16))
def state(t):
    pose(t); h=hall_light(t); led.default_value=led0*h*.55; v=plasma(t); val.default_value=2.4*v; g.energy=15*v; g2.energy=5*v*ss((t-IGN-1)/2); lens['Emission Strength'].default_value=1.6*v*ss((t-IGN-.8)/2)
    l.energy=48*(0 if t<IGN+2.0 or (t<IGN+2.25 and int(t*30)%3) else 1); sc.view_settings.exposure=expo(t)
if __name__=='__main__':
    out=os.path.abspath(A[0]); os.makedirs(out,exist_ok=True)
    for f in ([int(x) for x in A[1][1:].split(',')] if A[1][0]=='=' else range(int(A[1]),N,int(A[2]))):
        sc.frame_set(f); state(f/FPS); r.filepath=f'{out}/{f:04d}.png'
        if not os.path.exists(r.filepath): bpy.ops.render.render(write_still=True)
