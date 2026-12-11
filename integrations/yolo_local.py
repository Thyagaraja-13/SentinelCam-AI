"""Optional CPU inference on one synthetic frame using your trusted local weights."""
import argparse
import json
from pathlib import Path


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("weights",type=Path)
    parser.add_argument("fixture",type=Path)
    parser.add_argument("tick",type=int)
    args=parser.parse_args()
    try:
        from ultralytics import YOLO
        if not args.weights.is_file() or args.weights.suffix != ".pt":
            raise ValueError("Supply a trusted, already-downloaded .pt model")
        frame=args.fixture/"frames"/f"{args.tick:05d}.png"
        if not frame.is_file():
            raise ValueError("No frame at this tick")
        model=YOLO(str(args.weights.resolve()))
        result=model.predict(source=str(frame),device="cpu",verbose=False,save=False)[0]
        print(json.dumps([{"class":result.names[int(box.cls.item())],"confidence":float(box.conf.item()),
                           "xyxy":box.xyxy[0].tolist()} for box in result.boxes],indent=2))
    except (ImportError,OSError,ValueError,RuntimeError) as err:
        parser.exit(1,f"Inference error: {err}\n")


if __name__=="__main__":
    main()
