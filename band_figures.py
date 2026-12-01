"""Figures that show how the band width is measured (section 7 of the report)."""
import json, sys
sys.argv = sys.argv[:1]
import numpy as np, cv2
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import process as P

BG, FG, DIM = "#0d1117", "#e6edf3", "#9aa4af"
COL = {"10 %": "#39c5cf", "50 %": "#f2cc60", "90 %": "#ff9e64", "peak": "#ff5c57"}
plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG, "text.color": FG,
                     "axes.labelcolor": FG, "xtick.color": DIM, "ytick.color": DIM, "axes.edgecolor": "#30363d",
                     "font.size": 12})

info = {}
for cam, t, xcol in (("A", 6300, 1200), ("B", 6300, 1400)):
    cal = json.load(open(f"calib_{cam}.json")); L = (cal["f"], cal["k1"], cal["k2"])
    cap = cv2.VideoCapture(f"seg/{cam}_{t:04d}.mp4"); cap.set(cv2.CAP_PROP_POS_FRAMES, P.STILL)
    fr = cap.read()[1]
    m = P.measure(fr, cam, L)
    g = cv2.GaussianBlur(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY), (0, 0), 3).astype(np.float32)
    xs = m["pts"][:, 0].astype(int)
    rows = {k: [] for k in COL}
    for x, y50 in zip(xs, m["pts"][:, 1]):
        col = g[:, x]; y0 = int(y50); sky = col[20:].min(); seg = col[y0:y0 + 120]; pk = seg.max()
        for k, f in (("10 %", .1), ("50 %", .5), ("90 %", .9)):
            rows[k].append(20 + int((col[20:] > sky + f * (pk - sky)).argmax()))
        rows["peak"].append(y0 + int(seg.argmax()))
    elev = lambda x, y: np.degrees(np.arcsin(np.clip(
        P.pix_to_ray(np.column_stack([np.atleast_1d(x), np.atleast_1d(y)]).astype(float), *L) @ m["n"], -1, 1)))
    w = np.array(rows["peak"]) - np.array(rows["50 %"])
    cand = np.where(np.abs(xs - xcol) < 300)[0]
    i = int(cand[np.abs(w[cand] - np.median(w)).argmin()]); xcol = int(xs[i])
    e = {k: float(elev(xcol, rows[k][i])[0]) for k in COL}

    # figure 1: the frame with the four levels traced, and a zoom on one column
    fig, ax = plt.subplots(1, 2, figsize=(16, 5.2), gridspec_kw={"width_ratios": [16 / 9 * 1.0, 1.0]})
    rgb = cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)
    for a in ax:
        a.imshow(rgb)
        for k in COL:
            a.plot(xs, rows[k], color=COL[k], lw=1.4, label=k)
        a.set_xticks([]); a.set_yticks([])
    for a in ax:
        a.axvline(xcol, color="white", lw=1, ls="--")
    yc = rows["50 %"][i]
    ax[0].set_title(f"Camera {cam}, flight time 1:45:04. Levels traced in every 8th column", loc="left", fontsize=12)
    ax[0].legend(loc="lower left", facecolor=BG, edgecolor="#30363d", labelcolor=FG, ncol=4)
    ax[1].set_xlim(xcol - 160, xcol + 160); ax[1].set_ylim(yc + 130, yc - 190)
    ax[1].set_title(f"Zoom at column x = {xcol} (dashed line)", loc="left", fontsize=12)
    for k in COL:
        ax[1].annotate(f"{k}: row {rows[k][i]}, {e[k]:+.2f}°", (xcol + 6, rows[k][i]), color=COL[k], fontsize=11,
                       va="center", bbox=dict(fc="#000a", ec="none", pad=1.5))
    fig.tight_layout(); fig.savefig(f"site/img/band_levels_{cam}.png", dpi=110); plt.close(fig)

    # figure 2: brightness along that column against elevation
    col = g[:, xcol]; y = np.arange(20, P.H - 20)
    el = elev(np.full(len(y), xcol), y)
    sky = col[20:].min(); pk = col[rows["peak"][i]]
    win = (y > rows["10 %"][i] - 160) & (y < rows["peak"][i] + 110)
    val = {"10 %": sky + .1 * (pk - sky), "50 %": sky + .5 * (pk - sky), "90 %": sky + .9 * (pk - sky), "peak": pk}
    fig, a = plt.subplots(figsize=(11, 5.4))
    a.plot(el[win], col[y][win], color=FG, lw=2, label="brightness")
    a.axhline(sky, color=DIM, lw=1, ls=":", label=f"dark sky level: {sky:.0f}")
    for k in COL:
        a.axhline(val[k], color=COL[k], lw=1, ls=":")
        a.axvline(e[k], color=COL[k], lw=1.5, label=f"{k}: brightness {val[k]:.0f}, row {rows[k][i]}, {e[k]:+.2f}°")
    for (k1, k2, yy) in (("10 %", "90 %", 238), ("50 %", "peak", 220)):
        a.annotate("", (e[k1], yy), (e[k2], yy), arrowprops=dict(arrowstyle="<->", color=FG))
        a.text(min(e[k1], e[k2]) - 0.25, yy, f"{k1} to {k2}: {e[k1] - e[k2]:.2f}°", ha="left", va="center")
    a.set_ylim(0, 255); a.invert_xaxis()
    a.legend(loc="center left", facecolor=BG, edgecolor="#30363d", labelcolor=FG, fontsize=10.5)
    a.set_xlabel("Elevation above the fitted horizon circle (degrees). Sky is on the left, ground on the right.")
    a.set_ylabel("Brightness (0 to 255)")
    sec = a.secondary_xaxis("top", functions=(lambda v: np.interp(v, el[::-1], y[::-1]), lambda r: np.interp(r, y, el)))
    sec.set_xlabel(f"Pixel row in column x = {xcol}")
    dpp = abs(np.gradient(el)[np.abs(y - rows["50 %"][i]).argmin()])
    fig.suptitle(f"Camera {cam}: brightness down one column. One pixel row here is {dpp:.3f}°.", x=0.07, ha="left", fontsize=12)
    fig.tight_layout(); fig.savefig(f"site/img/band_profile_{cam}.png", dpi=110); plt.close(fig)
    info[cam] = dict(x=xcol, sky=float(sky), dpp=float(dpp),
                     levels={k: dict(brightness=float(val[k]), row=int(rows[k][i]), elev=e[k]) for k in COL})
    print(cam, xcol, {k: (rows[k][i], round(e[k], 2)) for k in COL}, "deg/px", round(dpp, 4))
json.dump(info, open("band_example.json", "w"), indent=1)
