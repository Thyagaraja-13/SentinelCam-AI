"""Synchronise image observations, receiver estimates and security events on a replay clock."""
import json
import math
import shutil
import time
from pathlib import Path

import numpy as np
from PIL import Image
from .common import config, manifest, read_json, table, verify, write_csv, write_json
from .flight import PositionFilter, fuse, optional_pair, rms
from .security import LoginWindow, sensor_disagreement
from .vision import AreaModel, HEIGHT, WIDTH

INCIDENT = ["time_s","source","kind","detail"]


def number(value):
    value = float(value)
    if not math.isfinite(value):
        raise ValueError("Expected a finite numerical measurement")
    return value


def by_integer(rows, key, maximum):
    result = {}
    last = -1
    for row in rows:
        n = number(row[key])
        if not n.is_integer() or not last < n <= maximum:
            raise ValueError(f"{key} must be increasing, unique and within the recording")
        last = int(n)
        result[last] = row
    return result


def image_array(path):
    with Image.open(path) as image:
        if image.size != (WIDTH, HEIGHT):
            raise ValueError(f"Expected {WIDTH} by {HEIGHT} image in {path.name}")
        return np.asarray(image.convert("RGB"))


def ratio(num, den):
    return round(num/den,5) if den else None


def classification(states, truth):
    tp=tn=fp=fn=unknown=0
    blocked_count=0
    for state,label in zip(states,truth,strict=True):
        blocked_count += label
        if state == "unknown":
            unknown += 1
        elif state == "blocked" and label:
            tp += 1
        elif state == "blocked":
            fp += 1
        elif label:
            fn += 1
        else:
            tn += 1
    # Recall counts a missing decision on an obstructed tick as an undetected obstruction.
    return {"tp":tp,"tn":tn,"fp":fp,"false_clear_ticks":fn,"unknown_ticks":unknown,
            "precision":ratio(tp,tp+fp),"recall_all_blocked":ratio(tp,blocked_count),
            "f1_all_blocked":ratio(2*tp,tp+fp+blocked_count),
            "false_clear_rate":ratio(fn,blocked_count),"unknown_rate":ratio(unknown,len(states)),
            "false_positive_rate_known_negatives":ratio(fp,tn+fp)}


def replay(source, output):
    source,output = Path(source), Path(output)
    verify(source)
    meta = read_json(source/"fixture.json")
    if meta.get("source") != "synthetic" or meta.get("format") != 1:
        raise ValueError("Expected SentinelCam synthetic fixture format 1")
    cfg = config(meta["config"])
    fps,seconds = cfg["fps"],cfg["seconds"]
    ticks = seconds*fps
    frames = by_integer(table(source/"frames.csv"),"tick",ticks)
    measurements = by_integer(table(source/"telemetry.csv"),"time_s",seconds)
    with (source/"auth.jsonl").open(encoding="utf-8") as stream:
        records = sorted([json.loads(line) for line in stream if line.strip()],key=lambda r:number(r["time_s"]))
    model = AreaModel()
    base = image_array(source/"empty-pad.png")
    filter_ = PositionFilter()
    auth = LoginWindow(cfg["login_window_s"],cfg["failed_login_limit"])
    rec_index=0
    snapshot,incidents,fixes,timings=[],[],[],[]
    last_camera=last_tele=None
    camera_file=tele=None
    detected=crude="unknown"
    confidence=bbox=None
    previous={}
    previous_seq=None

    def event(t,source_name,kind,detail):
        incidents.append(dict(zip(INCIDENT,[t,source_name,kind,detail])))

    def transition(t,source_name,kind,value):
        if previous.get(kind) != value:
            event(t,source_name,kind,value)
            previous[kind]=value

    (output/"frames").mkdir()
    for tick in range(ticks+1):
        t=tick/fps
        if tick in frames:
            name=frames[tick]["file"]
            if name != f"frames/{tick:05d}.png":
                raise ValueError("Invalid frame path or mismatched frame number")
            arr=image_array(source/name)
            start=time.perf_counter()
            detected,confidence,bbox,crude=model.detect(arr,base)
            timings.append((time.perf_counter()-start)*1000)
            shutil.copyfile(source/name,output/name)
            last_camera,camera_file=t,name
        if tick % fps == 0 and int(t) in measurements:
            row=measurements[int(t)]
            sequence=number(row["sequence"])
            if not sequence.is_integer() or sequence < 0 or (previous_seq is not None and sequence <= previous_seq):
                raise ValueError("Non-increasing or invalid telemetry sequence")
            if previous_seq is not None and sequence > previous_seq+1:
                event(t,"telemetry","sequence_gap",f"{int(sequence-previous_seq-1)} reports missing")
            previous_seq=sequence
            gps,navic=optional_pair(row,"gps"),optional_pair(row,"navic")
            fused,var=fuse(gps,navic)
            filtered=filter_.update(t,fused,var)
            def pair(x):
                return np.asarray(x).round(5).tolist() if x is not None else None
            tele={"time_s":t,"gps":pair(gps),"navic":pair(navic),"fused":pair(fused),"kf":pair(filtered),
                  "alt":number(row["altitude_m"]),"speed":number(row["speed_mps"]),
                  "baro":number(row["baro_m"]),"battery":number(row["battery_pct"]),"phase":row["phase"]}
            fixes.append(tele)
            last_tele=t
            transition(t,"avionics","altitude_agreement","mismatch" if sensor_disagreement(tele["alt"],tele["baro"]) else "consistent")
            transition(t,"navigation","gps","available" if gps is not None else "unavailable")
        cam_ok=last_camera is not None and t-last_camera < cfg["camera_timeout_s"]
        tel_ok=last_tele is not None and t-last_tele < cfg["telemetry_timeout_s"]
        state=detected if cam_ok else "unknown"
        transition(t,"camera","camera_health","fresh" if cam_ok else "stale")
        transition(t,"telemetry","telemetry_health","fresh" if tel_ok else "stale")
        transition(t,"vision","area",state)
        while rec_index<len(records) and number(records[rec_index]["time_s"])<=t:
            rec=records[rec_index]
            if auth.add(rec):
                event(t,"security","login_burst",f"{cfg['failed_login_limit']} failed sign-ins for {rec['user']}")
            rec_index+=1
        snapshot.append({"t":t,"frame":camera_file,"frame_time":last_camera,"camera_ok":cam_ok,
                         "telemetry_ok":tel_ok,"area":state,"baseline":crude,"box":bbox if cam_ok else None,
                         "score":confidence if cam_ok else None,"telemetry":tele})
    if rec_index != len(records):
        raise ValueError("An auth record falls outside the recording")
    # Ground truth enters only after the complete detector timeline has been produced.
    truth=by_integer(table(source/"truth.csv"),"tick",ticks)
    if len(truth)!=ticks+1:
        raise ValueError("Evaluation needs exactly one truth row per tick")
    labels=[int(truth[i]["blocked"]) for i in range(ticks+1)]
    if any(v not in (0,1) for v in labels):
        raise ValueError("Ground-truth occupancy must be 0 or 1")
    nav={}
    for key in ("gps","navic","fused","kf"):
        errs=[]
        for item in fixes:
            if item[key] is not None:
                row=truth[round(item["time_s"]*fps)]
                errs.append(float(np.linalg.norm(np.array(item[key])-[number(row["truth_e"]),number(row["truth_n"])])))
        nav[key]={"n":len(errs),"scheduled":seconds+1,"availability":ratio(len(errs),seconds+1),
                  "rmse_m":rms(errs),"max_error_m":round(max(errs),4) if errs else None}
    stats={"evaluated_ticks":ticks+1,"observed_frames":len(timings),"telemetry_samples":len(fixes),
           "scheduled_telemetry":seconds+1,"train_samples":80,
           "baseline":classification([s["baseline"] for s in snapshot],labels),
           "model":classification([s["area"] for s in snapshot],labels),"navigation":nav,
           "vision_latency_ms_p50":round(float(np.median(timings)),3) if timings else None,
           "vision_latency_ms_p95":round(float(np.percentile(timings,95)),3) if timings else None}
    run={"version":"1.0.0","source":"synthetic","scenario":meta["scenario"],"config":cfg,
         "stats":stats,"samples":snapshot,"events":incidents}
    write_json(output/"run.json",run)
    write_json(output/"metrics.json",stats)
    write_csv(output/"incidents.csv",incidents,INCIDENT)
    write_csv(output/"timeline.csv",[{"time_s":s["t"],"area":s["area"],"baseline":s["baseline"],
              "camera_fresh":int(s["camera_ok"]),"telemetry_fresh":int(s["telemetry_ok"]),
              "model_score":s["score"]} for s in snapshot],
              ["time_s","area","baseline","camera_fresh","telemetry_fresh","model_score"])
    write_json(output/"manifest.json",manifest(output))
    return stats
