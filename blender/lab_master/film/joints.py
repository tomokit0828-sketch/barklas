import bpy,sys,json; sys.path.insert(0,'.'); import rub,sparks,shots
bpy.ops.wm.open_mainfile(filepath='../lm/scene.blend'); sc=bpy.context.scene; arm=next(o for o in bpy.data.objects if o.type=='ARMATURE')
for t in arm.animation_data.nla_tracks: t.mute=t.name!='Stow'
for o in list(bpy.data.objects):
    if o.type=='MESH': bpy.data.objects.remove(o)
rub.free(arm); out={}; H=lambda b:list(arm.matrix_world@b)
for f in range(204,288):
    sc.frame_set(1+int((f-204)*30/24)%240); rub.pose(arm,sparks.lift(f),sparks.slide(f)); q={}
    for p in 'lr':
        for n in('Index','Mid','Ring','Pinky','Thumb'):
            for i in '123': q[p+n+i]=H(arm.pose.bones[p+n+i].head)
            q[p+n+'T']=H(arm.pose.bones[p+n+'3'].tail)
    M,l,s,foc=shots.cam(f); out[f]=dict(j=q,cam=[list(r) for r in M],lens=l,stop=s,foc=foc)
json.dump(out,open('joints.json','w')); print('OK',len(out))
