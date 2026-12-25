"""renders/*.png から一覧ポスターとサムネイルを作る: python3 sheet.py <描画フォルダ>"""
import sys, bpy
from PIL import Image, ImageDraw, ImageFont
from forms import FORMS
d = sys.argv[1]; ims = [Image.open(f'{d}/{i+1:02d}.png').convert('RGBA') for i in range(50)]
t = Image.new('RGBA', (1600, 1000), (0, 0, 0, 0))
P = Image.new('RGB', (4000, 3000), (192, 49, 31)); D = ImageDraw.Draw(P)
F_ = ImageFont.truetype('/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf', 30)
for n, im in enumerate(ims):
    s = im.resize((150, 200), Image.LANCZOS); t.paste(s, (n % 10*160+5, n//10*200-0), s)
    s = im.resize((390, 520), Image.LANCZOS); P.paste(s, (n % 10*400+5, n//10*600+15), s)
    D.text((n % 10*400+200, n//10*600+565), f'{n+1} {FORMS[n].name}', font=F_, fill=(255, 241, 234), anchor='mm')
t.save('thumbs.webp', quality=82); P.save('katana_50.jpg', quality=88)
