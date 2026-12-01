"""Correct the 20 segments, export before/after stills and clips, measure the horizon.

Horizon measurement: edge points -> rays through the calibrated lens -> best-fit
circle on the unit sphere. Its angular radius is 90 deg + dip. A straight line
in a rectilinear image is a great circle, dip = 0.
"""
import json, subprocess, os
import numpy as np, cv2
from lens import pix_to_ray, ray_to_pix, undistort_maps, W, H, CX, CY

TIMES = [600, 1500, 2700, 3600, 4500, 5400, 6300, 6900, 7230, 7500]
OFFSET_B = 9025          # camera B section starts this many seconds into the upload
F_OUT = {"A": None, "B": 785.0}   # B: rectilinear at full frame height (HFOV 101.4 deg)
STILL = 96               # frame index used for the still (t + 4 s)
import sys
FRAC = float(sys.argv[1]) if len(sys.argv) > 1 else 0.5   # edge level between sky floor and limb peak
SIGMA = 3.0
MEASURE_ONLY = len(sys.argv) > 2
os.makedirs("site/img", exist_ok=True)
os.makedirs("site/clips", exist_ok=True)
os.makedirs("debug", exist_ok=True)


def horizon_points(bgr, cam):
    """Per column, the row of the strongest dark-above/bright-below edge."""
    g = cv2.GaussianBlur(cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY), (0, 0), SIGMA).astype(np.float32)
    xs = np.arange(40, W - 40, 8)
    if cam == "B":
        xs = xs[(xs < 1740)]
    cols = g[:, xs]
    sky = cols[20:].min(0)                       # dark sky floor per column
    bright = np.median(cols.max(0))
    if bright - np.median(sky) < 60 or np.median(sky) > 70:
        return np.empty((0, 2))                  # sky not dark: no defined edge
    above = cols > sky + 0.5 * (bright - sky)
    y0 = above.argmax(0)                         # rough: first crossing from the top
    ok = ~above[20] & above.any(0) & (y0 > 60) & (y0 < H - 60)
    if cam == "B":
        ok &= ~((xs > 690) & (xs < 1070) & (y0 > 600))
    ys = np.zeros(len(xs))
    for i in np.where(ok)[0]:
        # edge = FRAC of the way from the column's sky floor to its own limb peak
        peak = cols[y0[i]:y0[i] + 120, i].max()
        lvl = sky[i] + FRAC * (peak - sky[i])
        y = int((cols[20:, i] > lvl).argmax()) + 20
        a_, b_ = cols[y - 1, i], cols[y, i]
        ys[i] = y - 1 + (lvl - a_) / max(b_ - a_, 1e-6)
    return np.column_stack([xs[ok], ys[ok]]).astype(np.float64)


def fit_circle(v):
    """Small circle on the sphere: n.v = c. Returns n, c, residuals (rad)."""
    keep = np.ones(len(v), bool)
    for _ in range(6):
        A = np.column_stack([v[keep], -np.ones(keep.sum())])
        s = np.linalg.svd(A, full_matrices=False)[2][-1]
        s = s / np.linalg.norm(s[:3])
        res = v @ s[:3] - s[3]
        keep = np.abs(res) < max(2.5 * np.std(res[keep]), 2e-4)
    return s[:3], s[3], res, keep


def measure(bgr, cam, P):
    pts = horizon_points(bgr, cam)
    if len(pts) < 60:
        return None
    v = pix_to_ray(pts, *P)
    n, c, res, keep = fit_circle(v)
    if keep.sum() < 50 or np.degrees(np.std(res[keep])) * 60 > 10:
        return None
    if n[1] > 0:           # make n point up (image y is down)
        n, c = -n, -c
    dip = np.degrees(np.arcsin(-c))   # horizon lies dip below the plane normal to n
    span = np.degrees(np.arccos(np.clip(v[keep][0] @ v[keep][-1], -1, 1)))
    return dict(dip=dip, rms_arcmin=float(np.degrees(np.std(res[keep])) * 60),
                span=span, pts=pts[keep], n=n, c=c)


def main():
    out = []
    for cam in "AB":
        cal = json.load(open(f"calib_{cam}.json"))
        P = (cal["f"], cal["k1"], cal["k2"])
        f_out = F_OUT[cam] or cal["f"]
        mx, my = undistort_maps(*P, f_out)
        for t in TIMES:
            name = f"{cam}_{t:04d}"
            cap = cv2.VideoCapture(f"seg/{name}.mp4")
            enc = None if MEASURE_ONLY else subprocess.Popen(
                ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                 "-r", "24", "-i", "-", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p",
                 "-movflags", "+faststart", f"site/clips/{name}_corrected.mp4"], stdin=subprocess.PIPE)
            dips, i, still = [], 0, None
            while True:
                ok, fr = cap.read()
                if not ok:
                    break
                und = None
                if not MEASURE_ONLY:
                    und = cv2.remap(fr, mx, my, cv2.INTER_LANCZOS4)
                    enc.stdin.write(und.tobytes())
                if i % 8 == 0 or i == STILL:
                    m = measure(fr, cam, P)
                    if m:
                        dips.append(m["dip"])
                    if i == STILL:
                        still = (fr, und, m)
                i += 1
            fr, und, m = still
            if not MEASURE_ONLY:
                enc.stdin.close(); enc.wait()
                cv2.imwrite(f"site/img/{name}_before.jpg", fr, [cv2.IMWRITE_JPEG_QUALITY, 88])
                cv2.imwrite(f"site/img/{name}_after.jpg", und, [cv2.IMWRITE_JPEG_QUALITY, 88])
            dbg = fr.copy()
            if m:
                for x, y in m["pts"]:
                    cv2.circle(dbg, (int(x), int(round(y))), 2, (0, 0, 255), -1)
            cv2.imwrite(f"debug/{name}_edge.jpg", dbg, [cv2.IMWRITE_JPEG_QUALITY, 80])
            src_t = t + (OFFSET_B if cam == "B" else 0)
            row = dict(name=name, cam=cam, flight_s=t, video_s=src_t + 4,
                       n_frames=len(dips),
                       dip_med=float(np.median(dips)) if dips else None,
                       dip_iqr=float(np.subtract(*np.percentile(dips, [75, 25]))) if dips else None,
                       dip_still=float(m["dip"]) if m else None,
                       rms_arcmin=m["rms_arcmin"] if m else None,
                       span=float(m["span"]) if m else None)
            out.append(row)
            print(row, flush=True)
    json.dump(out, open(f"results_{FRAC}.json", "w"), indent=1)


if __name__ == "__main__":
    main()
