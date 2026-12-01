# balloon_lens

Lens calibration and correction of high-altitude balloon footage, with a before and after viewer.

Report and viewer: https://alanspaceaudits.github.io/balloon_lens/balloon_lens_before_after.html

Local: open `balloon_lens_before_after.html` in a browser.

## Rebuild

    python3 calib.py A && python3 calib.py B     # lens calibration from seg/*.mp4
    python3 process.py 0.5                        # corrected stills and clips, horizon measurement
    python3 process.py 0.3 m && python3 process.py 0.7 m
    python3 table_check.py
    python3 build_report.py

Needs Python 3 with numpy, scipy, opencv, and ffmpeg. Source clips go in `seg/` (not tracked).
