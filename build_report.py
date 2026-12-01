"""Build balloon_lens_before_after.html from the calibration and measurement files."""
import json, math
A, B = json.load(open("calib_A.json")), json.load(open("calib_B.json"))
R = {k: json.load(open(f"results_{k}.json")) for k in ("0.3", "0.5", "0.7")}
T = json.load(open("table_check.json"))["t_80_right"]
VID = "6qv5qJnZ3x8"
hms = lambda s: f"{s//3600}:{s%3600//60:02d}:{s%60:02d}"

segs = [dict(name=r["name"], cam=r["cam"], flight=hms(r["flight_s"] + 4), video=hms(r["video_s"]), t=r["video_s"])
        for r in R["0.5"]]


def dip(i):
    out = []
    for k in R:
        r = R[k][i]
        out.append(None if r["n_frames"] < 12 or r["dip_med"] is None else r["dip_med"])
    return out


rows = ""
for i in range(10):
    a, b = dip(i), dip(i + 10)
    cell = lambda d: "".join(f"<td>{'not measured' if v is None else f'{v:+.2f}'}</td>" if j == 0 or v is not None
                             else "<td></td>" for j, v in enumerate(d)) if any(v is not None for v in d) \
        else "<td colspan=3 class=nm>not measured</td>"
    rows += f"<tr><th>{segs[i]['flight']}</th>{cell(a)}{cell(b)}</tr>\n"

Rk, h = 6371.0, 114800 * 0.3048 / 1000
ref = math.degrees(math.acos(Rk / (Rk + h)))
cal = lambda c: (f"<td>{c['f']:.1f} ± {c['sd'][0]:.1f}</td><td>{c['k1']:+.4f}</td><td>{c['k2']:+.4f}</td>"
                 f"<td>{c['hfov']:.2f}°</td><td>{c['vfov']:.2f}°</td><td>{c['dfov']:.2f}°</td>"
                 f"<td>{c['pairs']}</td><td>{c['rms_px']:.2f}</td>")

BD = json.load(open("band.json"))
bc = lambda r: (f"<td>{r['w10_90']:.1f}</td><td>{r['w50_peak']:.1f}</td>" if "w10_90" in r else "<td colspan=2 class=nm>not measured</td>")
band = "".join(f"<tr><th>{segs[i]['flight']}</th>{bc(BD[i])}{bc(BD[i+10])}</tr>\n" for i in range(10))
d330 = math.degrees(math.atan(h / 330)); d35 = h / math.tan(math.radians(3.5))
EX = json.load(open("band_example.json"))
ex = lambda c, k: (lambda L: f"<td>{L['brightness']:.0f}</td><td>{L['row']}</td><td>{L['elev']:+.2f}</td>")(EX[c]["levels"][k])
exrows = f"<tr><th>Dark sky level</th><td>{EX['A']['sky']:.0f}</td><td></td><td></td><td>{EX['B']['sky']:.0f}</td><td></td><td></td></tr>\n"
exrows += "".join(f"<tr><th>{k}</th>{ex('A', k)}{ex('B', k)}</tr>\n" for k in ("10 %", "50 %", "90 %", "peak"))
html = open("report_template.html").read()
for k, v in dict(PITCH=f"{abs(json.load(open('claim.json'))['pitch']):.1f}", EXROWS=exrows, AX=str(EX["A"]["x"]), BX=str(EX["B"]["x"]), ADPP=f"{EX['A']['dpp']:.3f}", BDPP=f"{EX['B']['dpp']:.3f}", BAND=band, D330=f"{d330:.2f}", D35=f"{d35:.0f}", SEGS=json.dumps(segs), CAL_A=cal(A), CAL_B=cal(B), ROWS=rows, REF=f"{ref:.2f}", HKM=f"{h:.1f}",
                 TSAG=f"{abs(T['sagitta_px']):.1f}", TLEN=str(T["length_px"]), VID=VID).items():
    html = html.replace("{{" + k + "}}", v)
assert "{{" not in html
open("balloon_lens_before_after.html", "w").write(html)
print("ok", len(html))
