"""Create an accelerated, labelled GIF of a real replay export. Requires Pillow."""
import argparse
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def font(size):
    try:
        return ImageFont.truetype("DejaVuSans.ttf", size)
    except OSError:
        return ImageFont.load_default()


def render(run_dir, path):
    if path.exists():
        raise ValueError("Choose a new GIF output path")
    run=json.loads((run_dir/"run.json").read_text(encoding="utf-8"))
    frames=[]
    for s in run["samples"][::run["config"]["fps"]]:
        sheet=Image.new("RGB",(660,348),"#132029")
        pen=ImageDraw.Draw(sheet)
        pen.text((16,10),"SentinelCam AI   /   Medical delivery",fill="#e7f2ed",font=font(20))
        pen.text((16,39),f"SYNTHETIC REPLAY    {s['t']:05.1f} s",fill="#8cd6b8",font=font(13))
        if s["frame"]:
            with Image.open(run_dir/s["frame"]) as im:
                sheet.paste(im.convert("RGB").resize((442,250),Image.Resampling.NEAREST),(16,69))
        if s["box"]:
            x,y,x2,y2=s["box"]
            pen.rectangle((16+x*442/240,69+y*250/136,16+(x2+1)*442/240,69+(y2+1)*250/136),outline="#ffc475",width=3)
        if not s["camera_ok"]:
            pen.rectangle((16,250,458,319),fill="#36454a")
            pen.text((26,264),"Last frame · camera stale",font=font(18),fill="#ffe0a8")
        for j,(title,value) in enumerate([("LANDING AREA",s["area"]),("CAMERA","fresh" if s["camera_ok"] else "stale"),
                                           ("TELEMETRY","fresh" if s["telemetry_ok"] else "stale"),
                                           ("FLIGHT PHASE",s["telemetry"]["phase"] if s["telemetry"] else "unknown")]):
            pen.text((477,72+j*58),title,fill="#adbec5",font=font(12))
            pen.text((477,89+j*58),value.upper(),fill="#ffca8d" if value in ("unknown","blocked","stale") else "#a3e4cc",font=font(18))
        frames.append(sheet)
    frames[0].save(path,save_all=True,append_images=frames[1:],loop=0,duration=120,optimize=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    try:
        render(args.run,args.output)
    except (OSError,ValueError,KeyError) as err:
        parser.exit(1,f"Render error: {err}\n")
