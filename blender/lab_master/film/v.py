import OpenImageIO as oi, numpy as np, sys
from PIL import Image
def rd(p): b=oi.ImageBuf(p); return b.get_pixels(oi.FLOAT)
if __name__=='__main__':
    a=[]
    for p in sys.argv[3:]: x=rd(p)[:,:,:3]*float(sys.argv[2]); a.append((np.clip(x/(1+x*.35),0,1)**(1/2.2)*255).astype('uint8'))
    Image.fromarray(np.concatenate(a,1)).save(sys.argv[1])
