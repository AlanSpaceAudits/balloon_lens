"""Build the ACRG review video. Source clips carry the spoken words; analysis segments carry captions."""
import json, os, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC_V = os.path.join(ROOT, 'dl', 'main.mp4')
SRC_A = os.path.join(ROOT, 'dl', 'main_audio.m4a')
LOGO = '/home/alan/Pictures/ac_logo.png'
OUT = os.path.join(HERE, 'parts'); os.makedirs(OUT, exist_ok=True)
FINAL = os.path.join(HERE, 'ACRG Review - Proposed Globular Evidence by Jack Gordon v1.mp4')
FPS, BG = 30, '0x0d1117'
ENC = ['-c:v', 'libx264', '-crf', '18', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-r', str(FPS), '-g', '60',
       '-c:a', 'aac', '-b:a', '160k', '-ar', '48000', '-ac', '2']
SILENCE = ['-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo']
TITLE = "Jack Gordon, \"I Sent a Flat Earther's Camera to Space\""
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


def still(name, png, caps, tag='ACRG analysis'):
    T = caps[-1][1]
    text = ''.join(ev(a, b, 'Cap', x) for a, b, x in caps) + ev(0, T, 'TagC', tag)
    run('-loop', '1', '-framerate', str(FPS), '-i', os.path.join(ROOT, 'site', 'img', png), *SILENCE,
        '-vf', f"scale=w=1840:h=760:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:90+(760-ih)/2:color={BG},"
               f"setsar=1,ass={ass(name, text)}", '-t', str(T), *ENC, part(name))


def wipe(name, seg, caps):
    """Moving split: left of the line is the upload, right is the corrected frame."""
    T = caps[-1][1]
    p = f"W*(0.5+0.36*sin(2*PI*T/{T}))"
    text = ''.join(ev(a, b, 'Cap', x) for a, b, x in caps) + ev(0, T, 'TagC', 'ACRG analysis')
    text += ev(0, T, 'Lab', '{\\an7\\pos(40,110)}As uploaded') + ev(0, T, 'Lab', '{\\an9\\pos(1880,110)}Lens corrected')
    run('-i', os.path.join(ROOT, 'seg', seg + '.mp4'), '-i', os.path.join(ROOT, 'site', 'clips', seg + '_corrected.mp4'), *SILENCE,
        '-filter_complex', f"[0:v]fps={FPS},format=gbrp[a];[1:v]fps={FPS},format=gbrp[b];"
                           f"[a][b]blend=all_expr='if(lt(abs(X-{p}),2),255,if(gt(X,{p}),B,A))',format=yuv420p,setsar=1,ass={ass(name, text)}[v]",
        '-map', '[v]', '-map', '2:a', '-t', str(T), *ENC, part(name))


def pair(name, left, right, caps):
    T = caps[-1][1]
    text = ''.join(ev(a, b, 'Cap', x) for a, b, x in caps) + ev(0, T, 'TagC', 'ACRG analysis')
    text += ev(0, T, 'Lab', '{\\an7\\pos(20,210)}Camera A, lens corrected') + ev(0, T, 'Lab', '{\\an7\\pos(980,210)}Camera B, lens corrected')
    c = lambda s: os.path.join(ROOT, 'site', 'clips', s + '_corrected.mp4')
    run('-i', c(left), '-i', c(right), *SILENCE,
        '-filter_complex', f"[0:v]fps={FPS},scale=944:531[a];[1:v]fps={FPS},scale=944:531[b];"
                           f"color=c={BG}:s=1920x1080:r={FPS}[bg];[bg][a]overlay=10:200[x];[x][b]overlay=966:200:shortest=1,"
                           f"setsar=1,ass={ass(name, text)}[v]",
        '-map', '[v]', '-map', '2:a', '-t', str(T), *ENC, part(name))


BF = "Bohren, C. F., & Fraser, A. B. (1986). At what altitude does the horizon cease to be visible? American Journal of Physics, 54(3), 222-227."


def main():
    P = []
    def add(fn, name, *a):
        fn(name, *a); P.append(name)

    add(logo_card, 'l0', 4)
    add(card, 't0', 7, [('Card', "ACRG Review\\N\\N\\N\\N"),
                        ('Card2', "\\NProposed globular evidence:\\NJack Gordon, \"I Sent a Flat Earther's Camera to Space\"\\N\\N\\N{\\fs30\\c&HA0A0A0&}Aether Cosmology Research Group")])

    add(logo_card, 'ch1', 3, 'The claim')
    add(src_clip, 'h1a', 0.1, 5.9)
    add(src_clip, 'h1b', 84.0, 89.2)
    add(src_clip, 'h1c', 271.0, 276.3)
    add(src_clip, 'h1d', 694.5, 702.9)
    add(src_clip, 'h1e', 707.3, 715.4)
    add(card, 't1', 8, [('Card', "Two claims\\N\\N\\N\\N"),
                        ('Card2', "\\N\\N1. The camera does not distort the image.\\N\\N2. So the curve in the footage shows that the Earth is a globe.")])

    add(logo_card, 'ch2', 3, 'The lenses')
    add(src_clip, 'h2a', 337.0, 345.4)
    add(src_clip, 'h2b', 354.9, 358.2)
    add(src_clip, 'h2c', 621.5, 631.5)
    add(card, 't2', 13, [('Card', "How the lenses were measured\\N\\N\\N\\N\\N\\N"),
                         ('Card2', "\\N\\NThe clouds and ground are more than 30 km from the cameras.\\NThe image change between two frames is a camera rotation.\\N\\N"
                                   "Cloud features were tracked across 226 frame pairs for each camera,\\Nand the lens projection was fitted to them.\\N\\N"
                                   "Fit error: 0.78 px and 0.50 px. The horizon was not used.")])
    add(wipe, 'wA', 'A_6300', [(0, 4.1, "Camera A, the \"linear\" camera. Flight time 1:45."),
                               (4.1, 8.2, "Measured field of view 85.1° x 54.7°. Rectilinear within 1.2 px.\\NThe correction changes almost nothing.")])
    add(wipe, 'wB', 'B_6300', [(0, 4.1, "Camera B, the \"ultrawide\" camera. Measured field of view 117.9° x 69.1°. A fisheye."),
                               (4.1, 8.2, "Before correction, a straight line along the top of the frame bows by 106 px.")])
    add(pair, 'pp', 'A_6300', 'B_6300', [(0, 4.1, "Both cameras after correction, at the same flight time."),
                                         (4.1, 8.2, "The same curve is in both. The curve is in the scene, not in the lens.")])
    add(card, 't3', 8, [('Card', "Claim 1 holds\\N\\N\\N"),
                        ('Card2', "\\N\\NCamera A does not distort the image.\\NThe objection to the lens does not stand.")])

    add(logo_card, 'ch3', 3, 'The edge')
    add(still, 'f1', 'band_levels_A.png', [(0, 6, "What is the curved edge? Camera A, flight time 1:45. Four brightness levels are traced across the frame."),
                                          (6, 12, "The levels do not fall on one line. From the 10 % level to the peak is a band several degrees wide.")])
    add(still, 'f2', 'band_profile_A.png', [(0, 6, "Brightness down one column. It rises from 24 in the dark sky to 207 at the peak of the band."),
                                           (6, 13, "The rise from 10 % to 90 % covers 5.16°. There is no step in brightness that marks a surface.")])
    add(card, 'q1', 14, [('Card2', "{\\i1}\"At altitudes greater than a few kilometers the horizon is indistinct\\Nbecause of contrast reduction, even on extraordinarily clear days.\\N\\N"
                                   "An airplane passenger flying over an ocean cannot point to\\Nthe apparent boundary between earth and sky\\Nand confidently proclaim its distance.\"\\N\\N"),
                         ('Src', BF)])
    add(still, 'f3', 'claim_band_vs_dip.png', [
        (0, 6, "Camera B, 30 s before the burst. A horizon detector must pick a brightness level inside the band."),
        (6, 13, "At the 30 % level the dip is 2.58°. At 50 % it is 3.41°. At 70 % it is 4.51°."),
        (13, 20, "The sphere's geometric dip at the stated altitude of 114,800 ft is 5.99°.\\NThat line falls in white, under the peak of the band."),
        (20, 26, "The band is 5.7° wide in this frame. It is as wide as the quantity under test.")])
    add(still, 'f4', 'claim_dip_vs_level.png', [(0, 9, "Through the whole ascent the result moves by about 2° with the level chosen.\\NAt the 30 % level it is negative for the first half.")])

    add(logo_card, 'ch4', 3, 'A limit of vision is a circle')
    add(card, 'q2', 12, [('Card2', "{\\i1}\"On a clear day you cannot see forever, even on a flat earth:\\N330 km is the greatest distance at which an object can be seen\\N"
                                   "against the horizon sky on the clearest possible day at sea level,\\Nassuming a contrast threshold of 2%.\"\\N\\N"),
                         ('Src', BF)])
    add(card, 't4', 16, [('Card', "Plane with a limit of vision D\\N\\N\\N\\N\\N\\N\\N"),
                         ('Card2', "\\NFrom a height h, the edge of what can be seen is a circle\\Narctan(h / D) below eye level.\\N\\N"
                                   "At h = 35.0 km:\\ND = 776 km: 2.58°      D = 587 km: 3.41°\\ND = 444 km: 4.51°      D = 330 km: 6.05°\\N\\N"
                                   "Sphere, R = 6371 km: 5.99°")])
    add(still, 'f5', 'claim_band_vs_dip.png', [
        (0, 7, "On a plane, every position in this band is the edge for some limit of vision between 350 km and infinity."),
        (7, 14, "The sphere's line is at the bottom of the same band. The white band is what both models predict.")])
    add(card, 't5', 11, [('Card', "The two cameras agree\\N\\N\\N\\N"),
                         ('Card2', "\\N\\NAfter correction the two cameras give the same dip within 0.3°\\Nat the top of the flight. That checks the lens work.\\N\\N"
                                   "Both cameras record the same band,\\Nand both models predict that band.")])

    add(logo_card, 'ch5', 3, 'What a test of shape needs')
    add(card, 't6', 13, [('Card2', "An edge whose angle can be read to a few minutes of arc.\\N\\NAn altitude for every frame.\\N\\N"
                                   "The growth of the dip with altitude.\\N\\N\\N{\\c&HFFFFFF&\\b1}This footage has a band about 6° wide and two stated altitudes.")])
    add(card, 't7', 12, [('Card', "Finding\\N\\N\\N\\N\\N"),
                         ('Card2', "\\N\\NThe camera does not distort the image. Claim 1 holds.\\N\\N"
                                   "The footage records a band of contrast reduction.\\NIt does not determine the shape of the Earth.")])
    add(card, 't8', 9, [('Card2', "The curvature of a surface can be found from measurements\\Nmade on the surface itself, without a horizon.\\N\\N"),
                        ('Src', "Gauss, C. F. (1828). Disquisitiones generales circa superficies curvas. Göttingen: Dieterich.")])
    add(logo_card, 'l9', 4)

    lst = os.path.join(OUT, 'list.txt')
    open(lst, 'w').write(''.join(f"file '{n}.mp4'\n" for n in P))
    run('-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', '-movflags', '+faststart', FINAL)
    print(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', FINAL],
                         capture_output=True, text=True).stdout.strip())


if __name__ == '__main__':
    main()
