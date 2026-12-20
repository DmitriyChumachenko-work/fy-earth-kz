"""Turn a series of Central Asia map frames into a Kazakhstan-scale GIF."""
import os
import re
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont

from .geo import CENTRAL_ASIA, KAZAKHSTAN, BBox, aspect_factor, crop_box

# FengYun Earth "THEM" maps for CentralAsia are 1231x900 px: map area + legend strip below.
LAYOUTS = {(1231, 900): {"map": (53, 102, 1178, 802), "legend": (0, 820, 1231, 900)}}

TITLES = {
    "GCLR": "GeoColor (true colour by day, IR by night)",
    "PRD_EVB0065": "Visible 0.65 um",
    "PRD_EVB1080": "Infrared 10.8 um",
    "PRD_EVB0700": "Water vapour 6.95 um",
    "CLP": "Cloud phase",
    "CTH": "Cloud top height",
    "CTT": "Cloud top temperature",
    "IFOG": "Fog / snow",
    "QPE": "Precipitation estimate",
    "DUST": "Dust RGB",
    "DSD": "Dust mask",
    "LST": "Land surface temperature",
    "AMV": "Atmospheric motion vectors (wind)",
    "VSM": "Soil moisture (FY-3D MWRI)",
}

TS = re.compile(r"_(\d{14})")


def title_for(key: str) -> str:
    for code, title in TITLES.items():
        if f"_{code}_" in key or key.startswith(code):
            return title
    return key


def group_frames(folder: str) -> Dict[str, List[Tuple[datetime, str]]]:
    """Group THEM images by product key (file name without its time stamps)."""
    groups = defaultdict(list)
    for root, _, files in os.walk(folder):
        for name in files:
            if "_THEM" not in name.upper() or not name.lower().endswith((".jpg", ".png")):
                continue
            m = TS.search(name)
            if m:
                key = TS.sub("", name).rsplit(".", 1)[0]
                groups[key].append((datetime.strptime(m.group(1), "%Y%m%d%H%M%S"),
                                    os.path.join(root, name)))
    return {k: sorted(set(v)) for k, v in groups.items()}


def _font(size):
    for name in ("DejaVuSans-Bold.ttf", "arialbd.ttf", "C:/Windows/Fonts/arialbd.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def render(img: Image.Image, title: str, when: Optional[datetime], target: BBox = KAZAKHSTAN,
           width: int = 900, utc_offset: int = 5, source_bbox: BBox = CENTRAL_ASIA) -> Image.Image:
    img = img.convert("RGB")
    layout = LAYOUTS.get(img.size, {"map": (0, 0, *img.size), "legend": None})
    crop = img.crop(crop_box(layout["map"], source_bbox, target))
    height = round(crop.height * aspect_factor(target) * width / crop.width)
    parts = [crop.resize((width, height), Image.LANCZOS)]
    if layout["legend"]:
        leg = img.crop(layout["legend"])
        parts.append(leg.resize((width, round(leg.height * width / leg.width)), Image.LANCZOS))
    out = Image.new("RGB", (width, sum(p.height for p in parts)), "white")
    y = 0
    for p in parts:
        out.paste(p, (0, y))
        y += p.height
    label = f"FengYun  {title}"
    if when:
        local = when + timedelta(hours=utc_offset)
        label += f"   {when:%Y-%m-%d %H:%M} UTC ({local:%H:%M} UTC+{utc_offset})"
    draw = ImageDraw.Draw(out)
    font = _font(max(12, width // 50))
    box = draw.textbbox((10, 8), label, font=font)
    draw.rectangle((box[0] - 6, box[1] - 4, box[2] + 6, box[3] + 4), fill="black")
    draw.text((10, 8), label, font=font, fill="white")
    return out


def build_gif(items: List[Tuple[datetime, str]], out_path: str, title: str,
              ms: int = 300, hold_last: int = 5, **render_kw) -> int:
    frames = []
    for when, path in items:
        with Image.open(path) as im:
            frames.append(render(im, title, when, **render_kw)
                          .quantize(colors=256, method=Image.MEDIANCUT, dither=Image.NONE))
    if len(frames) < 2:
        return 0
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    durations = [ms] * (len(frames) - 1) + [ms * hold_last]
    frames[0].save(out_path, save_all=True, append_images=frames[1:],
                   duration=durations, loop=0, optimize=True)
    return len(frames)
