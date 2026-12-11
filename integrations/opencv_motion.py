"""Optional OpenCV motion study on the PNG sequence from a generated fixture."""
import argparse
import csv
from pathlib import Path


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture",type=Path)
    args=parser.parse_args()
    try:
        import cv2
        previous=None
        previous_tick=None
        with (args.fixture/"frames.csv").open(newline="",encoding="utf8") as f:
            print("tick,motion_pixels")
            for row in csv.DictReader(f):
                tick=int(row["tick"])
                image=cv2.imread(str(args.fixture/"frames"/f"{tick:05d}.png"),cv2.IMREAD_GRAYSCALE)
                if image is None:
                    raise ValueError("Missing frame")
                image=cv2.GaussianBlur(image,(3,3),0)
                if previous is not None and tick==previous_tick+1:
                    mask=cv2.threshold(cv2.absdiff(image,previous),18,255,cv2.THRESH_BINARY)[1]
                    print(f"{tick},{cv2.countNonZero(mask)}")
                previous,previous_tick=image,tick
    except (ImportError,KeyError,OSError,ValueError) as err:
        parser.exit(1,f"Input error: {err}\n")


if __name__=="__main__":
    main()
