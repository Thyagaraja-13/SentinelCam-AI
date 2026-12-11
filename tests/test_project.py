"""Regression suite using generated runs, pixel inputs, and a loopback HTTP server."""
import hashlib
import http.client
import json
import secrets
import sys
import tempfile
import threading
import unittest
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT)]
from sentinelcam.common import config, manifest, new_directory, read_json, verify, write_json
from sentinelcam.fixtures import generate
from sentinelcam.flight import fuse, PositionFilter, trajectory
from sentinelcam.replay import replay, classification, by_integer
from sentinelcam.research import astar, rrt, free, START, GOAL, research
from sentinelcam.security import authentic, record_tag, LoginWindow
from sentinelcam.server import ConsoleServer
from digital_forensics.image_audit import audit
from network_security.flow_review import analyse
from integrations.px4_ulog_to_csv import positions


class Algorithms(unittest.TestCase):
    def test_config_validation(self):
        for override in ({"fps":0},{"fps":True},{"foo":"bar"},{"camera_timeout_s":float("nan")},{"seed":-1}):
            with self.subTest(override=override), self.assertRaises(ValueError):
                config(override)

    def test_atomic_output(self):
        with tempfile.TemporaryDirectory() as name:
            destination=Path(name)/"run"
            with self.assertRaises(ValueError), new_directory(destination):
                raise ValueError("interrupted")
            self.assertFalse(destination.exists())
            with new_directory(destination) as stage:
                (stage/"ok").write_text("complete")
            with self.assertRaises(ValueError), new_directory(destination):
                pass
            self.assertEqual((destination/"ok").read_text(),"complete")

    def test_manifest_detects_changed_missing_and_extra(self):
        with tempfile.TemporaryDirectory() as name:
            path=Path(name)
            (path/"a").write_text("A")
            write_json(path/"manifest.json",manifest(path))
            self.assertEqual(verify(path),1)
            (path/"a").write_text("B")
            with self.assertRaises(ValueError):
                verify(path)
            (path/"a").unlink()
            (path/"b").write_text("A")
            with self.assertRaisesRegex(ValueError,"a, b"):
                verify(path)

    def test_fusion(self):
        g,n=np.array([1.,2.]),np.array([4.,8.])
        p,var=fuse(g,n)
        np.testing.assert_allclose(p,(g/9+n/6.25)/(1/9+1/6.25))
        self.assertLess(var,6.25)
        np.testing.assert_allclose(fuse(None,n)[0],n)
        self.assertEqual(fuse(None,None),(None,None))

    def test_kalman_gap_and_duplicate(self):
        k=PositionFilter()
        self.assertIsNone(k.update(0,None,None))
        np.testing.assert_allclose(k.update(1,np.array([0,2]),1),[0,2])
        np.testing.assert_allclose(k.update(4,None,None),[0,2])
        with self.assertRaises(ValueError):
            k.update(4,None,None)

    def test_mission_endpoints(self):
        self.assertEqual(trajectory(0)[:3],(0.,0.,0.))
        self.assertEqual(trajectory(60)[:3],(500.,0.,0.))

    def test_classification_denominators(self):
        stats=classification(["clear","blocked","unknown"],[1,1,1])
        self.assertAlmostEqual(stats["recall_all_blocked"],1/3,places=4)
        self.assertEqual(stats["false_clear_ticks"],1)
        self.assertIsNone(classification(["unknown"],[0])["precision"])

    def test_invalid_timestamps(self):
        for vals in ([0,0],[2,1],[1.2],[float("inf")],[-1],[20]):
            with self.assertRaises(ValueError):
                by_integer([{"t":v} for v in vals],"t",10)

    def test_login_window_duplicate_expiry_reset(self):
        rule=LoginWindow(5,3)
        def add(i,t,r="failure"):
            return rule.add({"id":i,"time_s":t,"result":r,"user":"fixture"})
        self.assertFalse(add(1,0))
        self.assertFalse(add(1,0))
        self.assertFalse(add(2,7))
        self.assertFalse(add(3,8))
        self.assertTrue(add(4,9))
        self.assertFalse(add(5,10,"success"))
        self.assertFalse(add(6,11))

    def test_hmac_change(self):
        key=secrets.token_bytes(32)
        tag=record_tag({"x":1},key)
        self.assertTrue(authentic({"x":1},tag,key))
        self.assertFalse(authentic({"x":2},tag,key))

    def test_paths(self):
        for path in (astar(),rrt(42)):
            self.assertEqual((path[0],path[-1]),(START,GOAL))
            self.assertTrue(all(free(p) for p in path))
            self.assertTrue(all(abs(a-c)+abs(b-d)==1 for (a,b),(c,d) in zip(path,path[1:])))
        self.assertEqual(len(astar())-1,62)

    def test_flow_analysis(self):
        import csv
        with (ROOT/"datasets/flow_summary.csv").open() as f:
            report=analyse(csv.DictReader(f))
        self.assertEqual(report["high_rate_windows"],[{"time_s":2.0,"service":"camera","bytes_per_s":24400.0}])
        with self.assertRaises(ValueError):
            analyse([],0)

    def test_ned_to_enu(self):
        d={"timestamp":[100,1000100],"x":[1,2],"y":[3,4],"z":[-5,-6],
           "xy_valid":[False,True],"z_valid":[True,True]}
        self.assertEqual(list(positions(d)),[(1.,4.,2.,6.)])


class IntegratedReplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory()
        cls.root=Path(cls.temp.name)
        cls.fixture=cls.root/"fixture"
        cls.run_dir=cls.root/"run"
        cls.fixture.mkdir()
        cls.run_dir.mkdir()
        generate(cls.fixture,config())
        replay(cls.fixture,cls.run_dir)
        cls.data=read_json(cls.run_dir/"run.json")
        cls.samples=cls.data["samples"]

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def at(self,t):
        return self.samples[round(t*4)]

    def test_area_observations_and_cause(self):
        self.assertEqual(self.at(11)["area"],"clear")
        self.assertEqual(self.at(12)["area"],"blocked")
        self.assertTrue(self.at(12)["box"])
        self.assertEqual(self.at(21)["area"],"clear")
        self.assertEqual(self.at(21)["baseline"],"blocked")

    def test_camera_stale_exact_boundary_and_recovery(self):
        self.assertTrue(self.at(27.5)["camera_ok"])
        self.assertFalse(self.at(27.75)["camera_ok"])
        self.assertTrue(self.at(28)["telemetry_ok"])
        self.assertEqual(self.at(28)["area"],"unknown")
        self.assertEqual(self.at(34)["area"],"blocked")

    def test_telemetry_independence_and_gaps(self):
        self.assertFalse(self.at(41)["telemetry_ok"])
        self.assertTrue(self.at(41)["camera_ok"])
        self.assertTrue(self.at(46)["telemetry_ok"])
        self.assertTrue(any(e["kind"]=="sequence_gap" and e["time_s"]==46 for e in self.data["events"]))

    def test_security_and_avionics_events(self):
        events=self.data["events"]
        self.assertEqual([e["time_s"] for e in events if e["kind"]=="login_burst"],[24])
        self.assertIn((50,"mismatch"),[(e["time_s"],e["detail"]) for e in events if e["kind"]=="altitude_agreement"])

    def test_report_metrics(self):
        s=self.data["stats"]
        self.assertEqual(s["observed_frames"],213)
        self.assertEqual(s["navigation"]["gps"]["n"],45)
        self.assertEqual(s["model"]["unknown_ticks"],25)
        self.assertEqual(s["model"]["false_clear_ticks"],0)
        self.assertGreater(s["baseline"]["false_clear_ticks"],0)

    def test_repeatable_replay(self):
        out=self.root/"second"
        out.mkdir()
        replay(self.fixture,out)
        for name in ("incidents.csv","timeline.csv"):
            self.assertEqual((self.run_dir/name).read_bytes(),(out/name).read_bytes())

    def test_control(self):
        fixture,out=self.root/"control",self.root/"control-run"
        fixture.mkdir()
        out.mkdir()
        generate(fixture,config({"fps":1,"seed":11}),"control")
        result=replay(fixture,out)
        self.assertEqual(result["model"]["fp"],0)
        self.assertEqual(result["model"]["unknown_ticks"],0)
        self.assertIsNone(result["model"]["recall_all_blocked"])

    def test_forensics(self):
        path=self.fixture/"empty-pad.png"
        info=audit(path)
        self.assertEqual(info["sha256"],hashlib.sha256(path.read_bytes()).hexdigest())
        self.assertFalse(info["gps_tag_present"])

    def test_research_output(self):
        root=self.root/"research"
        root.mkdir()
        r=research(root,42)
        self.assertGreater(r["imagery"]["runway_debris"]["iou"],0.5)
        self.assertFalse(r["hmac_demo"]["changed_record_verified"])
        self.assertGreater(verify(root),3)

    def test_http_auth_roles_and_export(self):
        secret={r:secrets.token_urlsafe(15) for r in ("viewer","analyst")}
        with ConsoleServer(self.run_dir,0,secret) as server:
            worker=threading.Thread(target=server.serve_forever,daemon=True)
            worker.start()
            conn=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=5)
            def call(method,path,data=None,extra=None):
                headers={"Content-Type":"application/json",**(extra or {})}
                conn.request(method,path,json.dumps(data) if data is not None else None,headers)
                r=conn.getresponse()
                return r.status,r.getheader("Set-Cookie"),r.read()
            try:
                self.assertEqual(call("GET","/run.json")[0],401)
                self.assertEqual(call("GET","/",extra={"Host":"outside.example"})[0],403)
                self.assertEqual(call("POST","/login",{},{"Origin":"http://outside.example"})[0],403)
                for role,status in (("viewer",403),("analyst",200)):
                    code,cookie,_=call("POST","/login",{"role":role,"password":secret[role]})
                    self.assertEqual(code,200)
                    session={"Cookie":cookie.split(";")[0]}
                    self.assertEqual(call("GET","/incidents.csv",extra=session)[0],status)
                    self.assertEqual(call("GET","/frames/00000.png",extra=session)[0],200)
                    self.assertEqual(call("GET","/frames/../metrics.json",extra=session)[0],404)
                    media=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=3)
                    media.request("GET","/camera.mjpg",headers=session)
                    response=media.getresponse()
                    self.assertEqual(response.status,200)
                    self.assertIn(b"Content-Type: image/jpeg",response.read(80))
                    response.close()
                    media.close()
                    self.assertEqual(call("POST","/logout",extra=session)[0],200)
                    self.assertEqual(call("GET","/session",extra=session)[0],401)
                for _ in range(6):
                    self.assertEqual(call("POST","/login",{"role":"viewer","password":"invalid"})[0],401)
                self.assertEqual(call("POST","/login",{"role":"viewer","password":"invalid"})[0],429)
            finally:
                conn.close()
                server.shutdown()
                worker.join()
