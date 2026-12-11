"""Loopback-only, password-protected dashboard with role-limited evidence export."""
import hmac
import json
import io
import mimetypes
import re
import secrets
import threading
import time
from collections import deque
from http.cookies import SimpleCookie, CookieError
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from PIL import Image
from .common import PACKAGE, read_json, verify


class ConsoleServer(ThreadingHTTPServer):
    daemon_threads=True
    def __init__(self, run, port, passwords, session_lifetime=3600):
        verify(run)
        metadata=read_json(run/"run.json")
        if metadata.get("source") != "synthetic" or not metadata.get("samples"):
            raise ValueError("Expected a generated synthetic run directory")
        self.stream_slots=threading.BoundedSemaphore(2)
        self.stream_frames=[(s["t"],s["frame"]) for s in metadata["samples"]
                            if s["frame"] and s["t"]==s["frame_time"] and re.fullmatch(r"frames/[0-9]{5}\.png",s["frame"])]
        self.run_dir=run
        self.passwords=passwords
        self.sessions={}
        self.failures=deque()
        self.lock=threading.Lock()
        self.lifetime=session_lifetime
        super().__init__(("127.0.0.1",port), Handler)


class Handler(BaseHTTPRequestHandler):
    server_version="SentinelCam"
    def log_message(self, fmt, *args):
        # Do not log credentials, session identifiers or request payloads.
        return

    def reply(self,status,body=b"",kind="text/plain; charset=utf-8",cookie=None):
        self.send_response(status)
        self.send_header("Content-Type",kind)
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Content-Security-Policy","default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'")
        if cookie:
            self.send_header("Set-Cookie",cookie)
        self.end_headers()
        self.wfile.write(body)

    def role(self):
        cookie=SimpleCookie()
        try:
            cookie.load(self.headers.get("Cookie",""))
        except CookieError:
            return None
        morsel=cookie.get("sc_session")
        if morsel is None:
            return None
        with self.server.lock:
            info=self.server.sessions.get(morsel.value)
            if info and info[1]>time.monotonic():
                return info[0]
        return None

    def local(self):
        port=self.server.server_port
        return self.headers.get("Host") in {f"127.0.0.1:{port}",f"localhost:{port}"}

    def do_GET(self):
        if not self.local():
            return self.reply(403)
        path=urlsplit(self.path).path
        if path in ("/","/app.js","/style.css"):
            file=PACKAGE/"web"/({"/":"index.html","/app.js":"app.js","/style.css":"style.css"}[path])
        else:
            role=self.role()
            if not role:
                return self.reply(401,b"Sign in")
            if path=="/camera.mjpg":
                return self.stream_camera()
            if path=="/session":
                return self.reply(200,json.dumps({"role":role}).encode(),"application/json")
            if path in ("/incidents.csv","/metrics.json","/timeline.csv"):
                if role!="analyst":
                    return self.reply(403,b"Analyst export permission required")
                file=self.server.run_dir/path[1:]
            elif path=="/run.json" or re.fullmatch(r"/frames/[0-9]{5}\.png",path):
                file=self.server.run_dir/path[1:]
            else:
                return self.reply(404)
        if not file.is_file():
            return self.reply(404)
        return self.reply(200,file.read_bytes(),mimetypes.guess_type(file.name)[0] or "application/octet-stream")

    def stream_camera(self):
        if not self.server.stream_slots.acquire(blocking=False):
            return self.reply(503,b"Both local stream slots are in use")
        try:
            self.send_response(200)
            self.send_header("Content-Type","multipart/x-mixed-replace; boundary=sentinel-frame")
            self.send_header("Cache-Control","no-store")
            self.end_headers()
            start=time.monotonic()
            for t,name in self.server.stream_frames:
                time.sleep(max(0, start+t-time.monotonic()))
                if not self.role():
                    break
                with Image.open(self.server.run_dir/name) as frame:
                    jpeg=io.BytesIO()
                    frame.convert("RGB").save(jpeg,format="JPEG",quality=80)
                data=jpeg.getvalue()
                header=f"--sentinel-frame\r\nContent-Type: image/jpeg\r\nContent-Length: {len(data)}\r\n\r\n"
                self.wfile.write(header.encode()+data+b"\r\n")
                self.wfile.flush()
            self.wfile.write(b"--sentinel-frame--\r\n")
        except (BrokenPipeError,ConnectionResetError):
            pass
        finally:
            self.server.stream_slots.release()

    def do_POST(self):
        origin=self.headers.get("Origin")
        if not self.local() or (origin and origin!="http://"+self.headers.get("Host","")):
            return self.reply(403)
        path=urlsplit(self.path).path
        if path=="/logout":
            cookie=SimpleCookie()
            try:
                cookie.load(self.headers.get("Cookie",""))
            except CookieError:
                return self.reply(400)
            if cookie.get("sc_session"):
                with self.server.lock:
                    self.server.sessions.pop(cookie["sc_session"].value,None)
            return self.reply(200,cookie="sc_session=; Path=/; HttpOnly; SameSite=Strict; Max-Age=0")
        if path!="/login":
            return self.reply(404)
        try:
            n=int(self.headers.get("Content-Length","0"))
            if self.headers.get_content_type()!="application/json" or not 1<=n<=2048:
                return self.reply(400)
            body=json.loads(self.rfile.read(n))
            role,password=body["role"],body["password"]
            if not isinstance(role,str) or not isinstance(password,str):
                return self.reply(400)
        except (TypeError,ValueError,KeyError):
            return self.reply(400)
        now=time.monotonic()
        with self.server.lock:
            failures=self.server.failures
            while failures and failures[0]<=now-60:
                failures.popleft()
            if len(failures)>=6:
                return self.reply(429,b"Wait one minute")
            if role not in self.server.passwords or not hmac.compare_digest(self.server.passwords[role].encode(),password.encode()):
                failures.append(now)
                return self.reply(401,b"Incorrect role or code")
            token=secrets.token_urlsafe(32)
            self.server.sessions={k:v for k,v in self.server.sessions.items() if v[1]>now}
            self.server.sessions[token]=(role,now+self.server.lifetime)
        return self.reply(200,b"Signed in",cookie=f"sc_session={token}; Path=/; HttpOnly; SameSite=Strict")


def serve(run,port):
    passwords={role:secrets.token_urlsafe(12) for role in ("viewer","analyst")}
    with ConsoleServer(run,port,passwords) as server:
        print(f"Open http://127.0.0.1:{server.server_port} inside this computer or VM.",flush=True)
        for role,value in passwords.items():
            print(f"{role} sign-in code: {value}",flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
