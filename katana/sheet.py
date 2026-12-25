"""renders/*.png から一覧ポスターとサムネイルを作る: python3 sheet.py <描画フォルダ>"""
import sys, bpy, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from forms import FORMS
d = sys.argv[1]; ims = [Image.open(f'{d}/{i+1:02d}.png').convert('RGBA') for i in range(len(FORMS))]
def bloom(im):                           # 青い発光だけを滲ませる
    a = np.asarray(im).astype(float); k = np.clip((a[..., 2]-a[..., 0]-90)/90, 0, 1)*a[..., 3]/255
    g = sum(np.asarray(Image.fromarray((k*255).astype('uint8')).filter(ImageFilter.GaussianBlur(r))).astype(float)/255*w for r, w in ((3, .5), (10, .9)))[..., None]
    al = a[..., 3:]/255; oa = al+(1-al)*np.clip(g, 0, 1)*.8; c = np.array([20, 110, 255.])
    rgb = (a[..., :3]*al+c*(1-al)*np.clip(g, 0, 1)*.8)/np.maximum(oa, 1e-4)+c*g*al*.55
    return Image.fromarray(np.concatenate([np.clip(rgb, 0, 255), oa*255], -1).astype('uint8'))
ims = [bloom(i) for i in ims]
t = Image.new('RGBA', (1600, 1200), (0, 0, 0, 0))
P = Image.new('RGB', (4000, 3600), (30, 36, 46)); D = ImageDraw.Draw(P)
F_ = ImageFont.truetype('/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf', 30)
for n, im in enumerate(ims):
    s = im.resize((150, 200), Image.LANCZOS); t.paste(s, (n % 10*160+5, n//10*200-0), s)
    s = im.resize((390, 520), Image.LANCZOS); P.paste(s, (n % 10*400+5, n//10*600+15), s)
    D.text((n % 10*400+200, n//10*600+565), f'{n+1} {FORMS[n].name}', font=F_, fill=(232, 240, 250), anchor='mm')
t.save('thumbs.webp', quality=82); P.save('katana_50.jpg', quality=88)
