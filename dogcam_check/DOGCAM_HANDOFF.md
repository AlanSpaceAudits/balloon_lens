# Handoff: Dogcam balloon footage, quick horizon check (2026-12-02)

## Why this exists
A YouTube commenter replied to the balloon-lens video claiming:
- Dogcam high-altitude balloon footage "showed even less curvature", "was not a fish eye lens", no editing.
- So "rectilinear" lenses are "NOT doing what is alleged"; a 35 mm or 50 mm prime "truly shows what things look like".
- The central "hump" in the rectilinear footage is lens distortion.

## Source footage
- "DogCamSport flies to the edge of space 110,000ft on a balloon!" by dogcamsport, YouTube `WwimocU0IIc`, 11:50, 1280x720.
  https://www.youtube.com/watch?v=WwimocU0IIc
- Video description: "The HDMax camera was used on a long arm mount facing back at the main control box. The balloon rises to 110,000ft". Flight by Ed Oates and Marcus Lewer.
- On-screen captions: launch at Wasbeck near Neumünster (Germany); 13,500 m at 34 min; 32,700 m "approaching peak altitude, presently at 107,000 ft" at 158 min.
- So the camera is a Dogcam HDMax action camera, not a 35 mm prime.

## Measurement (quick)
Method: frames extracted with ffmpeg; per column, the row of maximum vertical brightness gradient (Gaussian blur sigma 2 to 3) taken as the horizon; quadratic fit y = a x^2 + b x + c about the frame centre (x = 640). Frame centre row = 360 of 720. Image y increases downward.

| Video time | Horizon row at centre | Shape | Ends minus centre over ±400 px |
|---|---|---|---|
| 2:15 | 533 (below centre) | ends bent up (smile) | 39 px |
| 2:30 | 316 (slightly above centre) | ends bent down (frown) | 12 px |

- Both sunrise frames fit cleanly (traced overlay: `hfit.png`, top two panels).
- The horizon changes from smile to frown depending on its position in the frame. A real horizon cannot do that; barrel distortion does (bows lines below centre into a smile, above centre into a frown).
- Peak-altitude frames (5:45 to 7:15): the quick edge detector was too noisy to quantify (fit scatter 23 to 47 px) because of cloud texture, the haze band and the camera mount in frame. Not yet measured. They need lens correction before any "looks flat" reading.
- `hfit.png` bottom two panels (2:45, 6:15) are bad fits; ignore them.

## Supporting arithmetic given in the reply (not from the footage)
Focal length sets field of view, not projection; 35 mm and 50 mm primes are rectilinear too. A 50 mm frame is the centre crop of a 14 mm frame with the same geometry.
Horizon sag for a level rectilinear camera, horizon dip d = sqrt(2h/R), h = 30 km, R = 6,371 km (d about 5.6 deg); sag = tan d (1/cos(F/2) - 1), as a share of frame width 2 tan(F/2):

| Lens (full frame) | Horizontal FOV | Sag, % of frame width |
|---|---|---|
| 50 mm | 40 deg | about 0.85% |
| 35 mm | 54 deg | about 1.3% |
| 14 mm | 104 deg | about 2.4% |

## Paste-ready reply (already drafted)
> The Dogcam footage was shot on the company's HDMax action camera (per the video's own description), a wide-angle lens with strong barrel distortion, not a 35 mm. You can see it in the sunrise section: at 2:15 the horizon sits low in the frame and bows into a smile; at 2:30 it sits just above centre and bows into a frown. A real horizon can't flip shape depending on where it sits in the frame; a distorting lens does exactly that. So "it looked flat" in that footage tells you about the lens, not the Earth.

## Files in this folder
- `hfit.png`: four frames with detected horizon points (red) and quadratic fit (green); top two valid.
- `six.png`: frames at 2:15, 2:30, 2:45, 3:15, 5:00, 6:15.
- `sheet.png`: contact sheet, one frame every 15 s.
- Video itself not kept here; re-download with `yt-dlp -f "bv*[height<=1080]" -o 'dog.%(ext)s' https://www.youtube.com/watch?v=WwimocU0IIc`.

## Open items
1. Measure the peak-altitude horizon properly: mask the mount and sign, use a colour or haze-band edge, and correct for the HDMax barrel distortion (calibrate from the straight suspension strings or the box edges in frame).
2. If the HDMax lens model / FOV spec can be sourced, cite it.

## Other references found
- clair002 blog analysis of the Dogcam footage: https://clair002.blogspot.com/2017/10/analysis-dogcam-footage-does-proves.html
- flatearth.ws on balloon footage: https://flatearth.ws/high-altitude-balloon
