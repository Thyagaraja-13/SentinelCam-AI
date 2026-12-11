"""Make local recordings, independent truth labels and synthetic security records."""
import json
from pathlib import Path
import numpy as np
from .common import write_csv, write_json, manifest
from .flight import trajectory
from .vision import reference, scene

TELEMETRY = ["time_s","sequence","gps_e","gps_n","navic_e","navic_n","altitude_m",
             "baro_m","speed_mps","battery_pct","phase"]
TRUTH = ["tick","time_s","blocked","truth_e","truth_n","truth_u"]


def generate(root, cfg, scenario="mixed"):
    if scenario not in ("mixed", "control"):
        raise ValueError("Unknown scenario")
    root = Path(root)
    (root/"frames").mkdir()
    fps, seconds, seed = cfg["fps"], cfg["seconds"], cfg["seed"]
    base = reference(seed)
    base.save(root/"empty-pad.png")
    rng = np.random.default_rng(seed)
    mixed = scenario == "mixed"
    truth, telemetry, frames = [], [], []
    for tick in range(seconds*fps+1):
        t = tick/fps
        blocked = mixed and (12 <= t < 19 or 28 <= t < 35)
        e,n,u,phase = trajectory(t, seconds)
        truth.append(dict(zip(TRUTH,[tick,t,int(blocked),e,n,u])))
        if not (mixed and 27 <= t < 34):
            frame = scene(base, t, blocked, 33 if 20 <= t < 24 else 0, seed)
            name = f"frames/{tick:05d}.png"
            frame.save(root/name)
            frames.append({"tick":tick,"file":name})
        if tick % fps or (mixed and 40 <= t < 46):
            continue
        gp, na = rng.normal([e,n],3.), rng.normal([e,n],2.5)
        has_gps = not (mixed and 20 <= t < 30)
        altitude = u + rng.normal(0,.15)
        baro = u + rng.normal(0,.25) + (8 if mixed and 50 <= t < 54 else 0)
        speed = 500/(.74*seconds) if phase == "cruise" else 0
        values = [t,int(t),*(gp.round(5) if has_gps else ["",""]),*na.round(5),
                  round(altitude,3),round(baro,3),round(speed,3),round(100-0.24*t,2),phase]
        telemetry.append(dict(zip(TELEMETRY, values)))
    records = [(4,"viewer","success"),(9,"operator","failure"),(10,"operator","success")]
    if mixed:
        records += [(22,"viewer","failure"),(23,"viewer","failure"),(24,"viewer","failure")]
    with (root/"auth.jsonl").open("w",encoding="utf-8") as f:
        for i,(t,user,result) in enumerate(records):
            f.write(json.dumps(dict(id=i,time_s=t,user=user,result=result))+"\n")
    write_csv(root/"frames.csv",frames,["tick","file"])
    write_csv(root/"telemetry.csv",telemetry,TELEMETRY)
    write_csv(root/"truth.csv",truth,TRUTH)
    write_json(root/"fixture.json",{"format":1,"source":"synthetic","scenario":scenario,"config":cfg})
    write_json(root/"manifest.json",manifest(root))
