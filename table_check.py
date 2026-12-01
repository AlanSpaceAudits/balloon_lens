"""Straightness of the folding-table edge in the pre-launch test (camera A view).
Each table half is fitted with its own straight line; residuals are in px at 1920 wide."""
import json, numpy as np, cv2
out = {}
for name, (y0, y1) in {"t_80": (290, 420), "t_83": (880, 990)}.items():
    g = cv2.GaussianBlur(cv2.cvtColor(cv2.imread(f"table/{name}.png"), cv2.COLOR_BGR2GRAY), (0, 0), 2).astype(float)
    gy = np.gradient(g, axis=0)
    xs = np.arange(10, 1910, 4)
    ys = y0 + np.abs(gy[y0:y1, xs]).argmax(0).astype(float)
    dbg = cv2.imread(f"table/{name}.png")
    for half, sel in (("left", xs < 960), ("right", xs > 1020)):
        x, y = xs[sel], ys[sel]
        keep = np.ones(len(x), bool)
        for _ in range(8):
            p = np.polyfit(x[keep], y[keep], 1)
            r = y - np.polyval(p, x)
            keep = np.abs(r) < max(2.5 * r[keep].std(), 1.0)
        q = np.polyfit(x[keep], y[keep], 2)
        L = x[keep].max() - x[keep].min()
        out[f"{name}_{half}"] = dict(n=int(keep.sum()), length_px=int(L), rms_px=float(r[keep].std()),
                                     sagitta_px=float(q[0] * L * L / 4))
        for a, b in zip(x[keep], y[keep]):
            cv2.circle(dbg, (int(a), int(b)), 2, (0, 0, 255), -1)
    cv2.imwrite(f"debug/{name}_edge.jpg", dbg)
print(json.dumps(out, indent=1)); json.dump(out, open("table_check.json", "w"), indent=1)
