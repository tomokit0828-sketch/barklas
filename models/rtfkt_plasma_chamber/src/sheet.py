"""usage: sheet.py front.png section.png out.png  寸法・断面シート"""
import sys
from PIL import Image,ImageDraw,ImageFont
F=lambda s:ImageFont.truetype('/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf',s)
W,H=3200,1960; im=Image.new('RGB',(W,H),(20,20,28)); d=ImageDraw.Draw(im); a,b=(Image.open(p).convert('RGB').crop((0,30,1500,1470)) for p in sys.argv[1:3])
OX,OY=60,200; im.paste(a,(OX,OY)); im.paste(b,(1640,OY)); k=1500/3300; c=(150,235,255); v=(255,255,255)
X=lambda x:OX+750+x*k; Z=lambda z:OY+720-(z-1420)*k; Y=lambda y:1640+750+(y-400)*k
def arrow(p,q,t,off=(0,0)):
    d.line([p,q],fill=c,width=2)
    for e in (p,q): d.ellipse([e[0]-5,e[1]-5,e[0]+5,e[1]+5],fill=c)
    f=F(30); m=((p[0]+q[0])/2+off[0],(p[1]+q[1])/2+off[1]); w=d.textlength(t,f); d.rectangle([m[0]-w/2-8,m[1]-20,m[0]+w/2+8,m[1]+20],fill=(20,20,28)); d.text((m[0]-w/2,m[1]-16),t,font=f,fill=v)
def ext(p,q): d.line([p,q],fill=(90,140,160),width=1)
x=X(-1330); arrow((x,Z(0)),(x,Z(2822)),'2822'); ext((x,Z(2822)),(X(0),Z(2822))); x=X(-1120); arrow((x,Z(0)),(x,Z(1350)),'1350'); ext((x,Z(1350)),(X(-560),Z(1350)))
z=Z(-95); arrow((X(-764),z),(X(764),z),'φ1528 ベース'); z=Z(2010); arrow((X(-1022),z),(X(1022),z),'2044 (ポッド全幅)',(-330,0)); [ext((X(s*1022),z),(X(s*1022),Z(1800))) for s in (-1,1)]
z=Z(-95); arrow((Y(0),z),(Y(1350),z),'1350 旋回中心'); ext((Y(0),z),(Y(0),Z(30))); ext((Y(1350),z),(Y(1350),Z(30))); arrow((Y(-500),Z(1385)),(Y(500),Z(1385)),'容器内径 φ1000',(0,-70))
def lab(n,t,p,at):
    f=F(28); w=d.textlength(t,f); s=f'{n}'; d.line([p,at],fill=c,width=2); d.ellipse([p[0]-6,p[1]-6,p[0]+6,p[1]+6],fill=c); d.rounded_rectangle([at[0]-4,at[1]-22,at[0]+w+60,at[1]+22],8,fill=(59,0,144)); d.text((at[0]+6,at[1]-15),s,font=f,fill=(255,214,80)); d.text((at[0]+46,at[1]-15),t,font=f,fill=v)
L=1660
lab(1,'ICP放電管(石英)',(Y(-60),Z(2180)),(L,Z(2560))); lab(2,'保護ケージ兼 吊りフレーム',(Y(-262),Z(2300)),(L,Z(2700))); lab(3,'ECR源/観測窓 (六角放熱タイル)',(Y(-770),Z(1880)),(L,Z(2180)))
lab(4,'赤道フランジ+Oリング',(Y(-570),Z(1350)),(L,Z(1520))); lab(5,'手動直線導入機',(Y(-800),Z(980)),(L,Z(700))); lab(6,'ばね除振 ×5',(Y(-400),Z(200)),(L,Z(420)))
r=1640+960
lab(7,'試料ステージ',(Y(60),Z(1290)),(r-60,Z(1560))); lab(8,'ゲート弁+ターボ分子ポンプ',(Y(130),Z(560)),(r-40,Z(480))); lab(9,'ラングミュアプローブ',(Y(420),Z(1920)),(r-60,Z(2130))); lab(10,'昇降・旋回マスト(揚程350)',(Y(1350),Z(1500)),(r,Z(1700))); 
d.text((60,40),'RTFKT Industry  球形マルチポート プラズマチャンバ SPC-1000',font=F(54),fill=v); d.text((60,118),'正面図 / 中央縦断面図(赤=切断面)   単位 mm   放射ポート軸 = 正20面体の頂点方向 (仰角 ±26.565°, 72°ピッチ, 上下36°ずらし)',font=F(32),fill=(190,185,215))
d.text((60,H-190),'総質量 約2.34 t ／ 吊り上げ部 568 kg (WLL 750 kg) ／ 真空容器 SUS304L t8 ／ 赤道フランジ M16×30 ／ 除振 固有振動数 約2.2 Hz',font=F(38),fill=v)
d.text((60,H-120),'※概念設計レベルの机上検算値。製作には FEM・圧力容器規格適合・吊り具/電気安全の正式審査が必要。',font=F(30),fill=(255,190,120)); im.save(sys.argv[3])
