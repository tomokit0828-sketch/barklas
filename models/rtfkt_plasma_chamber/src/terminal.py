"""ラボ共通の端末: 半透明の一体型ブラウン管機 (1998年頃の形)。中のシールド板と管球が殻ごしに見える。ロゴは RTFKT Industry。
底の中心=原点、正面=-Y、単位 mm。幅386 奥行447 高さ約400"""
import numpy as np
from hydra import *
def tmats():
    if 'tm_vio' in MATS: return
    import gear; gear.gmats(); mat('tm_vio','#a6a9dc',0,.16,'none',trans=.88,ior=1.06,coat=.6); mat('tm_wht','#e6e4f2',0,.24,'none',trans=.30,ior=1.10,coat=.6); mat('tm_ice','#dcdcee',0,.10,'none',trans=.75,ior=1.10,coat=.5); mat('tm_crt','#07070d',0,.06,'none',coat=1); mat('tm_in','#4a4b52',.7,.45,'none'); mat('tm_key','#17171c',0,.42,'none'); mat('tm_on','#a99bff',0,.4,'none',emit=2.2)
    nt=MATS['tm_wht'][0].node_tree; b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'); N=nt.nodes.new; L=nt.links.new; g=N('ShaderNodeNewGeometry'); x=N('ShaderNodeSeparateXYZ'); m=N('ShaderNodeMath'); m.operation='MULTIPLY'; m.inputs[1].default_value=2*math.pi/.0034; s=N('ShaderNodeMath'); s.operation='SINE'; u=N('ShaderNodeBump'); u.inputs['Strength'].default_value=.22; u.inputs['Distance'].default_value=.0005; L(g.outputs['Position'],x.inputs[0]); L(x.outputs[2],m.inputs[0]); L(m.outputs[0],s.inputs[0]); L(s.outputs[0],u.inputs['Height']); L(u.outputs[0],b.inputs['Normal'])      # 前面の細い横縞
def shellpt(s,a):
    """殻の断面: s=0 前縁 → 1 背面、a=角度(0=右, 90=上)"""
    e=max(0,(s-.10)/.90); q=math.sqrt(max(0,1-e**2.7)); w=193*(.30+.70*q)*(1 if s<.98 else 1-(s-.98)*22); top=402-150*e**2.3; bot=22+96*e**1.9; zc=(top+bot)/2; h=(top-bot)/2*(1 if s<.98 else 1-(s-.98)*22); n=5.2-2.7*min(1,e*1.25); c,d=math.cos(a),math.sin(a); r=(abs(c)**n+abs(d)**n)**(-1/n); return Vector((w*c*r,-205+435*s,zc+h*d*r))
def unit(p,M,mode='text',sc=1,seed=0):
    tmats(); Q0=M@Matrix.Scale(sc,4)@T(0,-150,0)@R(-6,'X')@T(0,150,4); Q=Q0; na,ns=120,44; ss_=np.linspace(0,1,ns+1); V=[[Q@shellpt(s,2*math.pi*k/na) for k in range(na)] for s in ss_]; G={'tm_wht':[],'tm_vio':[]}
    for i in range(ns):
        for k in range(na):
            a=360*(k+.5)/na; vio=i>=5 and ((-24<((a+180)%360-180)<67) or 113<a<204); G['tm_vio' if vio else 'tm_wht'].append((i,k))
    for m,F in G.items():
        ids={}; v=[]; f=[]
        for i,k in F:
            t=[]
            for q in((i,k),(i,(k+1)%na),(i+1,(k+1)%na),(i+1,k)):
                if q not in ids: ids[q]=len(v); v.append(V[q[0]][q[1]])
                t.append(ids[q])
            f.append(tuple(reversed(t)))
        p.add((v,f),m)
    v=V[-1]; p.add((list(v),[tuple(range(na))]),'tm_wht')
    # 前面: 浅くくぼむ枠と、丸みのあるブラウン管
    out=Polygon([(q.x,q.z) for q in(shellpt(0,2*math.pi*k/na) for k in range(na))]); scr=rnd(sbox(-148,128,148,352),16); dome=lambda u,z:7*(1-(u/200)**2)*(1-((z-215)/210)**2)
    f3=lambda y0:(lambda u,z,h:Q@Vector((u,y0-dome(u,z)-h,z))); p.add(plate(out.difference(rnd(scr.buffer(9),20)),f3(-205),2,-6,1.5,16),'tm_wht'); p.add(plate(rnd(scr.buffer(9.5),20).difference(scr),lambda u,z,h:Q@Vector((u,-205-dome(u,z)+(14-h)*max(0,1-scr.distance(Point(u,z))/9.5),z)),0,-8,0,6),'tm_ice')
    glass=lambda u,z,h:Q@Vector((u,-192-9*(1-(u/170)**2-((z-240)/170)**2)-h,z)); p.add(plate(scr.buffer(3),glass,0,-5,0,14),'tm_crt'); on=lambda P,h=2.2:p.add(plate(P,lambda u,z,k:glass(u,z,k),h,0,0,9),'tm_on'); ln=lambda P,r=1.1:p.add(sweep([glass(u,z,1) for u,z in P],r*sc,5),'tm_on'); wr=lambda s,h,x,z:text(p,s,h,'tm_on',mp=lambda u,q,k:glass(x+u,z+q,k)); r=np.random.default_rng(seed)
    if mode=='curve': ln([(-120,325),(-120,155),(122,155)]); ln([(-120+240*i/40,157+(1.6*i if i<28 else 45+(i-28)**2*.78)) for i in range(41)],1.7); [ln([(-124,155+i*28),(-116,155+i*28)]) for i in range(1,6)]; wr('LENGTH M',13,-62,338)
    elif mode=='wave': wr('TENSION N',13,-68,336); [ln([(-126+i*3,z+a*math.sin(i*.21+z)*math.exp(-((i-42-z*.1)/22)**2)+a*.12*math.sin(i*1.3)) for i in range(85)],1.2) for z,a in((290,26),(225,18),(165,12))]
    elif mode=='map': wr('CHAMBER',13,-76,336); [ln([(R0*math.cos(t),238+R0*.86*math.sin(t)) for t in np.linspace(0,2*math.pi,60)],1) for R0 in(84,62,40,18)]; [ln([(18*math.cos(t),238+15*math.sin(t)),(84*math.cos(t),238+72*math.sin(t))],.7) for t in np.linspace(0,2*math.pi,13)[:-1]]
    else: [on(sbox(-126,322-i*15,-126+r.uniform(50,235),326-i*15)) for i in range(12)]; on(sbox(-126,137,-116,147))
    # 下の操作部: 引き出し式の円盤トレイ・音の出る楕円・電源
    fr_=f3(-206.5); tr=rnd(sbox(-88,58,74,82),5); p.add(plate(tr.difference(tr.buffer(-1.3)),fr_,1.4,0,0,8),'tm_in'); p.add(plate(rnd(sbox(-84,86,-10,88),1),fr_,1,0,0,8),'tm_in'); p.add(plate(affinity.scale(Point(-8,62).buffer(5),2.2,.55),fr_,2,0,.4,4),'tm_vio')
    for x,w_ in((-150,15),(128,38)):
        e=affinity.scale(Point(x,66).buffer(1,32),w_,22); p.add(plate(e.buffer(2.5),fr_,1.6,0,.8,6),'tm_ice'); p.add(plate(e,fr_,2.4,0,.6,6),'tm_vio'); [p.add(plate(Point(x+i*5.5,66+j*5.5).buffer(1.3,4),fr_,3,0,0,0),'tm_key') for i in range(-7,8) for j in range(-4,5) if e.buffer(-3).contains(Point(x+i*5.5,66+j*5.5)) and not(x>0 and abs(i)<2)]
    [p.add(plate(Point(128,z).buffer(5),fr_,3.4,0,.4,0),'tm_key') for z in(74,58)]; p.add(plate(Point(82,54).buffer(8.5),fr_,2,0,.8,0),'tm_ice'); p.add(plate(Point(82,54).buffer(4).difference(Point(82,54).buffer(2.8)),fr_,2.6,0,0,0),'tm_on'); logo(p,46,'logo_p',lambda u,z,h:f3(-207.8)(u,104+z*.8,h*.3),0,1)
    # 中身: シールド板・管球の漏斗・基板
    p.add(box(230,190,120,8),'tm_in',Q@T(0,-10,110)); p.add(loft([(0,rr(290,216,20)),(70,rr(250,180,30)),(170,rr(96,90,40)),(250,rr(40,40,19)),(300,rr(36,36,17))]),'tm_in',Q@T(0,-178,238)@R(-90,'X')); p.add(torus(62,15,0,40,12),'bolt',Q@T(0,-30,238)@U_); [p.add(box(120,2.5,90,0),'st_g',Q@T(0,70+i*14,200)) for i in range(2)]; p.add(sweep(smooth([Q@Vector(q) for q in((70,-20,300),(110,40,270),(90,90,180),(40,60,160))],8),5,8),'p_red')
    for s in(-1,1):                                                         # 側面の丸い差込口、背の把手、通気の溝
        a=math.radians(-35) if s>0 else math.radians(215); q=shellpt(.62,a); p.add(rev([(0,-4),(21,-4),(23,0),(21,3.5),(0,4.5)],36,.5),'tm_vio',Q@T(*q)@R(90*s,'Y')@R(-14*1,'X'))
    pts=[shellpt(s,math.pi/2) for s in np.linspace(.50,.76,9)]; [p.add(sweep([Q@(q+Vector((x,0,1.2))) for q in pts],1.6,6),'tm_in') for x in range(-52,53,8)]; hd=[shellpt(s,math.radians(a))+Vector((0,0,3)) for s,a in((.30,118),(.33,100),(.34,90),(.33,80),(.30,62))]; p.add(sweep(smooth([Q@q for q in hd],8),7,12),'tm_ice')
    p.add(plate(rnd(sbox(-105,-118,105,-4),16),lambda u,v,h:M@Matrix.Scale(sc,4)@Vector((u,v-92,2+h+max(0,(-60-v)*.0))),9,0,2,18),'tm_vio'); [p.add(box(26,60,22,4),'tm_ice',M@Matrix.Scale(sc,4)@T(x,60,12)) for x in(-90,90)]
U_=R(90,'X')
def keyboard(p,M,mouse=1):
    """半透明の土台に黒いキー、円い一つボタンの入力器"""
    tmats(); Q=M@R(4,'X'); p.add(loft([(0,rr(392,152,20)),(3,rr(398,158,23)),(13,rr(398,158,23)),(19,rr(384,144,18))]),'tm_vio',Q); p.add(box(366,124,4,2),'tm_in',Q@T(0,0,15)); 
    for j in range(5):
        x=-178; L=[(19,)*14+(38,),(30,)+(19,)*12+(28,),(36,)+(19,)*11+(42,),(46,)+(19,)*10+(50,),(26,24,30,130,30,24,22)][j]
        for w in L: w*=.86; p.add(loft([(17,rr(w-1.6,17.4,2.5)),(24,rr(w-4.2,14.4,2.5))]),'tm_key',Q@T(x+w/2,46-j*20,0)); x+=w+.6
        [p.add(loft([(17,rr(17.4,17.4,2.5)),(24,rr(14.4,14.4,2.5))]),'tm_key',Q@T(112+i*19.5,46-j*20,0)) for i in range(4)]
    if mouse:
        J=M@T(258,-6,0); p.add(rev([(0,0),(34,0),(39,5),(39,12),(33,21),(18,26),(0,27)],56,.6),'tm_ice',J); p.add(rev([(0,6),(28,6),(28,14),(18,19),(0,20)],40,.4),'tm_vio',J); p.add(plate(rnd(sbox(-20,6,20,30),6),lambda u,v,h:J@Vector((u,v,26.2-(u*u+v*v)*.0066+h)),.8,0,.3,6),'tm_wht'); p.add(sweep(smooth([J@Vector(q) for q in((0,38,8),(4,70,3),(-30,96,3),(-90,92,3))],8),2,8),'tm_ice'); p.add(sweep(smooth([Q@Vector(q) for q in((60,76,8),(70,110,4),(50,150,3),(60,190,3))],8),2.4,8),'tm_ice')
if __name__=='__main__':
    import sys,gear
    def b(c): gear.gmats(); p=Part('a',c); unit(p,I_:=Matrix()); keyboard(p,T(0,-330,0)); unit(p,T(620,80,0)@R(-140),'curve'); unit(p,T(-560,60,0)@R(-32),'map'); p.done()
    gear.studio(b,sys.argv)
