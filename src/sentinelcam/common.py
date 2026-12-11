"""Shared file formats, integrity checks and atomic output publication."""
import csv
import hashlib
import json
import math
import shutil
import tempfile
from contextlib import contextmanager
from pathlib import Path

PACKAGE = Path(__file__).resolve().parent


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, data):
    Path(path).write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def write_csv(path, rows, columns):
    with Path(path).open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def table(path):
    with Path(path).open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def config(overrides=None):
    data = read_json(PACKAGE / "defaults.json")
    if overrides is not None:
        if not isinstance(overrides, dict) or set(overrides) - data.keys():
            raise ValueError("Configuration must be an object containing only documented keys.")
        data.update(overrides)
    ranges = {"fps": (1, 12), "seconds": (60, 180), "seed": (0, 2**32-1),
              "camera_timeout_s": (0.1, 10), "telemetry_timeout_s": (0.1, 10),
              "login_window_s": (1, 60), "failed_login_limit": (1, 20)}
    for key, (lo, hi) in ranges.items():
        value = data[key]
        if type(value) not in (int, float) or not math.isfinite(value) or not lo <= value <= hi:
            raise ValueError(f"{key} must be in [{lo}, {hi}]")
        if key in {"fps", "seconds", "seed", "failed_login_limit"} and type(value) is not int:
            raise ValueError(f"{key} must be an integer")
    return data


@contextmanager
def new_directory(path):
    """Publish a complete directory on success. Reserve each destination for one writer."""
    path = Path(path).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    lock = path.with_name(f".{path.name}.lock")
    try:
        lock.mkdir()
    except FileExistsError as exc:
        raise ValueError(f"Another writer or interrupted run holds {lock}") from exc
    staging = None
    try:
        if path.exists():
            raise ValueError(f"Destination already exists: {path}. Choose a new directory.")
        staging = Path(tempfile.mkdtemp(prefix=".sentinel-", dir=path.parent))
        yield staging
        staging.rename(path)
    finally:
        if staging and staging.exists():
            shutil.rmtree(staging)
        lock.rmdir()


def checksum(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def manifest(root):
    root = Path(root)
    entries = sorted(root.rglob("*"))
    if any(p.is_symlink() for p in entries):
        raise ValueError("Symbolic links are outside the fixture format")
    return {p.relative_to(root).as_posix(): checksum(p) for p in entries
            if p.is_file() and p != root / "manifest.json"}


def verify(root):
    root = Path(root)
    expected, actual = read_json(root / "manifest.json"), manifest(root)
    differences = [key for key in sorted(set(expected) | set(actual)) if expected.get(key) != actual.get(key)]
    if differences:
        raise ValueError("Changed, added or missing files: " + ", ".join(differences[:8]))
    return len(actual)
