"""
Groups photos into per-item batches for listing creation.

Two strategies:
- burst: groups by EXIF timestamp gap (recommended)
- sequential: groups by fixed photo count
"""

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from PIL import Image
from PIL.ExifTags import TAGS


@dataclass
class PhotoGroup:
    group_id: str           # stem of first photo e.g. "IMG_5399"
    photos: list[Path]      # ordered JPEG paths
    shot_at: datetime       # EXIF timestamp of first photo (or file mtime)


def _exif_datetime(path: Path) -> datetime:
    """Extract DateTimeOriginal from EXIF, fall back to file mtime."""
    try:
        img = Image.open(path)
        exif = img._getexif()
        if exif:
            for tag_id, val in exif.items():
                if TAGS.get(tag_id) == "DateTimeOriginal":
                    return datetime.strptime(val, "%Y:%m:%d %H:%M:%S")
    except Exception:
        pass
    return datetime.fromtimestamp(path.stat().st_mtime)


def group_by_burst(photos: list[Path], gap_seconds: int) -> list[PhotoGroup]:
    """
    Group photos by time gap between consecutive shots.
    A gap > gap_seconds signals a new item.
    """
    if not photos:
        return []

    photos = sorted(photos, key=lambda p: _exif_datetime(p))
    groups: list[PhotoGroup] = []
    current: list[Path] = [photos[0]]
    current_time = _exif_datetime(photos[0])

    for photo in photos[1:]:
        t = _exif_datetime(photo)
        if (t - current_time).total_seconds() > gap_seconds:
            groups.append(PhotoGroup(
                group_id=current[0].stem,
                photos=current,
                shot_at=_exif_datetime(current[0]),
            ))
            current = []
        current.append(photo)
        current_time = t

    if current:
        groups.append(PhotoGroup(
            group_id=current[0].stem,
            photos=current,
            shot_at=_exif_datetime(current[0]),
        ))

    return groups


def group_sequential(photos: list[Path], min_size: int, max_size: int) -> list[PhotoGroup]:
    """
    Group photos into fixed-size batches.
    """
    photos = sorted(photos, key=lambda p: p.stem)
    groups: list[PhotoGroup] = []
    i = 0
    while i < len(photos):
        batch = photos[i:i + max_size]
        if len(batch) >= min_size:
            groups.append(PhotoGroup(
                group_id=batch[0].stem,
                photos=batch,
                shot_at=_exif_datetime(batch[0]),
            ))
        i += max_size
    return groups


def group_photos(
    photos: list[Path],
    strategy: str = "burst",
    gap_seconds: int = 90,
    min_size: int = 2,
    max_size: int = 6,
) -> list[PhotoGroup]:
    if strategy == "burst":
        return group_by_burst(photos, gap_seconds)
    return group_sequential(photos, min_size, max_size)
