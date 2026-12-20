"""Pixel <-> lon/lat for plate carree images, crops and aspect correction."""
import math
from dataclasses import dataclass


@dataclass(frozen=True)
class BBox:
    min_lon: float
    max_lon: float
    min_lat: float
    max_lat: float

    @classmethod
    def parse(cls, text: str) -> "BBox":
        a, b, c, d = (float(x) for x in text.split(","))
        return cls(a, b, c, d)

    def contains(self, other: "BBox") -> bool:
        return (self.min_lon <= other.min_lon and other.max_lon <= self.max_lon
                and self.min_lat <= other.min_lat and other.max_lat <= self.max_lat)


CENTRAL_ASIA = BBox(45.0, 90.0, 28.0, 56.0)
KAZAKHSTAN = BBox(45.5, 88.5, 39.0, 56.0)


def crop_box(map_px, image_bbox: BBox, target: BBox):
    """Pixel box (left, top, right, bottom) of ``target`` inside a map drawn in ``map_px``
    (left, top, right, bottom) that covers ``image_bbox`` in equirectangular projection."""
    if not image_bbox.contains(target):
        raise ValueError("target bbox lies outside the image")
    x0, y0, x1, y1 = map_px
    sx = (x1 - x0) / (image_bbox.max_lon - image_bbox.min_lon)
    sy = (y1 - y0) / (image_bbox.max_lat - image_bbox.min_lat)
    return (round(x0 + (target.min_lon - image_bbox.min_lon) * sx),
            round(y0 + (image_bbox.max_lat - target.max_lat) * sy),
            round(x0 + (target.max_lon - image_bbox.min_lon) * sx),
            round(y0 + (image_bbox.max_lat - target.min_lat) * sy))


def aspect_factor(bbox: BBox) -> float:
    """Vertical stretch so a lat/lon grid looks right at the box's middle latitude.
    At 47.5 N a degree of longitude is only ~0.67 of a degree of latitude, so without this
    Kazakhstan appears squashed."""
    return 1.0 / math.cos(math.radians((bbox.min_lat + bbox.max_lat) / 2))
