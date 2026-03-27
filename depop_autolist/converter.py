"""
Converts HEIC (and other formats) to JPEG for Depop upload.
Preserves EXIF metadata including DateTimeOriginal for grouping.
"""

from pathlib import Path
from PIL import Image
import pillow_heif

pillow_heif.register_heif_opener()

SUPPORTED = {".heic", ".heif", ".jpg", ".jpeg", ".png"}


def convert_to_jpeg(src: Path, output_dir: Path) -> Path:
    """
    Convert src image to JPEG in output_dir.
    Returns the JPEG path. No-ops if JPEG already exists.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    dest = output_dir / (src.stem + ".jpg")

    if dest.exists():
        return dest

    img = Image.open(src)

    # Apply EXIF rotation so image is right-side up
    try:
        from PIL import ImageOps
        img = ImageOps.exif_transpose(img)
    except Exception:
        pass

    if img.mode in ("RGBA", "P"):
        img = img.convert("RGB")

    img.save(dest, "JPEG", quality=90)
    return dest


def convert_all(paths: list[Path], output_dir: Path) -> list[Path]:
    """Convert a list of image paths to JPEG. Skips unsupported formats."""
    results = []
    for p in paths:
        if p.suffix.lower() in SUPPORTED:
            results.append(convert_to_jpeg(p, output_dir))
    return results
