"""Fetch FengYun Earth products for Central Asia and animate them at country scale."""
from .catalog import Frame, Product, find_products, list_frames
from .geo import BBox, crop_box, aspect_factor
from .animate import build_gif

__all__ = ["Frame", "Product", "find_products", "list_frames", "BBox", "crop_box",
           "aspect_factor", "build_gif"]
__version__ = "0.1.0"
