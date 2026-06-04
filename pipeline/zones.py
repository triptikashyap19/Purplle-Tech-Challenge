from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Zone:
    zone_id: str
    polygon: list[list[float]]
    sku_zone: str | None = None


@dataclass
class CameraConfig:
    camera_id: str
    camera_type: str
    clip_path: str
    entry_line: list[list[float]] | None = None
    direction_in: str = "down"
    zones: list[Zone] | None = None
    queue_roi: list[list[float]] | None = None


@dataclass
class StoreConfig:
    store_id: str
    cameras: list[CameraConfig]
    staff_uniform_hsv: dict | None = None


def load_store_layout(path: Path) -> list[StoreConfig]:
    with path.open() as f:
        data = json.load(f)
    stores = []
    for s in data["stores"]:
        cameras = []
        for cam in s["cameras"]:
            zones = [Zone(z["zone_id"], z["polygon"], z.get("sku_zone")) for z in cam.get("zones", [])]
            cameras.append(
                CameraConfig(
                    camera_id=cam["camera_id"],
                    camera_type=cam["type"],
                    clip_path=cam["clip_path"],
                    entry_line=cam.get("entry_line"),
                    direction_in=cam.get("direction_in", "down"),
                    zones=zones or None,
                    queue_roi=cam.get("queue_roi"),
                )
            )
        stores.append(StoreConfig(s["store_id"], cameras, s.get("staff_uniform_hsv")))
    return stores


def point_in_polygon(x: float, y: float, polygon: list[list[float]]) -> bool:
    n = len(polygon)
    inside = False
    j = n - 1
    for i in range(n):
        xi, yi = polygon[i]
        xj, yj = polygon[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi + 1e-9) + xi):
            inside = not inside
        j = i
    return inside


def line_crossed(prev, curr, line, direction: str) -> str | None:
    line_y = (line[0][1] + line[1][1]) / 2
    py, cy = prev[1], curr[1]
    if direction == "down":
        if py < line_y <= cy:
            return "in"
        if py >= line_y > cy:
            return "out"
    return None
