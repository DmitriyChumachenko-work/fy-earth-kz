"""FengYun Earth catalogue: which products exist for a region, and which time steps."""
from dataclasses import dataclass
from datetime import datetime
from typing import Callable, Iterable, List, Optional
from urllib.parse import quote, urlencode, urlsplit

from .http import fetch

BASE = "https://fyearth.nsmc.org.cn"
REGION = "CentralAsia"  # 45-90 E, 28-56 N: all of Kazakhstan and neighbours


@dataclass(frozen=True)
class Product:
    abbr: str   # short code, e.g. "GCLR"
    code: str   # catalogue id
    name: str   # English name


@dataclass(frozen=True)
class Frame:
    product: str
    time: datetime
    satellite: str
    instrument: str
    map_url: Optional[str]    # map with legend and borders (THEM)
    layer_url: Optional[str]  # bare layer, georeferenced by bbox
    bbox: tuple               # (min_lon, max_lon, min_lat, max_lat)

    @property
    def day(self):
        return self.time.strftime("%Y%m%d")


def absolute(url: Optional[str], base: str = BASE) -> Optional[str]:
    """The API returns paths on other hosts or with spaces; normalise to ``base``."""
    if not url:
        return None
    return base + quote(urlsplit(url).path)


def walk_menu(nodes: Iterable[dict], region: str = REGION) -> List[Product]:
    """Depth-first walk of the menu tree; keep leaf products available for ``region``."""
    found = []
    stack = list(nodes)[::-1]
    while stack:
        node = stack.pop()
        regions = node.get("region") or []
        if (node.get("isFinal") == "1" and node.get("prodName")
                and any(r.get("enName") == region for r in regions)):
            found.append(Product(node["prodName"], node["code"], node.get("enName", "")))
        stack.extend((node.get("children") or [])[::-1])
    return found


def find_products(region: str = REGION, get: Callable = fetch) -> List[Product]:
    return walk_menu(get(BASE + "/service/menu/asia"), region)


def parse_time(value) -> datetime:
    s = "".join(ch for ch in str(value) if ch.isdigit())[:14].ljust(14, "0")
    return datetime.strptime(s, "%Y%m%d%H%M%S")


def parse_frames(product: Product, payload: list, region: str = REGION, last: int = 1) -> List[Frame]:
    frames = []
    for step in (payload or [])[:last]:
        for e in step.get("list") or []:
            if e.get("region") != region:
                continue
            frames.append(Frame(
                product=product.abbr,
                time=parse_time(e.get("strBTime")),
                satellite=str(e.get("strSatID", "")),
                instrument=str(e.get("strInstrument", "")),
                map_url=absolute(e.get("thematicFileName")),
                layer_url=absolute(e.get("oriImgFileName")),
                bbox=tuple(float(e.get(k, "nan")) for k in ("MinLon", "MaxLon", "MinLat", "MaxLat")),
            ))
    return frames


def list_frames(product: Product, last: int = 1, region: str = REGION, get: Callable = fetch) -> List[Frame]:
    q = urlencode({"abbr": product.abbr, "region[]": region, "language": "EN", "code": product.code})
    return parse_frames(product, get(f"{BASE}/service/images/asia?{q}"), region, last)
