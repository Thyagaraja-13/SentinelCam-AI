"""Export valid local-position estimates from an existing PX4 SITL .ulg file."""
import argparse
import csv
import math
from pathlib import Path


def positions(data):
    first = None
    for stamp, north, east, down, xy_ok, z_ok in zip(
        *(data[k] for k in ("timestamp","x","y","z","xy_valid","z_valid")), strict=True
    ):
        if first is None:
            first = int(stamp)
        if xy_ok and z_ok and all(math.isfinite(v) for v in (east,north,down)):
            yield ((int(stamp)-first)/1e6, float(east), float(north), -float(down))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        from pyulog import ULog
        data = ULog(str(args.log), ["vehicle_local_position"]).get_dataset("vehicle_local_position").data
        rows = list(positions(data))
        if not rows:
            raise ValueError("No valid local position samples")
        with args.output.open("x", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(["time_s","east_m","north_m","up_m"])
            writer.writerows(rows)
        print(f"Exported {len(rows)} estimator samples.")
    except (ImportError, OSError, ValueError, KeyError, IndexError) as error:
        parser.exit(1, f"Export error: {error}\n")
