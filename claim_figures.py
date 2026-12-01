"""Figures for the 'band is as wide as the quantity under test' paragraph."""
import json, sys, math
sys.argv = sys.argv[:1]
import numpy as np, cv2
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import process as P

BG, FG, DIM = "#0d1117", "#e6edf3", "#9aa4af"
LV = {0.3: "#39c5cf", 0.5: "#f2cc60", 0.7: "#ff9e64"}
plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG, "text.color": FG,
                     "axes.labelcolor": FG, "xtick.color": DIM, "ytick.color": DIM, "axes.edgecolor": "#30363d",
                     "font.size": 12})
REF = math.degrees(math.acos(6371 / (6371 + 114800 * 0.3048 / 1000)))
cam, t = "B", 7230
cal = json.load(open(f"calib_{cam}.json")); L = (cal["f"], cal["k1"], cal["k2"])
cap = cv2.VideoCapture(f"seg/{cam}_{t:04d}.mp4"); cap.set(cv2.CAP_PROP_POS_FRAMES, P.STILL)
fr = cap.read()[1]
fits = {}
for f in LV:
    P.FRAC = f; fits[f] = P.measure(fr, cam, L)
P.FRAC = 0.5
n = fits[0.5]["n"]


def circle(nv, elev_deg):
    """Pixel track of the circle at the given elevation about axis nv."""
    a = np.cross(nv, [0, 0, 1.0]); a /= np.linalg.norm(a); b = np.cross(nv, a)
    e = np.radians(elev_deg); ph = np.linspace(0, 2 * np.pi, 4000)
    v = np.sin(e) * nv + np.cos(e) * (np.outer(np.cos(ph), a) + np.outer(np.sin(ph), b))
    v = v[v[:, 2] > 0.2]
    p = P.ray_to_pix(v, *L); p = p[np.argsort(p[:, 0])]
    return p[(p[:, 0] > 0) & (p[:, 0] < 1740) & (p[:, 1] > 0) & (p[:, 1] < P.H)]


# band limits in each column (10 % and peak), as in band.py
g = cv2.GaussianBlur(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY), (0, 0), 3).astype(np.float32)
xs = fits[0.5]["pts"][:, 0].astype(int); top, bot = [], []
for x, y50 in zip(xs, fits[0.5]["pts"][:, 1]):
    col = g[:, x]; y0 = int(y50); sky = col[20:].min(); seg = col[y0:y0 + 120]; pk = seg.max()
    top.append(20 + int((col[20:] > sky + .1 * (pk - sky)).argmax())); bot.append(y0 + int(seg.argmax()))
el = lambda x, y: np.degrees(np.arcsin(np.clip(P.pix_to_ray(np.column_stack([x, y]).astype(float), *L) @ n, -1, 1)))
xs, top, bot = np.array(xs), np.array(top), np.array(bot)
et = el(xs, top); good = np.abs(et - np.median(et)) < 1.5      # drop columns where glare lifts the 10 % point
xs, top, bot = xs[good], top[good], bot[good]
e_top, e_bot = np.median(el(xs, top)), np.median(el(xs, bot))

fig, ax = plt.subplots(1, 2, figsize=(16, 5.6), gridspec_kw={"width_ratios": [1.78, 1.0]})
rgb = cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)
x0 = 330
for k, a in enumerate(ax):
    a.imshow(rgb); a.set_xticks([]); a.set_yticks([])
    a.fill_between(xs, top, bot, color="white", alpha=0.13, lw=0)
    a.plot(xs, top, color="white", lw=1, ls=":"); a.plot(xs, bot, color="white", lw=1, ls=":")
    p = circle(n, 0); a.plot(p[:, 0], p[:, 1], color="#7ee787", lw=1.6, ls="--")
    p = circle(n, -REF); a.plot(p[:, 0], p[:, 1], color="#ff5c57", lw=1.8, ls="--")
    for f, m in fits.items():
        p = circle(m["n"], -m["dip"]); a.plot(p[:, 0], p[:, 1], color=LV[f], lw=1.6)
pitch = math.degrees(math.asin(n[2]))          # elevation of the optical axis above the fitted plane
ax[0].axhline(P.CY, color="#d2a8ff", lw=1.6, ls=(0, (1, 3)))
ax[0].plot([P.CX], [P.CY], "+", color="#d2a8ff", ms=16, mew=2)
ax[0].text(P.W - 12, P.CY - 14, f"lens centre (optical axis), row {P.CY + 0.5:.0f}: {abs(pitch):.1f}° {'below' if pitch < 0 else 'above'} the 0° line",
           color="#d2a8ff", fontsize=10.5, ha="right", va="bottom", bbox=dict(fc="#000b", ec="none", pad=1.5))
json.dump(dict(pitch=pitch), open("claim.json", "w"))
ax[0].set_xlim(0, P.W); ax[0].set_ylim(P.H, 0)
ax[0].set_title("Camera B, flight time 2:00:34, about 30 s before the burst (stated altitude 114,800 ft)", loc="left", fontsize=12)
ax[1].axhline(P.CY, color="#d2a8ff", lw=1.6, ls=(0, (1, 3)))
ax[1].annotate("lens centre row", (x0 - 20, P.CY), color="#d2a8ff", fontsize=10.5, va="center", bbox=dict(fc="#000b", ec="none", pad=1.5))
i = np.abs(xs - (x0 + 80)).argmin()
ysph = circle(n, -REF); ysph = ysph[np.abs(ysph[:, 0] - x0).argmin(), 1]
ax[1].set_xlim(x0 - 110, x0 + 110); ax[1].set_ylim(ysph + 28, top[i] - 28); ax[1].set_aspect("auto")
ax[0].add_patch(plt.Rectangle((x0 - 110, top[i] - 28), 220, ysph - top[i] + 56, fill=False, ec="white", lw=1))
ax[1].set_title("Zoom on the white box", loc="left", fontsize=12)
lab = lambda a, txt, e_, nv, c, dx=-104: a.annotate(txt, tuple(circle(nv, e_)[np.abs(circle(nv, e_)[:, 0] - (x0 + dx)).argmin()]),
                                                  color=c, fontsize=10.5, va="center", bbox=dict(fc="#000b", ec="none", pad=1.5))
lab(ax[1], "0° (plane through the fitted axis)", 0, n, "#7ee787")
lab(ax[1], f"sphere geometric dip {REF:.2f}°", -REF, n, "#ff5c57")
for f, m in fits.items():
    lab(ax[1], f"edge at {f:.1f} level: dip {m['dip']:.2f}°", -m["dip"], m["n"], LV[f])
ax[1].annotate("", (xs[i], top[i]), (xs[i], bot[i]), arrowprops=dict(arrowstyle="<->", color="white"))
ax[1].text(xs[i] + 4, (top[i] + bot[i]) / 2, f"band\n10 % to peak\n{e_top - e_bot:.1f}°", color="white", fontsize=10.5, va="center", ha="left",
           bbox=dict(fc="#000b", ec="none", pad=1.5))
fig.tight_layout(); fig.savefig("site/img/claim_band_vs_dip.png", dpi=110); plt.close(fig)
print("frame dips", {f: round(m["dip"], 2) for f, m in fits.items()}, "band 10-peak", round(e_top - e_bot, 2), "ref", round(REF, 2))

# dip against flight time for the three levels
R = {k: json.load(open(f"results_{k}.json")) for k in ("0.3", "0.5", "0.7")}
fig, ax = plt.subplots(1, 2, figsize=(14, 4.8), sharey=True)
for j, c in enumerate("AB"):
    a = ax[j]
    for k in R:
        rows = [r for r in R[k] if r["cam"] == c and r["n_frames"] >= 12 and r["dip_med"] is not None and r["flight_s"] <= 7230]
        a.plot([r["flight_s"] / 60 for r in rows], [r["dip_med"] for r in rows], "o-", color=LV[float(k)], label=f"edge at {k} level")
    a.axhline(0, color=DIM, lw=1); a.text(44, 0.15, "0°: straight line", color=DIM, fontsize=10)
    a.plot([7260 / 60], [REF], "*", color="#ff5c57", ms=14, label=f"sphere geometric dip at burst: {REF:.2f}°")
    a.set_title(f"Camera {c}", loc="left", fontsize=12); a.set_xlabel("Flight time (minutes)"); a.grid(color="#21262d")
ax[0].set_ylabel("Measured dip (degrees)"); ax[1].legend(facecolor=BG, edgecolor="#30363d", labelcolor=FG, fontsize=10.5, loc="lower right")
fig.tight_layout(); fig.savefig("site/img/claim_dip_vs_level.png", dpi=110); plt.close(fig)
