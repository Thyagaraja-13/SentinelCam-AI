"""Inspect a consented local image. Report EXIF tag names without exposing GPS values."""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image, ExifTags


def audit(path):
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    with Image.open(path) as im:
        tags = sorted(ExifTags.TAGS.get(i, str(i)) for i in im.getexif())
        return {"sha256": digest, "width": im.width, "height": im.height,
                "format": im.format, "exif_tag_names": tags, "gps_tag_present": "GPSInfo" in tags}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(audit(args.image), indent=2))
    except (OSError, ValueError) as error:
        parser.exit(1, f"Input error: {error}\n")
