"""Narrated cut: scene lengths follow the narration, scenes crossfade.

narr/take1.wav is the raw recording. EDL lists, per scene, the ranges of it to keep (seconds).
"""
import os, subprocess, wave, shutil, re
import numpy as np
import build_video as bv

HERE = bv.HERE
RAW = os.path.join(HERE, 'narr', 'take1.wav')
OLD = bv.OUT
bv.OUT = os.path.join(HERE, 'parts_n'); os.makedirs(bv.OUT, exist_ok=True)
bv.FADE = False
FINAL = os.path.join(HERE, 'ACRG Review - Proposed Globular Evidence by Jack Gordon v13 narrated.mp4')
LEAD, TAIL, XF, CUT = 0.5, 0.75, 0.5, 0.1      # silence before/after the voice in a scene; crossfade; near-cut at source clips
TARGET = -14.0                                  # LUFS, voice and source clips
SRC_LUFS = -12.1                                # measured on the source clips

EDL = {
    't1': [(8.9, 15.9), (16.2, 19.5), (27.7, 31.2)],
    'c1': [(35.25, 38.9)],
    'r1': [(42.9, 46.1)],
    'r1a': [(51.0, 68.4), (69.5, 75.3)],
    'r1b': [(89.5, 99.6), (135.6, 146.4)],
    'r1c': [(149.75, 158.55), (169.3, 174.5)],
    'r1d': [(179.9, 189.6), (190.1, 193.6)],
    'r1e': [(199.3, 200.7), (201.4, 206.3)],
    'c2': [(211.1, 212.2), (213.0, 214.9)],
    'r2': [(219.7, 223.6)],
    'r2a': [(227.7, 235.4), (235.8, 236.8), (245.8, 250.1)],
    'r2b': [(266.5, 272.7), (274.8, 280.7), (281.2, 284.5)],
    'r2c': [(305.3, 311.5), (319.1, 328.4), (332.0, 340.7)],
    'r2d': [(345.7, 356.1), (357.1, 362.2), (362.9, 364.95), (372.2, 380.6), (392.1, 395.4), (401.0, 404.3), (404.7, 407.6)],
    'r2e': [(421.1, 422.9), (424.2, 433.0)],
    'r2f': [(440.3, 449.6)],
    'r2g': [(454.1, 455.4), (455.8, 458.1), (459.0, 474.6)],
    'r2h': [(478.9, 483.8), (485.0, 491.9), (493.5, 501.0), (506.4, 521.9)],
    'r2i': [(529.5, 530.7), (576.7, 588.3), (589.0, 591.4)],
    'r2j': [(611.0, 620.5), (621.2, 629.3)],
    'r2k': [(646.6, 649.5), (656.8, 665.5), (666.8, 671.5)],
    'r2l': [(687.7, 693.0), (693.7, 696.3)],
    'cc1': [(701.9, 706.8), (707.6, 709.0), (709.5, 714.4)],
    'g0': [(719.8, 728.9)],
    'g1': [(748.6, 756.3), (756.7, 764.2)],
    'g2': [(770.2, 781.5), (782.5, 790.9)],
    'g3': [(795.0, 798.0), (799.5, 804.3), (804.8, 806.6), (807.5, 817.7)],
    'g4': [(823.3, 841.6), (841.9, 843.75), (848.9, 851.1), (860.45, 864.2)],
    'g5': [(871.1, 874.7), (893.6, 896.9), (897.5, 898.4), (899.1, 900.3), (900.7, 911.1)],
    'g6': [(925.4, 931.3)],
    'g7a': [(966.0, 971.8)],
    'g7b': [(982.9, 990.2)],
    'g7c': [(993.8, 1005.9)],
    'g7d': [(1018.1, 1024.1), (1024.5, 1029.9)],
    'g7e': [(1034.7, 1037.6), (1047.2, 1049.4), (1049.7, 1054.9), (1063.7, 1068.0), (1068.5, 1072.3)],
    'g8': [(1079.2, 1080.25), (1087.5, 1090.5), (1091.2, 1094.4), (1094.9, 1100.8), (1101.1, 1103.7), (1104.9, 1107.2)],
    'g9': [(1115.8, 1122.5), (1128.0, 1130.8)],
    'ko': [(1134.6, 1138.4), (1139.0, 1140.1), (1140.6, 1144.2)],
}

_w = wave.open(RAW); SR, CH = _w.getframerate(), _w.getnchannels()
X = np.frombuffer(_w.readframes(_w.getnframes()), np.int16).astype(np.float32).reshape(-1, CH) / 32768
_w2 = wave.open(os.path.join(HERE, 'narr', 'take2.wav'))          # pickup recording, placed after the first take
OFF = len(X) / SR
X = np.concatenate([X, np.frombuffer(_w2.readframes(_w2.getnframes()), np.int16).astype(np.float32).reshape(-1, CH) / 32768])
for _n, _r in {
    'r2c': [(17.9, 19.4), (19.8, 24.2), (25.8, 33.2), (34.0, 41.8)],
    'r2d': [(48.2, 57.8), (59.2, 65.9), (66.6, 67.4), (67.8, 68.5), (69.2, 70.3), (83.5, 92.9), (103.7, 107.9), (110.9, 113.8), (114.9, 117.6)],
    'r2h': [(129.7, 132.8), (133.5, 134.7), (135.2, 142.0), (144.1, 145.9), (147.3, 152.35), (156.4, 160.1), (161.3, 165.1), (166.1, 168.0), (168.4, 171.7), (181.2, 184.1)],
}.items():
    EDL[_n] = [(OFF + a, OFF + b) for a, b in _r]
_e = np.convolve(np.abs(X).mean(1), np.ones(SR // 50) / (SR // 50), 'same')     # 20 ms level


def snap(t, w=0.12):
    """Quietest point within w of t, so a cut never lands inside a word."""
    a, b = int((t - w) * SR), int((t + w) * SR)
    return (a + int(_e[a:b].argmin())) / SR


def voice(name):
    """Kept ranges of one scene joined with short pauses. Returns samples and the start time of each range."""
    out, starts, prev = [np.zeros((int(LEAD * SR), CH), np.float32)], [], None
    f = int(0.012 * SR); ramp = np.linspace(0, 1, f)[:, None]
    for a, b in EDL[name]:
        a, b = snap(a) - 0.03, snap(b) + 0.05
        if prev is not None:
            gap = min(max(a - prev, 0.12), 0.45) if 0 < a - prev < 1.5 else 0.38
            out.append(np.zeros((int(gap * SR), CH), np.float32))
        seg = X[int(a * SR):int(b * SR)].copy(); seg[:f] *= ramp; seg[-f:] *= ramp[::-1]
        starts.append(sum(len(o) for o in out) / SR); out.append(seg); prev = b
    out.append(np.zeros((int(TAIL * SR), CH), np.float32))
    return np.concatenate(out), starts


CHAIN = "highpass=f=75,acompressor=threshold=-22dB:ratio=3:attack=6:release=140:makeup=3"


def wav(path, x):
    w = wave.open(path, 'w'); w.setnchannels(CH); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()


def loud(path, chain):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-af', chain + ',ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1])


def dur(p):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=duration', '-of', 'csv=p=0', p],
                                capture_output=True, text=True).stdout.strip())


def main():
    redo = set(filter(None, os.environ.get('REDO', '').split(',')))
    V = {n: voice(n) for n in EDL}
    allp = os.path.join(bv.OUT, 'voice_all.wav'); wav(allp, np.concatenate([v[0] for v in V.values()]))
    gain = TARGET - loud(allp, CHAIN)
    T = {n: round(len(v[0]) / SR * bv.FPS) / bv.FPS for n, v in V.items()}
    st = {n: v[1] for n, v in V.items()}
    P = []

    def add(fn, name, *a):
        p = bv.part(name)
        if 'all' in redo or name in redo or not os.path.exists(p):
            fn(name, *a)
            if name in V:                                   # lay the voice under the finished scene
                wp = os.path.join(bv.OUT, name + '_voice.wav'); wav(wp, V[name][0])
                tmp = p + '.v.mp4'; os.replace(p, tmp)
                bv.run('-i', tmp, '-i', wp, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-af', f"{CHAIN},volume={gain:.2f}dB,alimiter=limit=0.89,apad",
                       '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2', '-t', str(T[name]), p)
                os.remove(tmp)
        P.append(name)

    def src(name):                                          # source clips are the same as in the captioned cut
        if not os.path.exists(bv.part(name)):
            shutil.copy(os.path.join(OLD, name + '.mp4'), bv.part(name))
        P.append(name)

    c = lambda n, x='': [(0, T[n], x)]                      # one caption for the whole scene, or none
    add(bv.thumb, 'th', 0.5)
    add(bv.title_card, 't1', T['t1'])
    add(bv.slide, 'c1', T['c1'], 'grid', 'Claim 1', 'The camera does not distort')
    for n in ('c1a', 'c1b', 'c1c', 'c1d'): src(n)
    add(bv.slide, 'r1', T['r1'], 'split', 'Review of claim 1', 'Measuring the two lenses')
    add(bv.slide, 'r1a', T['r1a'], 'B_5400_before.jpg', 'Review of claim 1', 'How the lenses were measured',
        'The clouds and ground are more than 30 km from the cameras.\n'
        'The image change between two frames is a camera rotation.\n'
        'Cloud features were tracked across 226 frame pairs for each camera,\n'
        'and the lens projection was fitted to them.\n'
        'Fit error: 0.78 px and 0.50 px. The horizon was not used.', 1500)
    add(bv.wipe, 'r1b', 'A_6300', c('r1b', 'Camera A, the "linear" camera. Flight time 1h:45m. Field of view 85.1° x 54.7°. Rectilinear within 1.2 px.'))
    add(bv.wipe, 'r1c', 'B_6300', c('r1c', 'Camera B, the "ultrawide" camera. Field of view 117.9° x 69.1°. Top-edge bow before correction: 106 px.'))
    add(bv.pair, 'r1d', 'A_6300', 'B_6300', c('r1d'))
    add(bv.slide, 'r1e', T['r1e'], 'A_5400_after.jpg', 'Review of claim 1', 'Claim 1 holds',
        'Camera A does not distort the image.\nThe objection to the lens does not stand.')
    add(bv.slide, 'c2', T['c2'], 'curve', 'Claim 2', 'The curve shows a globe')
    for n in ('c2a', 'c2b', 'c2c', 'c2d'): src(n)
    add(bv.slide, 'r2', T['r2'], 'band', 'Review of claim 2', 'What is the curved edge?')
    add(bv.still, 'r2a', 'band_levels_A.png', c('r2a'))
    add(bv.still, 'r2b', 'band_profile_A.png', c('r2b'))
    q2 = st['r2c'][2] - 0.2
    add(bv.page, 'r2c', bv.BFP + 'bf_p1.png', [(272, 322, 1645, 365), (272, 365, 1645, 407), (272, 407, 1390, 450)], 222, [
        (0, q2, "\"At altitudes greater than a few kilometers the horizon is indistinct because of contrast reduction, even on extraordinarily clear days.\""),
        (q2, T['r2c'], "\"An airplane passenger flying over an ocean cannot point to the apparent boundary between earth and sky and confidently proclaim its distance.\"")], bv.BF)
    add(bv.still, 'r2d', 'claim_band_vs_dip.png', c('r2d'))
    add(bv.still, 'r2e', 'claim_dip_vs_level.png', c('r2e'))
    add(bv.slide, 'r2f', T['r2f'], 'circle', 'Review of claim 2', 'A limit of vision is a circle')
    add(bv.page, 'r2g', bv.BFP + 'bf_p2.png', [(1665, 590, 1882, 627), (1040, 627, 1882, 664), (1040, 664, 1882, 703), (1040, 703, 1882, 740), (1040, 740, 1500, 779)], 223,
        c('r2g', "\"On a clear day you cannot see forever, even on a flat earth: 330 km is the greatest distance at which an object can be seen against the horizon sky on the clearest possible day at sea level, assuming a contrast threshold of 2%.\""),
        bv.BF, (960, 2018))
    add(bv.slide, 'r2h', T['r2h'], 'A_4500_after.jpg', 'Review of claim 2', 'Plane with a limit of vision D',
        'From a height h, the edge of what can be seen is a circle\n'
        'arctan(h/D) below eye level.\n'
        'At h = 35.0 km:\n'
        'D = 776 km: 2.58°      D = 587 km: 3.41°\n'
        'D = 444 km: 4.51°      D = 330 km: 6.05°\n'
        'Sphere, R = 6371 km: 5.99°', 1500)
    add(bv.still, 'r2i', 'claim_band_vs_dip.png', c('r2i'))
    add(bv.slide, 'r2j', T['r2j'], 'B_5400_after.jpg', 'Review of claim 2', 'The two cameras agree',
        'After correction the two cameras give the same dip within 0.3°\n'
        'at the top of the flight. That checks the lens work.\n'
        'Both cameras record the same band,\n'
        'and both models predict that band.', 1500)
    add(bv.slide, 'r2k', T['r2k'], 'A_3600_after.jpg', 'Review of claim 2', 'What a test of shape from the horizon needs',
        'An edge whose angle can be read to a few minutes of arc.\n'
        'An altitude for every frame.\n'
        'The growth of the dip with altitude.\n'
        'This footage has a band about 6° wide and two stated altitudes.', 1500)
    add(bv.slide, 'r2l', T['r2l'], 'B_6900_after.jpg', 'Review of claim 2', 'Claim 2 does not hold',
        'The curve is the edge of a band of contrast reduction.\nThe band does not show which surface is under it.', 1500)
    add(bv.slide, 'cc1', T['cc1'], 'pair', 'ACRG Review', 'Conclusion',
        'The camera does not distort the image. Claim 1 holds.\nThe footage records a band of contrast reduction.\nIt does not determine the shape of the Earth.')
    add(bv.slide, 'g0', T['g0'], 'gauss', 'Gauss, 1827', 'Curvature measured on the surface')
    add(bv.page, 'g1', 'gauss1827_art12_theorem_p20.png', [(225, 68, 1351, 236)], 20,
        c('g1', "\"...for finding the measure of curvature there is no need of finite formulæ [...]\\Nthe general expression for the magnitude of any linear element is sufficient.\""))
    add(bv.page, 'g2', 'gauss1827_art12_theorem_p20.png', [(225, 692, 1351, 774)], 20,
        c('g2', "\"THEOREM. If a curved surface is developed upon any other surface whatever,\\Nthe measure of curvature in each point remains unchanged.\""))
    add(bv.page, 'g3', 'gauss1827_art12_developable_p21.png', [(55, 241, 1170, 348)], 21,
        c('g3', "\"Surfaces developable upon a plane [...] Our theory shows at once that the measure of curvature at every point of such surfaces is equal to zero.\""))
    add(bv.page, 'g4', 'gauss1827_art20_p30.png', [(256, 1071, 1384, 1273)], 30,
        c('g4', "\"The excess over 180° of the sum of the angles of a triangle formed by shortest lines on a concavo-concave curved surface [...] is measured by the area of the part of the sphere which corresponds [...] to that triangle\""))
    add(bv.page, 'g5', 'gauss1827_art28_triangle_p43.png', [(73, 384, 1193, 526)], 43,
        c('g5', "\"...in the greatest of the triangles which we have measured in recent years, namely, that between the points Hohehagen, Brocken, Inselberg, where the excess of the sum of the angles was 14\".85348\""))
    add(bv.slide, 'g6', T['g6'], 'survey', 'Spain to Algeria, 1879', 'A survey that measured it', 'The data, the reductions and the result')
    for n, a, b in (('g7a', 4.0, 11.5), ('g7b', 177.5, 198.5), ('g7c', 201.5, 220.5), ('g7d', 255.5, 270.5), ('g7e', 293.5, 311.5)):
        T[n] = max(T[n], round((b - a) / 2 * bv.FPS) / bv.FPS)          # an excerpt is never run faster than 2x
        add(bv.own_clip, n, a, b, T[n])
    add(bv.slide, 'g8', T['g8'], 'survey2', 'Gauss, 1827', 'Curved or flat, from the surface itself',
        'Gauss showed that measurements made on a surface give its curvature.\n'
        'Measure the distances between points and the angles between them.\n'
        'On a flat surface the angles of a triangle add to 180°.\n'
        'On a curved surface they do not, and the excess gives the curvature.\n'
        'This method does not use a horizon or a camera.', 1500)
    add(bv.slide, 'g9', T['g9'], 'grid', 'Project repository', 'The data, the code and the report',
        'github.com/AlanSpaceAudits/balloon_lens\n'
        'Lens calibration, the corrected frames and every measurement in this review.', 1500)
    T['ko'] = max(T['ko'], 10)
    add(bv.image_part, 'ko', T['ko'], bv.SUPPORT)

    # ---- join with crossfades; near-cuts where a source clip is on either side
    issrc = lambda n: n[:2] in ('c1', 'c2') and len(n) == 3
    D = [dur(bv.part(n)) for n in P]
    args, fc, off, tot = [], [], [0.0], D[0]
    for n in P: args += ['-i', bv.part(n)]
    for i, n in enumerate(P):
        fc.append(f"[{i}:v]settb=AVTB,fps={bv.FPS},format=yuv420p,setsar=1[v{i}]")
    last = 'v0'
    for i in range(1, len(P)):
        d = CUT if (issrc(P[i]) or issrc(P[i - 1]) or P[i - 1] == 'th') else XF
        o = tot - d; off.append(o)
        fc.append(f"[{last}][v{i}]xfade=transition=fade:duration={d}:offset={o:.4f}[x{i}]"); last = f"x{i}"
        tot = o + D[i]
    fc.append(f"[{last}]fade=t=out:st={tot - 0.8:.3f}:d=0.8[vout]")
    for i, n in enumerate(P):
        g = f"volume={TARGET - SRC_LUFS:.1f}dB," if issrc(n) else ''
        fc.append(f"[{i}:a]{g}aresample=48000,adelay={int(off[i] * 1000)}:all=1[a{i}]")
    fc.append(''.join(f"[a{i}]" for i in range(len(P))) + f"amix=inputs={len(P)}:normalize=0:duration=longest,alimiter=limit=0.95[aout]")
    fcp = os.path.join(bv.OUT, 'join.txt'); open(fcp, 'w').write(';\n'.join(fc))
    tmp = os.path.join(bv.OUT, 'joined.mp4')
    bv.run(*args, '-/filter_complex', fcp, '-map', '[vout]', '-map', '[aout]', '-t', f"{tot:.3f}",
           '-c:v', 'libx264', '-crf', '18', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-r', str(bv.FPS), '-c:a', 'aac', '-b:a', '192k', tmp)
    bv.run('-i', tmp, '-i', os.path.join(HERE, 'thumbnail_v5.png'), '-map', '0', '-map', '1', '-c', 'copy', '-c:v:1', 'png',
           '-disposition:v:1', 'attached_pic', '-movflags', '+faststart', FINAL)
    print(f"{tot:.1f} s; gain {gain:+.1f} dB")
    open(os.path.join(bv.OUT, 'timeline.txt'), 'w').write(''.join(f"{o:8.2f} {n} {d:.2f}\n" for o, n, d in zip(off, P, D)))


if __name__ == '__main__':
    main()
