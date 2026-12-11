# Release verification

All reference metrics in this release are from generated data. These checks ran on a Linux x86-64 build machine. The user's Kali VirtualBox guest has not been inspected.

| Check | Observed result |
|---|---|
| Python regression suite | 23 tests passed on Python 3.12.16 (NumPy 2.3.5, Pillow 13.0.0) and on Python 3.13.5 (NumPy 2.2.4, Pillow 11.1.0). |
| Fixture, replay and research integrity | The included fixture verified 219 files; the evaluated replay verified 217; aerospace studies verified 7. The manifest excludes itself. |
| Determinism | Reprocessing a fixed fixture produced byte-identical incident and per-tick timeline CSVs. Host-dependent latency measurements are allowed to differ. |
| Core acceptance cases | Correct state at obstruction, stale-camera boundary, independent telemetry outage, both recoveries, GPS outage, login burst and altitude disagreement. |
| Dashboard HTTP routes | Roles and sessions tested on a loopback server. Verified unauthenticated and role-denied responses, origin and host checks, login cooldown, logout, evidence export, PNG delivery and first JPEG from the timed stream. |
| Dashboard logic | Node test passed against the shipped run, covering scrubbing, independent health states, analyst exports, incident filtering, event jumps and theme switching. |
| Desktop browser | Exercised the application in WebKitGTK, signed in, sought to the obstruction and both outages, filtered incidents, used an event to seek, played and paused, switched theme and fetched the analyst CSV. The included screenshot was captured from that running browser at 14 seconds. |
| Packaging | Built the platform-independent application wheel, installed it with locally staged NumPy and Pillow wheels in a fresh venv, and exercised its command-line entry point. The application wheel contains the Python core, defaults and dashboard assets. The source ZIP additionally includes fixtures, studies, MATLAB files, tests, guides and demos. |
| Aerospace studies | Both example planners reached the requested endpoint via valid adjacent free grid cells. For seed 42, both paths measured 620 m. Computed mask IoU was 0.9291 for synthetic flood, 0.9688 for synthetic surface lines and 0.8824 for synthetic runway debris. |
| Integrity and provenance helpers | Verified that a changed HMAC record fails, that an altered fixture fails the SHA-256 manifest, and that the local image audit returns the file's SHA-256 and tag names. |
| Flow summary | The included fictional flow table produced one high-rate window, 24,400 bytes/s at 2 s using a 12,000 bytes/s threshold. |

## Reproduce locally

```bash
python -m unittest discover -s tests -v
python main.py verify --dir demonstrations/medical-delivery/fixture
python main.py verify --dir demonstrations/medical-delivery/run
python main.py verify --dir demonstrations/aerospace
```

If Node is available:

```bash
node --test tests/dashboard.test.cjs
```

The GitHub workflow also defines a Playwright/Chromium job. The remote GitHub jobs and that separate Chromium/mobile check have not run in this build. Python 3.11 is configured in CI but was not available locally. MATLAB, Simulink, ROS 2, the full PX4/Gazebo stack, the optional OpenCV path and YOLO inference require their own environments. See the extensions matrix for the exact interface and evidence available. The project has no measured real-flight, physical-camera, flight-safety, penetration-test or airworthiness results.
