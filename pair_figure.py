"""Camera A against camera B after correction: both horizon edges redrawn in one level camera.

The fitted circle normal gives each camera's tilt. Rotating the edge rays so that normal is
vertical removes pitch and roll, so the two edges can be laid over each other in pixels.
"""
import json
import numpy as np, cv2
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from lens import pix_to_ray, W, H, CX, CY
from process import horizon_points, fit_circle, STILL, F_OUT

T, F, HALF = 6300, 1000.0, 35.0      # segment, common focal length (px), half-width compared (deg)
COL = {'A': '#ffb000', 'B': '#00c8ff'}


def edge(cam, i):
    cap = cv2.VideoCapture(f"seg/{cam}_{T:04d}.mp4"); cap.set(cv2.CAP_PROP_POS_FRAMES, i); fr = cap.read()[1]
    cal = json.load(open(f"calib_{cam}.json")); P = (cal['f'], cal['k1'], cal['k2'])
    pts = horizon_points(fr, cam); v = pix_to_ray(pts, *P)
    n, c, res, keep = fit_circle(v); v, pts = v[keep], pts[keep]
    if n[1] > 0: n, c = -n, -c
    Y = -n; Z = v.mean(0) - (v.mean(0) @ Y) * Y; Z /= np.linalg.norm(Z); X = np.cross(Y, Z)
    q = np.column_stack([v @ X, v @ Y, v @ Z])
    x, y = F * q[:, 0] / q[:, 2], F * q[:, 1] / q[:, 2]
    fo = F_OUT[cam] or cal['f']                      # where the points fall in the corrected frame
    return dict(x=x, y=y, dip=np.degrees(np.arcsin(-c)), und=np.column_stack([CX + fo * v[:, 0] / v[:, 2], CY + fo * v[:, 1] / v[:, 2]]))


def sag(x, y):
    """Rise of the edge at the centre above its ends, from a fit of y = a*sqrt(x^2 + F^2) + b."""
    lim = F * np.tan(np.radians(HALF)); m = np.abs(x) <= lim
    a, b = np.polyfit(np.sqrt(x[m] ** 2 + F ** 2), y[m], 1)
    return a * (np.hypot(lim, F) - F), a, b, np.std(y[m] - (a * np.sqrt(x[m] ** 2 + F ** 2) + b))


def main():
    E = {c: edge(c, STILL) for c in 'AB'}
    S = {c: sag(E[c]['x'], E[c]['y']) for c in 'AB'}
    sags = {c: [sag(*(lambda e: (e['x'], e['y']))(edge(c, i)))[0] for i in range(0, 192, 8)] for c in 'AB'}
    out = {c: dict(dip=float(E[c]['dip']), sag_px=float(S[c][0]), scatter_px=float(S[c][3]),
                   sag_med=float(np.median(sags[c])), sag_iqr=float(np.subtract(*np.percentile(sags[c], [75, 25])))) for c in 'AB'}
    lim = F * np.tan(np.radians(HALF)); xs = np.linspace(-lim, lim, 400)
    curve = {c: S[c][1] * (np.sqrt(xs ** 2 + F ** 2) - F) for c in 'AB'}     # each edge with its centre at y = 0
    out['max_diff_px'] = float(np.abs(curve['A'] - curve['B']).max()); out['half_deg'] = HALF; out['f'] = F
    json.dump(out, open('pair_measure.json', 'w'), indent=1); print(json.dumps(out, indent=1))

    plt.rcParams.update({'font.size': 15, 'axes.facecolor': '#0d1117', 'figure.facecolor': '#0d1117', 'text.color': 'w',
                         'axes.labelcolor': 'w', 'xtick.color': 'w', 'ytick.color': 'w', 'axes.edgecolor': '#666'})
    fig = plt.figure(figsize=(18.4, 7.6), dpi=100); gs = fig.add_gridspec(2, 2, height_ratios=[1.15, 1], hspace=0.28, wspace=0.05)
    for k, c in enumerate('AB'):
        ax = fig.add_subplot(gs[0, k]); im = cv2.imread(f"site/img/{c}_{T:04d}_after.jpg")[:, :, ::-1]
        ax.imshow(im); ax.plot(*E[c]['und'].T, '.', ms=3, color=COL[c]); ax.set_xlim(0, W); ax.set_ylim(760, 240); ax.axis('off')
        ax.set_title(f"Camera {c}, lens corrected: edge at the 50 % level, {len(E[c]['x'])} points", color=COL[c], fontsize=15)
    ax = fig.add_subplot(gs[1, :])
    for c in 'AB':
        m = np.abs(E[c]['x']) <= lim
        ax.plot(E[c]['x'][m], E[c]['y'][m] - S[c][2] - S[c][1] * F, '.', ms=4, color=COL[c], alpha=0.6)
        ax.plot(xs, curve[c], color=COL[c], lw=2.2, label=f"Camera {c}: rise {S[c][0]:.1f} px, scatter {S[c][3]:.1f} px")
    ax.invert_yaxis(); ax.set_xlabel(f"x in a level camera, f = {F:.0f} px (px)"); ax.set_ylabel("edge below its centre (px)")
    ax.set_xlim(-lim, lim); ax.grid(color='#333', lw=0.6); ax.legend(loc='upper center', facecolor='#0d1117', edgecolor='#666', labelcolor='w')
    ax.set_title(f"Both edges over the same ±{HALF:.0f}°. Greatest difference between the two fitted curves: {out['max_diff_px']:.1f} px", fontsize=15)
    fig.savefig('site/img/pair_measure.png', bbox_inches='tight', pad_inches=0.15)


if __name__ == '__main__':
    main()
