# fy-earth-kz

**Weather-satellite animations of Kazakhstan from FengYun-4B, in two commands.**

China's [FengYun Earth](https://fyearth.nsmc.org.cn) portal (NSMC/CMA) publishes ready-made
products from the geostationary FY-4B (AGRI imager, every 15 minutes) and the polar FY-3
satellites, with no registration. This tool finds every product available for the
*Central Asia* window (45–90° E, 28–56° N), downloads the latest time steps in parallel and
turns them into GIF animations cropped and scaled for Kazakhstan.

![FY-4B GeoColor over Kazakhstan, 20 Dec 2026, 04:15-08:00 UTC](docs/geocolor_kz.gif)

*FY-4B GeoColor, 20 December 2026, 16 frames at 15-minute steps. Made with `fy-earth download --last 16 --only GCLR,DUST` and `fy-earth animate --width 640`.*

<details><summary>Dust RGB for the same morning</summary>

![FY-4B Dust RGB over Kazakhstan](docs/dust_rgb_kz.gif)
</details>

## What you can watch
GeoColor true colour, visible and infrared channels, water vapour, cloud phase, cloud-top
height and temperature, fog/snow, precipitation estimate (QPE), dust RGB and dust mask,
land-surface temperature (incl. ≥40 °C / ≥50 °C hot spots), atmospheric motion vectors and
FY-3D soil moisture. Run `fy-earth products` for the live list.

Typical uses: tracking dust storms and convection across the steppe, explaining weather
events with a picture, quick-look context before ordering high-resolution imagery, teaching.

## Install
```bash
pip install "fy-earth-kz @ git+https://github.com/DmitriyChumachenko-work/fy-earth-kz"
```
Only dependency: Pillow. Downloading uses the standard library.

## Quick start
```bash
fy-earth products                              # what is available right now
fy-earth download --last 24 --only GCLR,DUST   # last 24 steps (~6 h of FY-4B)
fy-earth animate                               # frames/ -> animations/*.gif
```
- `--kind layer` also saves bare layers without legend; their extent is in `frames/index.csv`,
  so they can be georeferenced in QGIS.
- `--bbox 66,80,40,47` animates any sub-window instead of the whole country
  (e.g. the Aral–Balkhash belt); `--utc-offset` sets the local time in the caption.
- Downloads resume: existing files are skipped and partial files never keep the final name.

## How it works
1. `catalog` walks the portal's product menu and keeps leaf products offered for the region.
2. `download` fetches map images with a thread pool into `frames/<YYYYMMDD>/`.
3. `animate` crops the target box out of the equirectangular map, stretches it vertically by
   1/cos(mid-latitude) so the country is not squashed (≈1.48 at 47.5° N), keeps the legend
   strip and writes a looping GIF with a UTC + local time caption.

## Notes
- Imagery © National Satellite Meteorological Center (NSMC), China Meteorological
  Administration. Credit the source when you publish animations.
- Be gentle with a free service: keep `--threads` modest.
- The portal's API is undocumented and may change; `catalog.py` is the one place to adapt.

## Development
```bash
pip install -e .[test] && pytest -q
```
Tests run offline with a fake catalogue and synthetic images. Checked against the live portal on 2026-12-20: 32 products listed for Central Asia, 32/32 frames downloaded.

MIT licence.
