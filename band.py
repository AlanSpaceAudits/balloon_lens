"""Angular thickness of the sky-to-limb brightness band, per clip.
Per column: positions where brightness reaches 10, 50, 90 % of the way from the
dark-sky floor to the limb peak, and the peak itself. Converted to elevation
above the fitted horizon circle with the lens model."""
import json, sys
import numpy as np, cv2
sys.argv = sys.argv[:1]
import process as P

out = []
for cam in "AB":
    cal = json.load(open(f"calib_{cam}.json")); L = (cal["f"], cal["k1"], cal["k2"])
    for t in P.TIMES:
        cap = cv2.VideoCapture(f"seg/{cam}_{t:04d}.mp4"); i = 0; acc = []
        while True:
            ok, fr = cap.read()
            if not ok: break
            if i % 8 == 0:
                m = P.measure(fr, cam, L)
                if m is not None:
                    g = cv2.GaussianBlur(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY), (0, 0), 3).astype(np.float32)
                    el = {}
                    xs = m["pts"][:, 0].astype(int)
                    for name, fr_ in (("p10", .1), ("p50", .5), ("p90", .9), ("peak", None)):
                        ys = []
                        for x, y50 in zip(xs, m["pts"][:, 1]):
                            col = g[:, x]; y0 = int(y50)
                            sky = col[20:].min(); seg = col[y0:y0 + 120]; pk = seg.max()
                            if fr_ is None:
                                ys.append(y0 + int(seg.argmax()))
                            else:
                                ys.append(20 + int((col[20:] > sky + fr_ * (pk - sky)).argmax()))
                        v = P.pix_to_ray(np.column_stack([xs, ys]).astype(float), *L)
                        el[name] = np.degrees(np.arcsin(np.clip(v @ m["n"], -1, 1)))
                    acc.append([np.median(el["p10"] - el["p90"]), np.median(el["p10"] - el["peak"]),
                                np.median(el["p50"] - el["peak"])])
            i += 1
        r = dict(name=f"{cam}_{t:04d}", n=len(acc))
        if len(acc) >= 12:
            a = np.median(acc, 0); r.update(w10_90=float(a[0]), w10_peak=float(a[1]), w50_peak=float(a[2]))
        out.append(r); print(r, flush=True)
json.dump(out, open("band.json", "w"), indent=1)
