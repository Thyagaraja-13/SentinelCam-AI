"""Read-only inventory of the Python and resources available for the core project."""
import importlib.metadata
import json
import os
import platform
import shutil
import sys
from pathlib import Path


def inspect():
    packages = {}
    for name in ("numpy", "Pillow"):
        try:
            packages[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            packages[name] = None
    return {"python": platform.python_version(), "supported_python": sys.version_info >= (3, 11),
            "inside_venv": sys.prefix != sys.base_prefix, "architecture": platform.machine(),
            "logical_cpus_visible": os.cpu_count(), "free_project_disk_gib": round(shutil.disk_usage(Path.cwd()).free / 2**30, 2),
            "git_available": shutil.which("git") is not None, "packages": packages}


if __name__ == "__main__":
    print(json.dumps(inspect(), indent=2))
