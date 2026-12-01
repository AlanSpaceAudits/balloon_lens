"""Rotation-only self-calibration from cloud/ground features.

Scene is 30+ km away, so between two frames the image change is a pure camera
rotation. Find (f, k1, k2) that make every frame pair consistent with a
rotation. The horizon is not used.  Usage: calib.py A|B
"""
import sys, glob, json
import numpy as np, cv2
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from lens import pix_to_ray, ray_to_pix, W, H

cam = sys.argv[1]
SEGS = [3600, 4500, 5400, 6300, 6900]  # high altitude only (parallax < 0.1 px)
GAPS = [12, 24, 48, 96]


def mask():
    m = np.full((H, W), 255, np.uint8)
    if cam == "B":  # camera A body, boom, housing edge
        m[560:, 680:1080] = 0
        m[:, 1760:] = 0
        m[:120, :] = 0
    return m


sift = cv2.SIFT_create(4000, contrastThreshold=0.02)
bf = cv2.BFMatcher()
pairs = []
for s in SEGS:
    cap = cv2.VideoCapture(f"seg/{cam}_{s:04d}.mp4")
    frames = []
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        frames.append(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY))
    feats = {}
    clahe = cv2.createCLAHE(3.0, (8, 8))
    for i in range(0, len(frames), 12):
        feats[i] = sift.detectAndCompute(clahe.apply(frames[i]), mask())
    for i in feats:
        for g in GAPS:
            j = i + g
            if j not in feats or feats[i][1] is None or feats[j][1] is None:
                continue
            mm = bf.knnMatch(feats[i][1], feats[j][1], k=2)
            good = [a for a, b in mm if a.distance < 0.7 * b.distance]
            if len(good) < 60:
                continue
            p1 = np.float64([feats[i][0][a.queryIdx].pt for a in good])
            p2 = np.float64([feats[j][0][a.trainIdx].pt for a in good])
            _, inl = cv2.findHomography(p1, p2, cv2.RANSAC, 6.0)
            inl = inl.ravel().astype(bool)
            move = np.median(np.hypot(*(p1[inl] - p2[inl]).T))
            if inl.sum() >= 60 and move > 25:  # needs real rotation
                pairs.append((p1[inl], p2[inl], s, move))

print(f"cam {cam}: {len(pairs)} pairs, {sum(len(p[0]) for p in pairs)} matches,"
      f" median shift {np.median([p[3] for p in pairs]):.0f} px")


def fit_R(a, b):  # Kabsch: b ~ R a
    u, _, vt = np.linalg.svd(b.T @ a)
    d = np.sign(np.linalg.det(u @ vt))
    return u @ np.diag([1, 1, d]) @ vt


def resid(p, sel=None):
    out = []
    for k, (p1, p2, _, _) in enumerate(pairs):
        if sel is not None:
            p1, p2 = p1[sel[k]], p2[sel[k]]
        a, b = pix_to_ray(p1, *p), pix_to_ray(p2, *p)
        R = fit_R(a, b)
        out.append((ray_to_pix(a @ R.T, *p) - p2).ravel())
        out.append((ray_to_pix(b @ R, *p) - p1).ravel())
    return np.concatenate(out)


best = None
for f0, k10 in [(900, 1 / 3), (1100, 1 / 3), (900, 0.0), (700, 0.0), (1300, 1 / 3)]:
    r = least_squares(resid, [f0, k10, 0.0], loss="soft_l1", f_scale=1.0,
                      x_scale=[100, 0.1, 0.1])
    print(f"  start f={f0} k1={k10:.2f} -> f={r.x[0]:.1f} k1={r.x[1]:+.4f} k2={r.x[2]:+.4f} cost={r.cost:.0f}")
    if best is None or r.cost < best.cost:
        best = r
p = best.x
res = resid(p).reshape(-1, 2)
rms = np.sqrt((res**2).sum(1).mean())
# bootstrap over pairs for a spread
rng = np.random.default_rng(0)
boot = []
allpairs = pairs
for _ in range(20):
    pairs = [allpairs[i] for i in rng.integers(0, len(allpairs), len(allpairs))]
    boot.append(least_squares(resid, p, loss="soft_l1", x_scale=[100, 0.1, 0.1]).x)
pairs = allpairs
sd = np.std(boot, 0)
from lens import th_to_r, r_to_th
hfov = 2 * np.degrees(r_to_th(np.array([W / 2]), *p))[0]
vfov = 2 * np.degrees(r_to_th(np.array([H / 2]), *p))[0]
dfov = 2 * np.degrees(r_to_th(np.array([np.hypot(W, H) / 2]), *p))[0]
out = dict(cam=cam, f=p[0], k1=p[1], k2=p[2], sd=sd.tolist(), rms_px=rms,
           hfov=hfov, vfov=vfov, dfov=dfov, pairs=len(pairs))
print(json.dumps(out, indent=1))
json.dump(out, open(f"calib_{cam}.json", "w"), indent=1)
