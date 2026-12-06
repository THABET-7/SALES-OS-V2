# Builds launcher icons, Android 12 splash icon and loading-screen image from the two source images.
import sys, os, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter
SRC_ICON, SRC_SPLASH, RES, SP = sys.argv[1:5]

# ---- 1. separate logo (bars, arrow, wordmark) from the icon's navy tile ----
im = np.array(Image.open(SRC_ICON).convert('RGB')).astype(np.float32)
R, G, B = im[..., 0], im[..., 1], im[..., 2]
lum = 0.3*R + 0.59*G + 0.11*B
cand = ((G - 0.5*B) > -14) | (lum > 105) | ((B > 215) & (G > 85))
x0, y0, x1, y1 = 118, 112, 1146, 1110
cand[:y0+60] = False; cand[y1-60:] = False; cand[:, :x0+60] = False; cand[:, x1-60:] = False
cand[:600, :300] = False            # stray highlight in the top-left wave
cand = cand.astype(np.uint8)*255
n, lab, st, _ = cv2.connectedComponentsWithStats(cand)
keep = np.zeros_like(cand)
for i in range(1, n):
    if st[i, cv2.CC_STAT_AREA] > 400: keep[lab == i] = 255
mask = cv2.dilate(keep, np.ones((9, 9), np.uint8), iterations=2)
bg = cv2.inpaint(im.astype(np.uint8), mask, 25, cv2.INPAINT_TELEA).astype(np.float32)
bg = np.where(mask[..., None] > 0, cv2.GaussianBlur(bg, (0, 0), 6), bg)
d = np.sqrt(((im - bg)**2).sum(-1))
a = np.clip((d - 18)/(90 - 18), 0, 1)*(mask > 0)
a = cv2.GaussianBlur(a, (0, 0), 0.7)
F = np.clip(np.where(a[..., None] > 0.02, (im - (1 - a[..., None])*bg)/np.maximum(a[..., None], 0.02), 0), 0, 255)
logo = Image.fromarray(np.dstack([F, a*255]).astype(np.uint8))
ys, xs = np.where(a > 0.3)
bx0, by0, bx1, by1 = xs.min(), ys.min(), xs.max(), ys.max()
cx, cy = (bx0 + bx1)/2, (by0 + by1)/2
radius = np.sqrt(((xs - cx)**2 + (ys - cy)**2).max())
logo = logo.crop((int(cx - radius), int(cy - radius), int(cx + radius), int(cy + radius)))  # square, logo centred, fits its inscribed circle
print('logo bbox', bx0, by0, bx1, by1, 'radius', round(radius))

# ---- 2. clean navy background in the icon's style ----
def background(size):
    s = size
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32)/s
    r = np.sqrt((xx - 0.52)**2 + (yy - 0.55)**2)/0.75
    t = np.clip(r, 0, 1)**1.6
    c0 = np.array([2, 13, 56], np.float32); c1 = np.array([3, 52, 158], np.float32)
    img = c0*(1 - t[..., None]) + c1*t[..., None]
    # light wave across the top-left, like the original tile
    wave = ((xx*0.95 + (yy - 0.05)**2*1.6) < 0.42) & (yy < 0.62 - xx*0.55 + 0.25*np.sin(xx*3.1))
    wv = cv2.GaussianBlur(wave.astype(np.float32), (0, 0), s*0.004 + 0.5)
    img = img*(1 - 0.55*wv[..., None]) + np.array([4, 78, 205], np.float32)*0.55*wv[..., None]
    # second soft wave bottom-right
    w2 = ((1 - xx)*1.1 + (1 - yy)*0.9 < 0.55)
    w2 = cv2.GaussianBlur(w2.astype(np.float32), (0, 0), s*0.004 + 0.5)
    img = img*(1 - 0.35*w2[..., None]) + np.array([5, 60, 175], np.float32)*0.35*w2[..., None]
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert('RGBA')

def fg_layer(size, logo_radius_frac):
    """Transparent square with the logo centred; logo circle radius = frac*size."""
    L = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    d = int(round(2*logo_radius_frac*size))
    L.alpha_composite(logo.resize((d, d), Image.LANCZOS), ((size - d)//2, (size - d)//2))
    return L

def save(img, path):
    os.makedirs(os.path.dirname(path), exist_ok=True); img.save(path, optimize=True)

dens = {'mdpi': 1, 'hdpi': 1.5, 'xhdpi': 2, 'xxhdpi': 3, 'xxxhdpi': 4}
FR = 31/108   # logo inside the 33dp safe circle of a 108dp adaptive layer
for k, m in dens.items():
    s108 = int(108*m); s48 = int(48*m)
    bgL = background(s108); fgL = fg_layer(s108, FR)
    save(bgL.convert('RGB'), f'{RES}/mipmap-{k}/ic_launcher_background.png')
    save(fgL, f'{RES}/mipmap-{k}/ic_launcher_foreground.png')
    mono = Image.new('RGBA', fgL.size, (255, 255, 255, 0)); mono.putalpha(fgL.split()[3])
    save(mono, f'{RES}/mipmap-{k}/ic_launcher_monochrome.png')
    # legacy icons (Android 7.x): centre 72dp of the full composite
    comp = bgL.copy(); comp.alpha_composite(fgL)
    c = int(18*m); comp = comp.crop((c, c, s108 - c, s108 - c)).resize((s48*4, s48*4), Image.LANCZOS)
    big = s48*4; pad = int(big*0.04)
    sq = Image.new('L', (big, big), 0); ImageDraw.Draw(sq).rounded_rectangle((pad, pad, big - pad, big - pad), radius=int(big*0.2), fill=255)
    rd = Image.new('L', (big, big), 0); ImageDraw.Draw(rd).ellipse((pad, pad, big - pad, big - pad), fill=255)
    for name, msk in (('ic_launcher', sq), ('ic_launcher_round', rd)):
        o = comp.copy(); o.putalpha(msk); save(o.resize((s48, s48), Image.LANCZOS), f'{RES}/mipmap-{k}/{name}.png')

# Android 12+ system splash icon: 288dp canvas, logo inside the 192dp circle
save(fg_layer(1152, 86/288), f'{RES}/drawable-xxxhdpi/splash_icon.png')

# Play Store / preview icon 512px
p = background(512); p.alpha_composite(fg_layer(512, 0.40)); save(p.convert('RGB'), f'{SP}/playstore-icon-512.png')
pv = background(432); pv.alpha_composite(fg_layer(432, FR))
circ = Image.new('L', (432, 432), 0); ImageDraw.Draw(circ).ellipse((72-36, 72-36, 432-36, 432-36), fill=255)
pc = pv.crop((0, 0, 432, 432)); pc.putalpha(circ); save(pc, f'{SP}/preview-circle.png')

# ---- 3. loading screen ----
spl = Image.open(SRC_SPLASH).convert('RGB')
os.makedirs(f'{RES}/drawable-nodpi', exist_ok=True)
spl.save(f'{RES}/drawable-nodpi/splash_screen.jpg', quality=88, optimize=True, progressive=False)
arr = np.array(spl).astype(int)
print('splash top-row mean', arr[:20].reshape(-1, 3).mean(0).round(), 'bottom', arr[-20:].reshape(-1, 3).mean(0).round(), 'left-mid', arr[700:900, :15].reshape(-1, 3).mean(0).round())
