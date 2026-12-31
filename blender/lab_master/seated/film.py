# film.py out scale samples frames... : the seated start-up, every frame a real picture of the moving pod and wearer
import sys,os,time,math,random; H=os.getcwd(); sys.path[:0]=[H,H+'/../shoot']
import pose,rig,shots,bpy; from mathutils import Vector as V,Matrix
out,scale,spp=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); want=[int(i) for i in sys.argv[4:]]; want=[f for f in want if not os.path.exists(f'{H}/{out}{f:04d}.png')]
if not want: sys.exit()
lo,hi=max(0,min(want)-1),min(rig.N,max(want)+1); assert len({rig.shot(f)[0] for f in want})==1; TL=lambda f:f+100
pose.P=Matrix(); sc,arm,_=pose.load(); wearer=set(bpy.data.objects)-set(_); PW=Matrix.Translation((pose.SX,pose.SY,pose.SZ))@Matrix.Rotation(math.pi/2,4,'Z')
for l in [o for o in bpy.data.objects if o.type=='LIGHT']: bpy.data.objects.remove(l)
pods=[o for o in bpy.data.objects if o not in wearer and o.name in sc.collection.all_objects]; wearer={o for o in bpy.data.objects if o not in pods}
import wearmarks; wearmarks.apply(wearer)
# ---- the pod
G={}
for o in pods:
    c=sum((o.matrix_world@V(k) for k in o.bound_box),V())/8; g=rig.group(o.name,c)
    if g is None: o.hide_render=True; continue
    if g not in G: G[g]=bpy.data.objects.new('G '+g,None); sc.collection.objects.link(G[g]); G[g].rotation_mode='QUATERNION'
    if o.name.startswith('Keyboard'): o.matrix_world=Matrix.Translation((.07,-.035,0))@o.matrix_world          # pushed a hand's breadth up the desk, under the fingers
    W=o.matrix_world.copy(); o.parent=G[g]; o.matrix_parent_inverse=Matrix(); o.matrix_basis=W
prev={}
def key(o,M,f):
    l,q,s=M.decompose()
    if o.name in prev and prev[o.name].dot(q)<0: q.negate()
    prev[o.name]=q; o.location,o.rotation_quaternion=l,q; o.keyframe_insert('location',frame=TL(f)); o.keyframe_insert('rotation_quaternion',frame=TL(f))
for f in range(lo,hi+1):
    M,p=rig.mats(f); [key(e,M[g],f) for g,e in G.items()]
# ---- the wearer: clip underneath, sitting on top
B0={b.name:b.matrix_basis.copy() for b in arm.pose.bones}; hid=[o for o in bpy.data.objects if o.type=='MESH' and not o.hide_viewport]
for o in hid: o.hide_viewport=True
tr=[t for t in arm.animation_data.nla_tracks if t.name=='Stow'][0]; KEY=[]; wv=lambda t,k:sum(math.sin(t*a+k*b)*c for a,b,c in((1.1,3.1,.5),(2.7,1.7,.3),(5.3,5.9,.2)))
def nod(f):          # head hanging, jerk when the eyes strike, settles; a slow look round to the lens at the end
    if f<50: return 24+1.2*math.sin(f/9)
    t=(f-50)/24; return -7*math.exp(-t*4.5)*math.cos(t*9)-24*0+24*max(0,1-t/.09) if t<3 else 24*rig.ss((f-199)/13) if 199<f<216 else 0          # and it hangs again when the lamps have died
for f in range(lo,hi+1):
    t=f/24; p=rig.P(f); tr.mute=False
    for b in arm.pose.bones: b.matrix_basis=B0[b.name]
    sc.frame_set(1+int(f*30/24)%240); tr.mute=True
    B={b.name:b.matrix_basis.copy() for b in arm.pose.bones}
    for b in arm.pose.bones: b.matrix_basis=B[b.name]
    pose.seat(arm,f,p,nod(f),wv); KEY.append([b.matrix_basis.copy() for b in arm.pose.bones])
for o in hid: o.hide_viewport=False
for tk in arm.animation_data.nla_tracks: tk.mute=True
arm.animation_data.action=bpy.data.actions.new('Take'); last={}; arm.rotation_mode='QUATERNION'
for f,K in zip(range(lo,hi+1),KEY):
    key(arm,rig.mats(f)[0]['cabin']@PW,f)
    for b,m in zip(arm.pose.bones,K):
        l,q,s=m.decompose()
        if b.name in last and last[b.name].dot(q)<0: q.negate()
        last[b.name]=q; b.rotation_mode='QUATERNION'; b.location,b.rotation_quaternion,b.scale=l,q,s; [b.keyframe_insert(d,frame=TL(f)) for d in('location','rotation_quaternion','scale')]
# ---- the keys go down under the fingers
if lo>=150:
    import collections; k=bpy.data.objects['Keyboard_Keys']; me=k.data; W=k.matrix_basis; ad=collections.defaultdict(list); isl=[]; seen=set(); inv=PW
    for e in me.edges: a_,b_=e.vertices; ad[a_].append(b_); ad[b_].append(a_)
    for v0 in range(len(me.vertices)):
        if v0 in seen: continue
        st=[v0]; seen.add(v0); cc=[]
        while st:
            x=st.pop(); cc.append(x)
            for y in ad[x]:
                if y not in seen: seen.add(y); st.append(y)
        ps=[W@me.vertices[i].co for i in cc]; isl.append((cc,sum(p.x for p in ps)/len(ps),sum(p.y for p in ps)/len(ps)))
    down=collections.defaultdict(dict)
    for f,K in zip(range(lo,hi+1),KEY):
        for b,m in zip(arm.pose.bones,K): b.matrix_basis=m
        pose.up()
        for s_ in 'lr':
            for q in('Index','Mid','Ring','Pinky','Thumb'):
                d=pose.pressed(f,s_+q)
                if d>0: t_=PW@arm.pose.bones[s_+q+'3'].tail; i=min(range(len(isl)),key=lambda i:(isl[i][1]-t_.x)**2+(isl[i][2]-t_.y)**2); down[i][f]=max(d,down[i].get(f,0))
    k.shape_key_add(name='Basis'); dz=(W.to_3x3().inverted()@V((0,0,-.0045)))
    for i,ev in down.items():
        sk=k.shape_key_add(name=f'k{i}')
        for v_ in isl[i][0]: sk.data[v_].co=me.vertices[v_].co+dz
        for f in range(lo,hi+1): sk.value=ev.get(f,0.); sk.keyframe_insert('value',frame=TL(f))
    print('@keys pressed',len(down))
# ---- lamps: screens first, then the helmet
ON={'pink':44,'front':47,'eye':50,'green':54,'rest':57,'pack':60}
OFF={'pack':194,'rest':197,'green':200,'front':203,'pink':206,'eye':209}          # the last shot ends as dark as the first one begins
def lit(f,k): return shots.step(f,ON[k]) if not 190<=f<216 else {0:1,1:.35,2:.6,3:.12}.get(max(0,f-OFF[k]),0.)
def screen(f):
    if 186<=f<216: return {186:.3,187:.8,188:.1,189:.35}.get(f,0.)
    return {12:.5,13:.08,14:0,15:.7,16:.25,17:.05,18:.9}.get(f,0. if f<12 else 1.)*(1+.03*math.sin(f*1.9)+.02*math.sin(f*.7))
for m in {s.material for o in bpy.data.objects if o.type=='MESH' for s in o.material_slots if s.material}:
    for n in list(m.node_tree.nodes) if m.node_tree else ():
        if n.type!='BSDF_PRINCIPLED': continue
        s=n.inputs['Emission Strength']; v=s.default_value; Nm=m.name
        if Nm=='LED_White': s.default_value=0; continue
        if Nm=='Screen':          # the lens sees the picture, the room gets its full light
            nt=m.node_tree; lp,mr,val=(nt.nodes.new(k) for k in('ShaderNodeLightPath','ShaderNodeMapRange','ShaderNodeMath')); mr.inputs['To Min'].default_value=float(os.environ.get('SCR',28 if want[0]<40 or 72<=want[0]<150 else 32 if want[0]>=242 else 12)); mr.inputs['To Max'].default_value=4.5; val.operation='MULTIPLY'; nt.links.new(lp.outputs['Is Camera Ray'],mr.inputs['Value']); nt.links.new(mr.outputs[0],val.inputs[0]); nt.links.new(val.outputs[0],s); TEX=next(q for q in nt.nodes if q.type=='TEX_IMAGE'); TEX.interpolation='Closest'; IMG=[bpy.data.images.load(f'{H}/hud/screen_{k:02d}.png') for k in range(24)]; mr.inputs['To Min'].default_value*=float(os.environ.get('GAIN',.32)); mr.inputs['To Max'].default_value=2.6
            for f in range(lo,hi+1): val.inputs[1].default_value=screen(f); val.inputs[1].keyframe_insert('default_value',frame=TL(f))
            continue
        if Nm in('Glow_Purple','Blade_Light_Violet'):
            for l in list(s.links): m.node_tree.links.remove(l)
            for f in range(lo,hi+1): s.default_value=(.35 if Nm[0]=='G' else .3)*(.15+.75*rig.ss((f-72)/50))*(1-rig.ss((f-186)/8) if f<216 else 1); s.keyframe_insert('default_value',frame=TL(f))
            continue
        if v<=0 or s.links: continue
        lamp='pack' if not Nm.startswith('Helmet') else 'pink' if any(k in Nm for k in('ピンク','マゼンタ')) else 'front' if any(k in Nm for k in('前灯','フロント','液晶','ボルト')) else 'eye' if any(k in Nm for k in('アイ','眼窩','レッド','深赤','スリット','ドーム','すり鉢')) else 'green' if 'グリーン' in Nm else 'rest'
        for f in range(lo,hi+1): s.default_value=v*lit(f,lamp)*(1+.05*math.sin(f*.31+len(Nm))+.03*math.sin(f*1.3+len(Nm))); s.keyframe_insert('default_value',frame=TL(f))
w=bpy.data.worlds.new('Black'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[1].default_value=0
# ---- the camera
c=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); sc.collection.objects.link(c); sc.camera=c; c.rotation_mode='QUATERNION'; D=c.data; D.sensor_fit='VERTICAL'; D.sensor_height=36; D.clip_start=.02; D.dof.use_dof=True; view=rig.shot(want[0])[0]
for f in range(lo,hi+1):
    g=min(max(f,rig.shot(want[0])[1]),rig.shot(want[0])[2]-1); p,t,l,st,_=rig.cam(g); a=math.radians(.16); M=Matrix.Translation(p)@(t-p).to_track_quat('-Z','Y').to_matrix().to_4x4()@Matrix.Rotation(a*wv(f/24,1),4,'X')@Matrix.Rotation(a*wv(f/24,2),4,'Y'); key(c,M,f); D.lens=l; D.dof.aperture_fstop=float(os.environ.get('FST',{'keys':13,'wide':9,'rise':9}.get(view,10)))
    hd=V((-1.99,-1.08,1.0)) if view in('type','keys') else rig.mats(f)[0]['back']@PW@V((0,-.10,1.47)); D.dof.focus_distance=-(M.inverted()@hd).z; D.dof.keyframe_insert('focus_distance',frame=TL(f))
if view in('face','front','keys'):
    for o in pods:
        if o.name.startswith(('Monitor','Gantry','PC_','Light_Bar')): o.visible_camera=False
        if o.name.startswith(('Spine','Arch','Base_','Blade_','Swoosh','Downlight')): o.hide_render=True
if view=='type':          # the stowing robot arm would cross the mouse for half a second
    for o in bpy.data.objects:
        if o.name.startswith('Arm_R_'): o.visible_camera=False
if view=='rise':
    for o in pods:
        if o.name in('Monitor_Panel_1','Monitor_Screen_1','Monitor_Housing_1','Monitor_Ridge','Monitor_Mount'): o.visible_camera=False          # the near screen would stand in front of the wearer; its light stays
r=sc.render; r.engine='CYCLES'; cy=sc.cycles; cy.device='CPU'; cy.samples=spp; cy.use_adaptive_sampling=True; cy.adaptive_threshold=float(os.environ.get('THR',.05)); cy.use_denoising=True; cy.denoiser='OPENIMAGEDENOISE'; cy.denoising_input_passes='RGB_ALBEDO_NORMAL'; cy.denoising_prefilter='ACCURATE'; cy.max_bounces=5; cy.diffuse_bounces=2; cy.glossy_bounces=3; cy.transmission_bounces=5; cy.transparent_max_bounces=8; cy.caustics_reflective=cy.caustics_refractive=False; cy.sample_clamp_indirect=4
r.use_motion_blur='MB' in os.environ; r.filter_size=1.1; r.motion_blur_shutter=.5; r.use_persistent_data=True; r.use_compositing=True; r.compositor_device='CPU'; r.use_sequencer=False; r.resolution_x,r.resolution_y=1080,1920; r.resolution_percentage=scale; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=.9; r.image_settings.file_format='PNG'; r.image_settings.color_depth='16'
t=bpy.data.node_groups.new('Lens','CompositorNodeTree'); t.interface.new_socket('Image',in_out='OUTPUT',socket_type='NodeSocketColor'); rl,gl,go=(t.nodes.new(k) for k in('CompositorNodeRLayers','CompositorNodeGlare','NodeGroupOutput')); rl.scene=sc
for k,v in(('Type','Bloom'),('Threshold',1.2),('Strength',.16),('Size',.35)): gl.inputs[k].default_value=v
t.links.new(rl.outputs['Image'],gl.inputs['Image']); t.links.new(gl.outputs['Image'],go.inputs[0]); sc.compositing_node_group=t
for m in bpy.data.materials:
    if m.name!='Screen' and not any(k in m.name for k in('ピンク','グリーン','アイ')): m.cycles.emission_sampling='NONE'          # only what really throws light is aimed at
cy.use_light_tree=False; cy.max_bounces=4
if 'CROP' in os.environ: r.use_border=r.use_crop_to_border=True; r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y=map(float,os.environ['CROP'].split(','))
for f in want: t=time.time(); TEX.image=IMG[int(f*10/24)%24]; sc.frame_set(TL(f)); r.filepath=f'{H}/{out}{f:04d}.png'; bpy.ops.render.render(write_still=True); print('TIME',f,round(time.time()-t,1),flush=True)
