"""Build the ACRG review video. Source clips carry the spoken words; analysis segments carry captions."""
import json, os, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC_V = os.path.join(ROOT, 'dl', 'main.mp4')
SRC_A = os.path.join(ROOT, 'dl', 'main_audio.m4a')
LOGO = '/home/alan/Pictures/ac_logo.png'
OUT = os.path.join(HERE, 'parts'); os.makedirs(OUT, exist_ok=True)
FINAL = os.path.join(HERE, 'ACRG Review - Proposed Globular Evidence by Jack Gordon v11.mp4')
FPS, BG = 30, '0x0d1117'
ENC = ['-c:v', 'libx264', '-crf', '18', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-r', str(FPS), '-g', '60',
       '-c:a', 'aac', '-b:a', '160k', '-ar', '48000', '-ac', '2']
SILENCE = ['-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo']
TITLE = "Jack Gordon (youtube.com/@JackGordon), \"I Sent a Flat Earther's Camera to Space\""
WM = 'ACRG Review'      # mark on every scene that is ours
WORDS = json.load(open(os.path.join(HERE, 'words.json')))
FIX = {'bull.': 'bowl.', 'J.': '', '[music]': '', 'uh': ''}     # ASR spelling fixes only

HEAD = """[Script Info]
PlayResX: 1920
PlayResY: 1080
WrapStyle: 0
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Words,DejaVu Sans,46,&H00FFFFFF,&H00FFFFFF,&H00000000,&HB0000000,0,0,0,0,100,100,0,0,3,14,0,2,120,120,70,1
Style: Tag,DejaVu Sans,30,&H00FFFFFF,&H00FFFFFF,&H00000000,&H802020C0,1,0,0,0,100,100,1,0,3,10,0,7,30,30,30,1
Style: TagC,DejaVu Sans,30,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80905010,1,0,0,0,100,100,1,0,3,10,0,7,30,30,30,1
Style: Lab,DejaVu Sans,30,&H00FFFFFF,&H00FFFFFF,&H00000000,&HA0000000,1,0,0,0,100,100,0,0,3,8,0,7,0,0,0,1
Style: Cap,DejaVu Sans,40,&H00FFFFFF,&H00FFFFFF,&H00000000,&HC0101010,0,0,0,0,100,100,0,0,3,16,0,2,140,140,50,1
Style: Src,DejaVu Sans,24,&H00B0B0B0,&H00FFFFFF,&H00000000,&H00000000,0,1,0,0,100,100,0,0,1,0,0,2,160,160,60,1
Style: Card,DejaVu Sans,58,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,0,0,5,160,160,0,1
Style: Card2,DejaVu Sans,40,&H00D8D8D8,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,200,200,0,1
Style: Chap,DejaVu Sans,84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,0,0,2,100,100,110,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


FADE = True      # False in the narrated build: scenes crossfade instead of dipping to black


def fd(T, d=0.4):
    return f",fade=t=in:st=0:d={d},fade=t=out:st={T - d}:d={d}" if FADE else ''


def pp(path):
    """Forward-then-reverse copy of a short clip, so it can loop without a jump."""
    o = os.path.join(OUT, 'pp_' + os.path.basename(path))
    if not os.path.exists(o):
        run('-i', path, '-filter_complex', '[0:v]split[a][b];[b]reverse[r];[a][r]concat=n=2:v=1', '-an', '-c:v', 'libx264', '-crf', '16', '-pix_fmt', 'yuv420p', o)
    return o


def ts(s):
    cs = round(s * 100); return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def ev(a, b, style, text):
    return f"Dialogue: 0,{ts(a)},{ts(b)},{style},,0,0,0,,{text}\n"


def run(*a):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *a], check=True)


def ass(name, text):
    p = os.path.join(OUT, name + '.ass'); open(p, 'w').write(HEAD + text); return p


def part(name):
    return os.path.join(OUT, name + '.mp4')


def spoken(a, b):
    """Caption chunks of the source words inside [a, b): up to 9 words or 3.2 s each."""
    ws = []
    for t, w in WORDS:
        if a - 0.05 <= t < b:
            w = FIX.get(w.replace('>> ', '').strip(), w.replace('>> ', '').strip())
            if w:
                ws.append((t - a, w))
    out, cur = [], []
    for t, w in ws:
        if cur and (len(cur) >= 9 or t - cur[0][0] > 3.2):
            out.append(cur); cur = []
        cur.append((t, w))
    if cur:
        out.append(cur)
    return [(g[0][0], out[i + 1][0][0] if i + 1 < len(out) else b - a, ' '.join(w for _, w in g)) for i, g in enumerate(out)]


def src_clip(name, a, b):
    text = ''.join(ev(s, e, 'Words', x) for s, e, x in spoken(a, b))
    text += ev(0, b - a, 'Tag', f"{TITLE}, {int(a) // 60}:{int(a) % 60:02d}")
    run('-ss', str(a), '-t', str(b - a), '-i', SRC_V, '-ss', str(a), '-t', str(b - a), '-i', SRC_A,
        '-filter_complex', f"[0:v]scale=1920:1080,setsar=1,fps={FPS},ass={ass(name, text)}[v]",
        '-map', '[v]', '-map', '1:a', '-t', str(b - a), *ENC, part(name))


def logo_card(name, T, title=''):
    text = ev(0, T, 'Chap', title) if title else ''
    y = 150 if title else 225
    run('-f', 'lavfi', '-i', f'color=c=black:s=1920x1080:r={FPS}:d={T}', *SILENCE, '-i', LOGO,
        '-filter_complex', f"[2:v]scale=630:-1[lg];[0:v][lg]overlay=(W-w)/2:{y},ass={ass(name, text)},"
                           f"fade=t=in:st=0:d=0.4,fade=t=out:st={T - 0.4}:d=0.4[v]",
        '-map', '[v]', '-map', '1:a', '-t', str(T), *ENC, part(name))


def card(name, T, lines):
    text = ''.join(ev(0, T, st, x) for st, x in lines)
    run('-f', 'lavfi', '-i', f'color=c={BG}:s=1920x1080:r={FPS}:d={T}', *SILENCE,
        '-vf', f"ass={ass(name, text)}", '-t', str(T), *ENC, part(name))


def still(name, png, caps, tag=WM + ': analysis'):
    T = caps[-1][1]
    text = ''.join(ev(a, b, 'Cap', x) for a, b, x in caps if x) + ev(0, T, 'TagC', tag)
    run('-loop', '1', '-framerate', str(FPS), '-i', os.path.join(ROOT, 'site', 'img', png), *SILENCE,
        '-vf', f"scale=w=1840:h=760:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:90+(760-ih)/2:color={BG},"
               f"setsar=1,ass={ass(name, text)}", '-t', str(T), *ENC, part(name))


def wipe(name, seg, caps):
    """Moving split: left of the line is the upload, right is the corrected frame."""
    T = caps[-1][1]
    p = f"W*(0.5+0.36*sin(2*PI*T/{T / max(1, round(T / 9))}))"
    text = ''.join(ev(a, b, 'Cap', x) for a, b, x in caps if x) + ev(0, T, 'TagC', WM + ': analysis')
    text += ev(0, T, 'Lab', '{\\an7\\pos(40,110)}As uploaded') + ev(0, T, 'Lab', '{\\an9\\pos(1880,110)}Lens corrected')
    run('-stream_loop', '-1', '-i', pp(os.path.join(ROOT, 'seg', seg + '.mp4')),
        '-stream_loop', '-1', '-i', pp(os.path.join(ROOT, 'site', 'clips', seg + '_corrected.mp4')), *SILENCE,
        '-filter_complex', f"[0:v]fps={FPS},format=gbrp[a];[1:v]fps={FPS},format=gbrp[b];"
                           f"[a][b]blend=all_expr='if(lt(abs(X-{p}),2),255,if(gt(X,{p}),B,A))',format=yuv420p,setsar=1,ass={ass(name, text)}[v]",
        '-map', '[v]', '-map', '2:a', '-t', str(T), *ENC, part(name))


def pair(name, left, right, caps):
    T = caps[-1][1]
    text = ''.join(ev(a, b, 'Cap', x) for a, b, x in caps if x) + ev(0, T, 'TagC', '{\\an9\\pos(1900,14)}' + WM + ': analysis')
    for x, cam in ((20, 'A'), (976, 'B')):
        text += ev(0, T, 'Lab', f'{{\\an7\\pos({x},14)}}Camera {cam}, as uploaded') + ev(0, T, 'Lab', f'{{\\an7\\pos({x},555)}}Camera {cam}, lens corrected')
    u = lambda s: os.path.join(ROOT, 'seg', s + '.mp4')
    c = lambda s: os.path.join(ROOT, 'site', 'clips', s + '_corrected.mp4')
    sc = ''.join(f"[{i}:v]fps={FPS},scale=944:531[p{i}];" for i in range(4))
    run(*[y for f in (u(left), u(right), c(left), c(right)) for y in ('-stream_loop', '-1', '-i', pp(f))], *SILENCE,
        '-filter_complex', sc + f"color=c={BG}:s=1920x1080:r={FPS}[bg];[bg][p0]overlay=10:4[x0];[x0][p1]overlay=966:4[x1];"
                           f"[x1][p2]overlay=10:545[x2];[x2][p3]overlay=966:545:shortest=1,setsar=1,ass={ass(name, text)}[v]",
        '-map', '[v]', '-map', '4:a', '-t', str(T), *ENC, part(name))


BF = "Bohren, C. F., & Fraser, A. B. (1986). At what altitude does the horizon cease to be visible? American Journal of Physics, 54(3), 222-227."
GAUSS = "Gauss, C. F. (1902). General investigations of curved surfaces of 1827 and 1825 (J. C. Morehead & A. M. Hiltebeitel, Trans.). Princeton University Library."
SHOTS = '/home/alan/claude/gauss_egregium/project_sources/shots'
BFP = os.path.join(HERE, 'src_pages', '')     # pages of the paper rendered at 250 dpi
SUPPORT = '/home/alan/claude/gauss_egregium/videos/montage/cards/support.png'     # ACRG Ko-fi outro card
FOUR_PEAKS = '/home/alan/claude/gauss_egregium/videos/jonction_1879/Four Peaks Across the Sea - v1.mp4'


def page(name, shot, boxes, page_no, caps, cite=None, xr=None):
    """A source page with the quoted lines marked, the quote and its explanation as captions."""
    import cv2
    im = cv2.imread(os.path.join(SHOTS, shot)); ov = im.copy()     # os.path.join keeps an absolute shot path as it is
    for x0, y0, x1, y1 in boxes:
        cv2.rectangle(ov, (x0, y0), (x1, y1), (60, 220, 255), -1)
    im = cv2.addWeighted(ov, 0.38, im, 0.62, 0)
    if xr:
        im = im[:, xr[0]:xr[1]]
    ch = int(im.shape[1] * 730 / 1700)                 # crop a window round the marked lines so the text is readable
    yc = (min(b[1] for b in boxes) + max(b[3] for b in boxes)) // 2
    y0 = max(0, min(im.shape[0] - ch, yc - ch // 2)); im = im[y0:y0 + ch]
    png = os.path.join(OUT, name + '.png'); cv2.imwrite(png, im)
    T = caps[-1][1]
    text = ''.join(ev(a, b, 'Cap', x) for a, b, x in caps if x) + ev(0, T, 'TagC', WM + ': source page')
    text += ev(0, T, 'Src', '{\\an9\\pos(1890,34)}' + (cite or GAUSS.split(' Princeton')[0]) + f' p. {page_no}.')
    run('-loop', '1', '-framerate', str(FPS), '-i', png, *SILENCE,
        '-vf', f"scale=w=1700:h=730:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:85+(730-ih)/2:color={BG},"
               f"setsar=1,ass={ass(name, text)}", '-t', str(T), *ENC, part(name))


def own_clip(name, a, b, T=None):
    """Excerpt of an earlier ACRG video, with its own captions and audio."""
    T = T or b - a                                  # T retimes the excerpt to the narration
    text = ev(0, T, 'TagC', '{\\an9\\pos(1900,16)\\fs24}' + WM + ': from ACRG, "Four Peaks Across the Sea"')
    run('-ss', str(a), '-t', str(b - a), '-i', FOUR_PEAKS, *SILENCE,
        '-filter_complex', f"[0:v:0]setpts=(PTS-STARTPTS)*{T / (b - a)},scale=1920:1080,setsar=1,fps={FPS},tpad=stop_mode=clone:stop_duration=2,"
                           f"ass={ass(name, text)}{fd(T, 0.3)}[v]",
        '-map', '[v]', '-map', '1:a', '-t', str(T), *ENC, part(name))


# ---- title art: thumbnail and section slides (PIL)
BEBAS = '/usr/share/fonts/BebasNeue-Regular/BebasNeue-Regular.ttf'
RCB = '/usr/share/fonts/TTF/RobotoCondensed-Bold.ttf'
ROB = '/usr/share/fonts/TTF/Roboto-Medium.ttf'
TEAL, GOLD = (79, 195, 247), (255, 214, 10)
IMG = lambda n: os.path.join(ROOT, 'site', 'img', n)


def cover(im, box=None):
    """Crop (optional box) and fill 1920x1080."""
    from PIL import ImageOps
    return ImageOps.fit(im.convert('RGB').crop(box) if box else im.convert('RGB'), (1920, 1080))


def bg_grid():      # the footage with a straight reference grid over it
    from PIL import Image, ImageDraw
    im = cover(Image.open(IMG('A_6900_before.jpg'))); d = ImageDraw.Draw(im, 'RGBA')
    for x in range(0, 1920, 120): d.line([(x, 0), (x, 1080)], fill=(255, 255, 255, 70), width=2)
    for y in range(60, 1080, 120): d.line([(0, y), (1920, y)], fill=(255, 255, 255, 70), width=2)
    return im


def bg_split():     # camera B: as uploaded on the left, corrected on the right
    from PIL import Image, ImageDraw
    im = cover(Image.open(IMG('B_6300_before.jpg')))
    im.paste(cover(Image.open(IMG('B_6300_after.jpg'))).crop((960, 0, 1920, 1080)), (960, 0))
    ImageDraw.Draw(im).line([(960, 0), (960, 1080)], fill=(255, 255, 255), width=4)
    return im


def bg_circle():    # an observer over a plane, with the circle where vision ends
    from PIL import Image, ImageDraw, ImageFilter
    im = Image.new('RGB', (1920, 1080), (8, 12, 20)); d = ImageDraw.Draw(im, 'RGBA')
    cx, cy = 1330, 760
    for i in range(1, 9):
        d.ellipse([cx - 67 * i, cy - 19 * i, cx + 67 * i, cy + 19 * i], outline=(120, 150, 180, 70), width=2)
    d.ellipse([cx - 540, cy - 150, cx + 540, cy + 150], outline=TEAL + (255,), width=9)
    for ex in (-540, 540, -300, 300):
        ey = 150 * (1 - (ex / 540) ** 2) ** 0.5
        d.line([(cx, 250), (cx + ex, cy + ey)], fill=(255, 255, 255, 110), width=3)
    d.line([(cx, 250), (cx, cy)], fill=(255, 255, 255, 60), width=2)
    d.ellipse([cx - 16, 234, cx + 16, 266], fill=GOLD + (255,))
    return Image.blend(im, im.filter(ImageFilter.GaussianBlur(10)), 0.35)


def bg_gauss():
    from PIL import Image, ImageOps
    im = Image.open(os.path.join(SHOTS, 'gauss1827_art12_theorem_p20.png'))
    return ImageOps.colorize(ImageOps.grayscale(cover(im, (150, im.height - 760, 1400, im.height - 57))), (10, 16, 28), (105, 135, 165))


def bg_survey(hi=True):    # the plate of the 1879 junction, from the Four Peaks title frame
    from PIL import Image
    f = os.path.join(OUT, 'fp_title.png')
    if not os.path.exists(f):
        run('-ss', '6', '-i', FOUR_PEAKS, '-frames:v', '1', '-vf', 'scale=1920:1080', f)
    return cover(Image.open(f), (130, 300, 840, 700) if hi else (130, 60, 840, 460))


BGS = {'grid': bg_grid, 'split': bg_split, 'circle': bg_circle, 'gauss': bg_gauss, 'survey': bg_survey, 'survey2': lambda: bg_survey(False),
       'curve': lambda: cover(__import__('PIL.Image').Image.open(IMG('A_6300_after.jpg'))),
       'band': lambda: cover(__import__('PIL.Image').Image.open(IMG('A_6900_after.jpg')), (700, 450, 1340, 810)),
       'pair': lambda: cover(__import__('PIL.Image').Image.open(IMG('B_7230_after.jpg')))}


def fit_lines(d, text, path, size, maxw):
    """Wrap text into lines no wider than maxw."""
    from PIL import ImageFont
    f = ImageFont.truetype(path, size); lines, cur = [], ''
    for w in text.split():
        t = (cur + ' ' + w).strip()
        if cur and d.textlength(t, font=f) > maxw:
            lines.append(cur); cur = w
        else:
            cur = t
    return f, lines + [cur]


def slide_art(name, bg, kicker, title, sub='', maxw=1150):
    """Background png and transparent text png for a section slide."""
    from PIL import Image, ImageDraw, ImageEnhance, ImageFont
    im = BGS[bg]() if bg in BGS else cover(Image.open(IMG(bg))); dark = bg not in ('circle',)
    if dark:
        im = ImageEnhance.Brightness(im).enhance(0.55)
        shade = Image.linear_gradient('L').rotate(90).resize((1920, 1080))     # dark on the left, under the text
        im = Image.composite(im, Image.new('RGB', im.size, (6, 9, 14)), shade.point(lambda v: 60 + v * 195 // 255))
    b = os.path.join(OUT, name + '_bg.png'); im.save(b)
    tx = Image.new('RGBA', (1920, 1080), (0, 0, 0, 0)); d = ImageDraw.Draw(tx)
    f, lines = fit_lines(d, title.upper(), BEBAS, 170, maxw if bg != 'circle' else 760)
    fs = ImageFont.truetype(ROB, 46); h = 60 + 30 + 160 * len(lines) + (30 + 68 * len(sub.split('\n'))) * bool(sub)
    y = (1080 - h) // 2
    d.text((120, y), kicker.upper(), font=ImageFont.truetype(RCB, 50), fill=TEAL); y += 72
    d.rectangle([120, y, 300, y + 8], fill=TEAL); y += 30
    for ln in lines:
        d.text((120, y), ln, font=f, fill=(255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0)); y += 160
    if sub:
        d.multiline_text((122, y + 44), sub, font=fs, fill=(225, 230, 236), spacing=20, stroke_width=2, stroke_fill=(0, 0, 0))
    t = os.path.join(OUT, name + '_tx.png'); tx.save(t)
    return b, t


def slide(name, T, bg, kicker, title, sub='', maxw=1150):
    """Section slide: slow push-in on the background, text fixed."""
    b, t = slide_art(name, bg, kicker, title, sub, maxw); n = int(T * FPS)
    run('-loop', '1', '-framerate', str(FPS), '-i', b, '-loop', '1', '-framerate', str(FPS), '-i', t, *SILENCE,
        '-filter_complex', f"[0:v]scale=3840:2160,zoompan=z='1+0.06*on/{n}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=1920x1080:fps={FPS}[b];"
                           f"[b][1:v]overlay=0:0,setsar=1,ass={ass(name, ev(0, T, 'TagC', WM))}{fd(T)}[v]",
        '-map', '[v]', '-map', '2:a', '-t', str(T), *ENC, part(name))


def thumb_png():
    from PIL import Image, ImageDraw, ImageEnhance, ImageFont
    import numpy as np
    src = Image.open(IMG('A_6900_after.jpg')).convert('RGB')
    g = np.asarray(src.convert('L')).astype(float)
    im = ImageEnhance.Contrast(ImageEnhance.Color(src).enhance(1.5)).enhance(1.15)
    d = ImageDraw.Draw(im, 'RGBA')
    # the band in one column: 10 % level to 90 % level
    x = 1560; col = np.convolve(g[:, x - 3:x + 4].mean(1), np.ones(7) / 7, 'same')
    pk = 300 + int(col[300:720].argmax()); lo = col[40:pk].min()
    top = int(np.argmax(col[40:] > lo + 0.1 * (col[pk] - lo))) + 40
    w = json.load(open(os.path.join(ROOT, 'band.json')))
    deg = next(r['w10_90'] for r in w if r['name'] == 'A_6900')
    pk = top + int(np.argmax(col[top:pk + 1] > lo + 0.9 * (col[pk] - lo)))      # bracket ends at the 90 % level, as in the video
    d.line([(x, top), (x, pk)], fill=GOLD, width=10)
    for yy in (top, pk): d.line([(x - 34, yy), (x + 34, yy)], fill=GOLD, width=10)
    fb = lambda s: ImageFont.truetype(BEBAS, s)
    d.text((x - 56, pk + 80), f"{deg:.0f}° BAND OF HAZE", font=fb(96), fill=GOLD, anchor='rm', stroke_width=6, stroke_fill=(0, 0, 0))
    d.text((90, 60), "THE CURVE IS REAL.", font=fb(250), fill=(255, 255, 255), stroke_width=8, stroke_fill=(0, 0, 0))
    d.text((90, 290), "THE PROOF ISN'T.", font=fb(250), fill=GOLD, stroke_width=8, stroke_fill=(0, 0, 0))
    lg = Image.open(LOGO).convert('RGBA'); lg = lg.resize((230, int(230 * lg.height / lg.width)))
    im.paste(lg, (80, 1080 - lg.height - 60), lg)
    d.text((340, 1080 - 60 - lg.height // 2 - 38), "ACRG REVIEW", font=fb(110), fill=(255, 255, 255), anchor='lm', stroke_width=6, stroke_fill=(0, 0, 0))
    d.text((342, 1080 - 60 - lg.height // 2 + 48), "BALLOON FOOTAGE, LENS CORRECTED", font=ImageFont.truetype(RCB, 46), fill=TEAL, anchor='lm', stroke_width=4, stroke_fill=(0, 0, 0))
    p = os.path.join(HERE, 'thumbnail_v5.png'); im.save(p); return p


def thumb(name, T):
    run('-loop', '1', '-framerate', str(FPS), '-i', thumb_png(), *SILENCE, '-vf', 'setsar=1', '-t', str(T), *ENC, part(name))


def title_card(name, T):
    """Opening card: logo and title together."""
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new('RGB', (1920, 1080), (0, 0, 0)); d = ImageDraw.Draw(im)
    lg = Image.open(LOGO).convert('RGBA'); lg = lg.resize((560, int(560 * lg.height / lg.width)))
    im.paste(lg, (150, (1080 - lg.height) // 2), lg)
    x = 800
    d.text((x, 300), "PROPOSED GLOBULAR EVIDENCE", font=ImageFont.truetype(RCB, 50), fill=TEAL)
    d.rectangle([x, 372, x + 180, 380], fill=TEAL)
    d.text((x, 400), "ACRG REVIEW", font=ImageFont.truetype(BEBAS, 230), fill=(255, 255, 255))
    d.text((x + 2, 640), "Jack Gordon, \"I Sent a Flat Earther's Camera to Space\"", font=ImageFont.truetype(ROB, 40), fill=(215, 222, 230))
    d.text((x + 2, 710), "Aether Cosmology Research Group", font=ImageFont.truetype(ROB, 32), fill=(150, 158, 168))
    p = os.path.join(OUT, name + '.png'); im.save(p)
    run('-loop', '1', '-framerate', str(FPS), '-i', p, *SILENCE,
        '-vf', f"setsar=1{fd(T)}", '-t', str(T), *ENC, part(name))


def image_part(name, T, png):
    """A finished 1920x1080 card, faded in and out."""
    run('-loop', '1', '-framerate', str(FPS), '-i', png, *SILENCE,
        '-vf', f"scale=1920:1080,setsar=1{fd(T, 0.5)}", '-t', str(T), *ENC, part(name))


def head(name, title, sub=''):
    card(name, 3.5, [('Card', title + ('\\N\\N' if sub else '')), ('Card2', '\\N\\N' + sub)] if sub else [('Card', title)])


def main():
    P = []
    redo = set(filter(None, os.environ.get('REDO', '').split(',')))   # REDO=g1,g2 rebuilds those parts; REDO=all rebuilds everything
    def add(fn, name, *a):
        if 'all' in redo or name in redo or not os.path.exists(part(name)):
            fn(name, *a)
        P.append(name)

    add(thumb, 'th', 0.5)
    add(title_card, 't1', 5)

    # ---- claim 1, then its review
    add(slide, 'c1', 3.5, 'grid', 'Claim 1', 'The camera does not distort')
    add(src_clip, 'c1a', 84.0, 89.2)
    add(src_clip, 'c1b', 337.0, 345.4)
    add(src_clip, 'c1c', 354.9, 358.2)
    add(src_clip, 'c1d', 621.5, 631.5)
    add(slide, 'r1', 3.5, 'split', 'Review of claim 1', 'Measuring the two lenses')
    add(slide, 'r1a', 13, 'B_5400_before.jpg', 'Review of claim 1', 'How the lenses were measured',
        'The clouds and ground are more than 30 km from the cameras.\n'
        'The image change between two frames is a camera rotation.\n'
        'Cloud features were tracked across 226 frame pairs for each camera,\n'
        'and the lens projection was fitted to them.\n'
        'Fit error: 0.78 px and 0.50 px. The horizon was not used.', 1500)
    add(wipe, 'r1b', 'A_6300', [(0, 4.1, "Camera A, the \"linear\" camera. Flight time 1h:45m."),
                                (4.1, 8.2, "Measured field of view 85.1° x 54.7°. Rectilinear within 1.2 px.\\NThe correction changes almost nothing.")])
    add(wipe, 'r1c', 'B_6300', [(0, 4.1, "Camera B, the \"ultrawide\" camera. Measured field of view 117.9° x 69.1°. A fisheye."),
                                (4.1, 8.2, "Before correction, a straight line along the top of the frame bows by 106 px.")])
    add(pair, 'r1d', 'A_6300', 'B_6300', [(0, 4.1, "Both cameras at the same flight time. Top: as uploaded. Bottom: lens corrected."),
                                          (4.1, 8.2, "After correction the same curve is in both. The curve is in the scene, not in the lens.")])
    add(slide, 'r1e', 8, 'A_5400_after.jpg', 'Review of claim 1', 'Claim 1 holds',
        'Camera A does not distort the image.\nThe objection to the lens does not stand.')

    # ---- claim 2, then its review
    add(slide, 'c2', 3.5, 'curve', 'Claim 2', 'The curve shows a globe')
    add(src_clip, 'c2a', 0.1, 5.9)
    add(src_clip, 'c2b', 271.0, 276.3)
    add(src_clip, 'c2c', 694.5, 702.9)
    add(src_clip, 'c2d', 707.3, 715.4)
    add(slide, 'r2', 3.5, 'band', 'Review of claim 2', 'What is the curved edge?')
    add(still, 'r2a', 'band_levels_A.png', [(0, 6, "Camera A, flight time 1h:45m. Four brightness levels are traced across the frame."),
                                           (6, 12, "The levels do not fall on one line. From the 10 % level to the peak is a band several degrees wide.")])
    add(still, 'r2b', 'band_profile_A.png', [(0, 6, "Brightness down one column. It rises from 24 in the dark sky to 207 at the peak of the band."),
                                            (6, 13, "The rise from 10 % to 90 % covers 5.16°. There is no step in brightness that marks a surface.")])
    add(page, 'r2c', BFP + 'bf_p1.png', [(272, 322, 1645, 365), (272, 365, 1645, 407), (272, 407, 1390, 450)], 222, [
        (0, 7, "\"At altitudes greater than a few kilometers the horizon is indistinct because of contrast reduction, even on extraordinarily clear days.\""),
        (7, 14, "\"An airplane passenger flying over an ocean cannot point to the apparent boundary between earth and sky and confidently proclaim its distance.\"")], BF)
    add(still, 'r2d', 'claim_band_vs_dip.png', [
        (0, 6, "Camera B, 30 s before the burst. A horizon detector must pick a brightness level inside the band."),
        (6, 13, "At the 30 % level the dip is 2.58°. At 50 % it is 3.41°. At 70 % it is 4.51°."),
        (13, 20, "The sphere's geometric dip at the stated altitude of 114,800 ft is 5.99°.\\NThat line falls in white, under the peak of the band."),
        (20, 26, "The band is 5.7° wide in this frame. It is as wide as the quantity under test.")])
    add(still, 'r2e', 'claim_dip_vs_level.png', [(0, 9, "Through the whole ascent the result moves by about 2° with the level chosen.\\NAt the 30 % level it is negative for the first half.")])
    add(slide, 'r2f', 3.5, 'circle', 'Review of claim 2', 'A limit of vision is a circle')
    add(page, 'r2g', BFP + 'bf_p2.png', [(1665, 590, 1882, 627), (1040, 627, 1882, 664), (1040, 664, 1882, 703), (1040, 703, 1882, 740), (1040, 740, 1500, 779)], 223, [
        (0, 12, "\"On a clear day you cannot see forever, even on a flat earth: 330 km is the greatest distance at which an object can be seen against the horizon sky on the clearest possible day at sea level, assuming a contrast threshold of 2%.\"")],
        BF, (960, 2018))
    add(slide, 'r2h', 16, 'A_4500_after.jpg', 'Review of claim 2', 'Plane with a limit of vision D',
        'From a height h, the edge of what can be seen is a circle\n'
        'arctan(h/D) below eye level.\n'
        'At h = 35.0 km:\n'
        'D = 776 km: 2.58°      D = 587 km: 3.41°\n'
        'D = 444 km: 4.51°      D = 330 km: 6.05°\n'
        'Sphere, R = 6371 km: 5.99°', 1500)
    add(still, 'r2i', 'claim_band_vs_dip.png', [
        (0, 7, "On a plane, every position in this band is the edge for some limit of vision between 350 km and infinity."),
        (7, 14, "The sphere's line is at the bottom of the same band. The white band is what both models predict.")])
    add(slide, 'r2j', 11, 'B_5400_after.jpg', 'Review of claim 2', 'The two cameras agree',
        'After correction the two cameras give the same dip within 0.3°\n'
        'at the top of the flight. That checks the lens work.\n'
        'Both cameras record the same band,\n'
        'and both models predict that band.', 1500)
    add(slide, 'r2k', 14, 'A_3600_after.jpg', 'Review of claim 2', 'What a test of shape from the horizon needs',
        'An edge whose angle can be read to a few minutes of arc.\n'
        'An altitude for every frame.\n'
        'The growth of the dip with altitude.\n'
        'This footage has a band about 6° wide and two stated altitudes.', 1500)
    add(slide, 'r2l', 9, 'B_6900_after.jpg', 'Review of claim 2', 'Claim 2 does not hold',
        'The curve is the edge of a band of contrast reduction.\nThe band does not show which surface is under it.', 1500)

    # ---- conclusion
    add(slide, 'cc1', 12, 'pair', 'ACRG Review', 'Conclusion',
        'The camera does not distort the image. Claim 1 holds.\nThe footage records a band of contrast reduction.\nIt does not determine the shape of the Earth.')

    # ---- what does measure shape
    add(slide, 'g0', 3.5, 'gauss', 'Gauss, 1827', 'Curvature measured on the surface')
    add(page, 'g1', 'gauss1827_art12_theorem_p20.png', [(225, 68, 1351, 236)], 20, [
        (0, 9, "\"...for finding the measure of curvature there is no need of finite formulæ [...]\\Nthe general expression for the magnitude of any linear element is sufficient.\""),
        (9, 17, "A linear element is a small length on the surface. Gauss shows that lengths measured on the surface are enough to find its curvature.")])
    add(page, 'g2', 'gauss1827_art12_theorem_p20.png', [(225, 692, 1351, 774)], 20, [
        (0, 8, "\"THEOREM. If a curved surface is developed upon any other surface whatever,\\Nthe measure of curvature in each point remains unchanged.\""),
        (8, 16, "To develop a surface is to bend it onto another without stretching. Every length on it stays the same, so its curvature stays the same.")])
    add(page, 'g3', 'gauss1827_art12_developable_p21.png', [(55, 241, 1170, 348)], 21, [
        (0, 9, "\"Surfaces developable upon a plane [...] Our theory shows at once that the measure of curvature at every point of such surfaces is equal to zero.\""),
        (9, 17, "A plane has curvature zero. A sphere does not. No bending without stretching turns one into the other,\\Nso the lengths on the ground tell them apart.")])
    add(page, 'g4', 'gauss1827_art20_p30.png', [(256, 1071, 1384, 1273)], 30, [
        (0, 10, "\"The excess over 180° of the sum of the angles of a triangle formed by shortest lines on a concavo-concave curved surface [...] is measured by the area of the part of the sphere which corresponds [...] to that triangle\""),
        (10, 19, "On a plane the three angles of a triangle add to 180°. On a curved surface the sum is different,\\Nand the difference grows with the triangle. Surveyors measure those angles on the ground.")])
    add(page, 'g5', 'gauss1827_art28_triangle_p43.png', [(73, 384, 1193, 526)], 43, [
        (0, 10, "\"...in the greatest of the triangles which we have measured in recent years, namely, that between the points Hohehagen, Brocken, Inselberg, where the excess of the sum of the angles was 14\".85348\""),
        (10, 18, "Gauss measured this triangle in the survey of Hanover. Its sides are about 107, 85 and 69 km (translators' note, p. 77).")])
    add(slide, 'g6', 4, 'survey', 'Spain to Algeria, 1879', 'A survey that measured it', 'The data, the reductions and the result')
    add(own_clip, 'g7a', 4.0, 11.5)
    add(own_clip, 'g7b', 177.5, 198.5)
    add(own_clip, 'g7c', 201.5, 220.5)
    add(own_clip, 'g7d', 255.5, 270.5)
    add(own_clip, 'g7e', 293.5, 311.5)
    add(slide, 'g8', 16, 'survey2', 'Gauss, 1827', 'Curved or flat, from the surface itself',
        'Gauss showed that measurements made on a surface give its curvature.\n'
        'Measure the distances between points and the angles between them.\n'
        'On a flat surface the angles of a triangle add to 180°.\n'
        'On a curved surface they do not, and the excess gives the curvature.\n'
        'This method does not use a horizon or a camera.', 1500)
    add(slide, 'g9', 9, 'grid', 'Project repository', 'The data, the code and the report',
        'github.com/AlanSpaceAudits/balloon_lens\n'
        'Lens calibration, the corrected frames and every measurement in this review.', 1500)
    add(image_part, 'ko', 10, SUPPORT)

    lst = os.path.join(OUT, 'list.txt')
    open(lst, 'w').write(''.join(f"file '{n}.mp4'\n" for n in P))
    run('-f', 'concat', '-safe', '0', '-i', lst, '-i', os.path.join(HERE, 'thumbnail_v5.png'), '-map', '0', '-map', '1',
        '-c', 'copy', '-c:v:1', 'png', '-disposition:v:1', 'attached_pic', '-movflags', '+faststart', FINAL)   # cover art
    print(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', FINAL],
                         capture_output=True, text=True).stdout.strip())


if __name__ == '__main__':
    main()
