import csv
from datetime import datetime

import pytest
from PIL import Image

from fy_earth_kz import catalog
from fy_earth_kz.animate import build_gif, group_frames, render, title_for
from fy_earth_kz.download import download, plan, write_index
from fy_earth_kz.geo import CENTRAL_ASIA, KAZAKHSTAN, BBox, aspect_factor, crop_box

MENU = [{"children": [
    {"isFinal": "1", "prodName": "GCLR", "code": "1", "enName": "GeoColor",
     "region": [{"enName": "CentralAsia"}]},
    {"isFinal": "1", "prodName": "SST", "code": "2", "enName": "Sea temp",
     "region": [{"enName": "EastAsia"}]},
    {"children": [{"isFinal": "1", "prodName": "CTH", "code": "3", "enName": "Cloud top",
                   "region": [{"enName": "CentralAsia"}]}]},
]}]

ENTRY = {"region": "CentralAsia", "strBTime": "20261204064500", "strSatID": "FY4B",
         "strInstrument": "AGRI", "MinLon": 45, "MaxLon": 90, "MinLat": 28, "MaxLat": 56,
         "thematicFileName": "http://other.host/data/a b/X_20261204064500_THEM_EN.jpg",
         "oriImgFileName": "/data/X_20261204064500_X.png"}


def test_walk_menu_keeps_region_leaves_in_order():
    assert [p.abbr for p in catalog.walk_menu(MENU)] == ["GCLR", "CTH"]


def test_absolute_rewrites_host_and_quotes():
    assert catalog.absolute("http://x/y/a b.jpg") == catalog.BASE + "/y/a%20b.jpg"
    assert catalog.absolute(None) is None


def test_parse_frames_filters_region_and_limits_steps():
    other = dict(ENTRY, region="EastAsia")
    payload = [{"list": [ENTRY, other]}, {"list": [ENTRY]}]
    p = catalog.Product("GCLR", "1", "GeoColor")
    frames = catalog.parse_frames(p, payload, last=1)
    assert len(frames) == 1
    f = frames[0]
    assert f.time == datetime(2026, 12, 4, 6, 45) and f.day == "20261204"
    assert f.bbox == (45.0, 90.0, 28.0, 56.0)
    assert f.map_url.endswith("/data/a%20b/X_20261204064500_THEM_EN.jpg")


def test_list_frames_uses_injected_getter():
    seen = []
    def fake(url, **kw):
        seen.append(url)
        return [{"list": [ENTRY]}]
    frames = catalog.list_frames(catalog.Product("GCLR", "1", ""), get=fake)
    assert len(frames) == 1 and "abbr=GCLR" in seen[0]


def test_crop_box_and_errors():
    box = crop_box((0, 0, 450, 280), CENTRAL_ASIA, BBox(50, 60, 40, 50))
    assert box == (50, 60, 150, 160)
    with pytest.raises(ValueError):
        crop_box((0, 0, 10, 10), CENTRAL_ASIA, BBox(40, 60, 40, 50))


def test_aspect_factor():
    assert aspect_factor(BBox(0, 1, -1, 1)) == pytest.approx(1.0)
    assert aspect_factor(KAZAKHSTAN) == pytest.approx(1.48, abs=0.01)


def test_plan_download_resume_and_index(tmp_path):
    f = catalog.parse_frames(catalog.Product("GCLR", "1", ""), [{"list": [ENTRY]}])[0]
    jobs = plan([f], str(tmp_path), "both")
    assert len(jobs) == 2 and all("20261204" in p for _, p in jobs)
    calls = []
    def fake(url, as_json=False):
        calls.append(url)
        if url.endswith(".png"):
            raise OSError("boom")
        return b"img"
    r = download(jobs, threads=2, get=fake)
    assert r == {"ok": 1, "skip": 0, "error": 1}
    r2 = download(jobs, threads=2, get=fake)
    assert r2["skip"] == 1 and not list(tmp_path.rglob("*.part"))
    write_index([f], str(tmp_path / "index.csv"))
    rows = list(csv.reader(open(tmp_path / "index.csv", encoding="utf-8")))
    assert rows[1][0] == "GCLR" and rows[1][-1] == "X_20261204064500_X.png"


def _fake_them(path, colour):
    im = Image.new("RGB", (1231, 900), "white")
    im.paste(Image.new("RGB", (1125, 700), colour), (53, 102))
    im.save(path)


def test_render_crops_stretches_and_adds_legend(tmp_path):
    p = tmp_path / "a.png"
    _fake_them(p, (0, 0, 255))
    out = render(Image.open(p), "t", datetime(2026, 12, 4, 6, 45), width=430)
    map_h = round((17 / 28 * 700) / (43 / 45 * 1125) * 430 * aspect_factor(KAZAKHSTAN))
    legend_h = round(80 * 430 / 1231)
    assert out.size == (430, map_h + legend_h)
    assert out.getpixel((200, map_h // 2)) == (0, 0, 255)


def test_group_and_build_gif(tmp_path):
    src = tmp_path / "frames" / "20261204"
    src.mkdir(parents=True)
    for i, c in enumerate([(255, 0, 0), (0, 255, 0), (0, 0, 255)]):
        _fake_them(src / f"FY4B_AGRI_L2_GCLR_NULL_2026120406{i}000_CentralAsia_THEM_EN.png", c)
    (src / "ignored_X.png").write_bytes(b"")
    groups = group_frames(str(tmp_path / "frames"))
    assert len(groups) == 1
    key, items = next(iter(groups.items()))
    assert title_for(key).startswith("GeoColor") and len(items) == 3
    out = tmp_path / "anim" / "g.gif"
    assert build_gif(items, str(out), "GeoColor", width=200) == 3
    assert Image.open(out).n_frames == 3
    assert build_gif(items[:1], str(tmp_path / "one.gif"), "x") == 0
