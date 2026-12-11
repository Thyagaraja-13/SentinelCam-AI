"""Command-line entry points for generation, replay, verification, research and viewing."""
import argparse
import json
import logging
from pathlib import Path
from .common import config, new_directory, read_json, verify
from .fixtures import generate
from .replay import replay
from .research import research
from .server import serve


def options():
    parser=argparse.ArgumentParser(description="SentinelCam AI synthetic medical-UAV replay")
    subs=parser.add_subparsers(dest="command",required=True)
    for name in ("generate","demo","replay","research"):
        sub=subs.add_parser(name)
        sub.add_argument("--out",type=Path,required=True,help="new output directory")
        if name in ("generate","demo","research"):
            sub.add_argument("--config",type=Path,help="JSON configuration overrides")
            sub.add_argument("--seed",type=int,help="synthetic fixture seed")
        if name in ("generate","demo"):
            sub.add_argument("--scenario",choices=("mixed","control"),default="mixed")
        if name=="replay":
            sub.add_argument("--input",type=Path,required=True,help="generated fixture directory")
    sub=subs.add_parser("verify")
    sub.add_argument("--dir",type=Path,required=True,help="fixture, run or research output")
    sub=subs.add_parser("serve")
    sub.add_argument("--run",type=Path,required=True)
    sub.add_argument("--port",type=int,default=8765)
    return parser


def main(argv=None):
    args=options().parse_args(argv)
    logging.basicConfig(level=logging.INFO,format="%(levelname)s %(message)s")
    try:
        if args.command=="serve":
            if not 0<=args.port<=65535:
                raise ValueError("Port must be 0–65535")
            serve(args.run,args.port)
        elif args.command=="verify":
            print(f"SHA-256 checks passed for {verify(args.dir)} files.")
        else:
            if args.command!="replay":
                overrides=read_json(args.config) if args.config else {}
                if args.seed is not None:
                    if not isinstance(overrides,dict):
                        raise ValueError("Configuration must be a JSON object")
                    overrides["seed"]=args.seed
                cfg=config(overrides)
            with new_directory(args.out) as root:
                if args.command=="generate":
                    generate(root,cfg,args.scenario)
                elif args.command=="replay":
                    result=replay(args.input,root)
                elif args.command=="research":
                    result=research(root,cfg["seed"])
                elif args.command=="demo":
                    fixture,run=root/"fixture",root/"run"
                    fixture.mkdir()
                    run.mkdir()
                    generate(fixture,cfg,args.scenario)
                    result=replay(fixture,run)
            logging.info("Saved %s to %s",args.command,args.out)
            if args.command!="generate":
                print(json.dumps(result,indent=2,allow_nan=False))
        return 0
    except (ValueError,OSError,KeyError,TypeError) as exc:
        logging.error("%s",exc)
        return 1
