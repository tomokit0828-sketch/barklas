"""ロゴ画像 -> 輪郭ポリゴン(logo.json, 幅=1.0, 中心原点, Y上) / usage: trace_logo.py image.jpg"""
import sys, json, numpy as np
from PIL import Image
from skimage import measure
from shapely.geometry import Polygon
im=Image.open(sys.argv[1]).convert('RGB'); bg=im.getpixel((5,5))
a=np.asarray(im.convert('L').resize((im.width*3,im.height*3),Image.LANCZOS),float)/255
a=np.pad(a,2,constant_values=a[3,3])
lv=(a.min()+a.max())/2
P=[Polygon(c[:,::-1]).buffer(0) for c in measure.find_contours(a,lv) if len(c)>20]
P=[p.simplify(0.7) for p in P if p.area>60]; P.sort(key=lambda p:-p.area)
out=[]
for p in P:
    for o in out:
        if o[0].contains(p.representative_point()): o[1].append(p); break
    else: out.append((p,[]))
b=np.array([o[0].bounds for o in out]); x0,y0,x1,y1=b[:,0].min(),b[:,1].min(),b[:,2].max(),b[:,3].max()
f=lambda p:[[round((x-(x0+x1)/2)/(x1-x0),5),round(-(y-(y0+y1)/2)/(x1-x0),5)] for x,y in list(p.exterior.coords)[:-1]]
json.dump(dict(color='#%02x%02x%02x'%bg,aspect=(y1-y0)/(x1-x0),shapes=[dict(outer=f(o),holes=[f(h) for h in hs]) for o,hs in out]),open('logo.json','w'))
print('#%02x%02x%02x'%bg,(y1-y0)/(x1-x0),[(len(o.exterior.coords),len(h)) for o,h in out])
