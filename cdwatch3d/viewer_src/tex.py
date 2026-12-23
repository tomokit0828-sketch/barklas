# ビューアに埋め込む画像を軽くする (textures/*.png → /tmp/cdw_tex/*.webp)
import glob, os; from PIL import Image
here = os.path.dirname(os.path.abspath(__file__)); os.makedirs('/tmp/cdw_tex', exist_ok=True)
for f in glob.glob(here+'/../textures/*.png'): n = os.path.basename(f)[:-4]; Image.open(f).convert('RGB').save(f'/tmp/cdw_tex/{n}.webp', quality=88 if n.endswith('_n') else 80, method=5)
