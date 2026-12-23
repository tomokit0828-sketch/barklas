# build_cdwatch.py から読み込まれる: 質感用の画像 (つなぎ目なし) とスタジオの映り込みを作る
from scipy.ndimage import gaussian_filter as gf
def _norm(H, k): gx, gy = np.roll(H, -1, 1)-np.roll(H, 1, 1), np.roll(H, -1, 0)-np.roll(H, 1, 0); n = np.dstack([-gx*k, gy*k, np.ones_like(H)]); return n/np.linalg.norm(n, axis=2, keepdims=True)
def _u(a): a = a-a.min(); return a/a.max()
def save_nr(name, H, k, R): Image.fromarray((_norm(H, k)*127.5+127.5).astype('uint8')).save(P_(f'textures/{name}_n.png')); r8 = np.clip(R*255, 0, 255).astype('uint8'); Image.fromarray(np.dstack([np.full_like(r8, 255), r8, np.full_like(r8, 255)])).save(P_(f'textures/{name}_r.png'))
def surface_textures(n=512):
    g = np.random.default_rng(9); W = lambda s: _u(gf(g.standard_normal((n, n)), s, mode='wrap'))
    # 磨いたクロム: 拭き跡のむらと、ごく細い擦り傷
    im = Image.new('L', (n*3, n*3)); D = ImageDraw.Draw(im)
    for _ in range(190):
        x, y = g.uniform(0, n, 2); a = g.normal(.5, .7); L = g.exponential(38)+8; c = int(g.uniform(30, 150))
        for ox in range(3):
            for oy in range(3): D.line([(x+ox*n, y+oy*n), (x+ox*n+L*math.cos(a), y+oy*n+L*math.sin(a))], c, 1)
    sc = gf(np.asarray(im, float)[n:2*n, n:2*n]/255, .5, mode='wrap'); sm = W((14, 40))*.6+W(6)*.4; save_nr('polish', -sc, .22, .05+.10*np.clip(sm-.42, 0, 1)**1.2*1.6+.13*sc)
    # ヘアライン: 横方向に長い筋
    b = _u(gf(g.standard_normal((n, n)), (.45, 60), mode='wrap'))*.6+_u(gf(g.standard_normal((n, n)), (1.1, 140), mode='wrap'))*.4; save_nr('brushed', b, 1.5, .24+.20*b+.05*W(30))
    # 旋盤目: 円板を真上から見た同心円の溝 (中心 = 画像の中央)
    m = 1024; yy, xx = np.mgrid[0:m, 0:m]-(m-1)/2; rr = np.hypot(xx, yy); pr = _u(gf(g.standard_normal(m), 1.1))*.7+_u(gf(g.standard_normal(m), 4))*.3; t = np.interp(rr, np.arange(m), pr); an = _u(gf(g.standard_normal((m//4, m//4)), 9, mode='wrap')).repeat(4, 0).repeat(4, 1); save_nr('turned', t, 1.5, .24+.13*t+.05*an)
    # 樹脂のシボ
    p = W(1.5)*.7+W(3)*.3; save_nr('grain', p, 2.6, .40+.16*p+.05*W(40))
def pcb_texture(k=22):           # 基板: 銅の配線・穴・白い印刷。x -22〜22, y -27〜27 mm を真上から
    w, h = 44*k, 54*k; im = Image.new('RGB', (w, h), (22, 88, 50)); D = ImageDraw.Draw(im); g = np.random.default_rng(21)
    for _ in range(330):
        x, y = g.integers(0, 88)*k/2, g.integers(0, 108)*k/2; c = (48, 128, 74); wd = int(k*g.choice([.16, .16, .24, .4])); P = [(x, y)]
        for _ in range(g.integers(2, 5)): a = g.integers(0, 8)*pi/4; L = g.integers(1, 7)*k/2; P.append((P[-1][0]+L*math.cos(a), P[-1][1]+L*math.sin(a)))
        D.line(P, c, wd, joint='curve')
        for q in (P[0], P[-1]): r = k*.27; D.ellipse([q[0]-r, q[1]-r, q[0]+r, q[1]+r], (206, 186, 120)); r *= .45; D.ellipse([q[0]-r, q[1]-r, q[0]+r, q[1]+r], (18, 30, 22))
    for _ in range(90): x, y = g.uniform(0, w), g.uniform(0, h); s = k*g.uniform(.5, 1.3); D.rectangle([x, y, x+s, y+s*.55], outline=(206, 224, 208), width=2)
    im.filter(ImageFilter.GaussianBlur(.6)).save(P_('textures/pcb.png'))
def lcd_texture(w=768, h=440):
    y, x = np.mgrid[0:h, 0:w]; e = np.minimum(np.minimum(x, w-x)/60, np.minimum(y, h-y)/60); v = np.clip(e, 0, 1); im = np.array([126, 166, 134.])*(.80+.20*v[..., None])*(1.04-.10*(y/h))[..., None]
    gr = ((x % 6 < 1) | (y % 6 < 1)); im *= (1-.055*gr)[..., None]; Image.fromarray(np.clip(im, 0, 255).astype('uint8')).save(P_('textures/lcd.png'))
STREAK = [((-.31, .51, -.80), (.35, .80, .37)), ((.4, -.43, -.81), (.8, .1, .34)), (PLATE, (.55, .75, .2))]
def studio_env(n=256):           # 全方位の映り込み (上が +Z)。白い大きな面光源と黒い地平線で、金属の重さを出す
    y, x = np.mgrid[0:n, 0:2*n]; th = (y+.5)/n*pi; ph = ((x+.5)/(2*n)-.5)*2*pi; d = np.dstack([np.sin(th)*np.cos(ph), np.sin(th)*np.sin(ph), np.cos(th)]); z = d[..., 2]
    L = np.interp(z, [-1, -.55, -.2, -.04, .0, .10, .16, .4, .75, 1], [.34, .22, .10, .03, .015, .02, .20, .42, .60, .66])
    def box(c, up, w, h, I, soft=.05, grad=0.):
        nonlocal L
        c = np.array(c, float); c /= np.linalg.norm(c); r = np.cross(up, c); r /= np.linalg.norm(r); u = np.cross(c, r); f = d@c; a = d@r/np.maximum(f, 1e-3); b = d@u/np.maximum(f, 1e-3); s = lambda q, e: 1/(1+np.exp(-np.clip((e-np.abs(q))/soft*4, -40, 40))); m = s(a, w)*s(b, h)*(f > .05); L = L*(1-m)+m*I*(1+grad*np.clip(b/h, -1, 1))
    Z = (0, 0, 1); box((.45, .55, .72), Z, .34, .42, .60, .05, .62); box((.42, -.86, .30), Z, .62, .15, 2.5, .03); box((-.84, .44, .32), Z, .50, .13, 2.6, .03); box((-.85, .50, .02), Z, .7, .05, .55, .02); box((-.38, .5, -.78), (0, 1, 0), .30, .6, .5, .05); box((-.6, -.6, .55), Z, .22, .55, 1.7, .04); box((.9, .1, .3), Z, .12, .5, 1.9, .03); box((.12, .75, .5), Z, .05, .5, .06, .02); box((.05, -.3, .95), (0, 1, 0), .5, .10, 1.5, .04)
    for c0, ax in STREAK:       # 平らな面にも斜めの光の筋が映るように、反射する方向に細い照明を並べる
        c0 = np.array(c0, float); c0 /= np.linalg.norm(c0); q = (d-c0)@np.array(ax, float); m = np.exp(-(np.linalg.norm(d-c0, axis=2)/.34)**4); s = np.zeros_like(q)
        for o_, w_, I in ((-.17, .035, 1.5), (-.02, .050, 2.1), (.062, .012, 1.6), (.16, .04, 1.2)): s += I/(1+np.exp(-np.clip((w_-np.abs(q-o_))/.006, -40, 40)))
        L = L*(1-m)+m*(.17+.10*np.clip(q/.2, -1, 1)+s)
    c = L[..., None]*np.array([.955, .985, 1.06])
    Image.fromarray(np.clip(np.sqrt(c/4)*255, 0, 255).astype('uint8')).save(P_('textures/env.png')); return c      # 明るさは (画素/255)^2 x 4
