# SentinelCam AI

**An offline vision and defensive monitoring console for a simulated medical-delivery UAV.**

Replay a 60-second, 500 m civilian delivery while watching the landing camera, telemetry and incident timeline on a common clock. Jump to **12 s** to see an obstruction, **30 s** to see how the system handles a stale view, and **42 s** to see a telemetry outage with the camera still operating. A complete synthetic recording, its ground truth and its computed results are included.

![Running SentinelCam dashboard at 14 seconds](demonstrations/dashboard.png)

[Watch the accelerated synthetic replay](demonstrations/mission-replay.gif)

## What you need

| Item | Core project requirement |
|---|---|
| Computer | An existing 64-bit Linux machine or Kali Linux guest, a terminal and a modern browser. The Python core also uses portable APIs; release testing used Linux. |
| Python | Python 3.11 or later with the standard venv and pip modules. The tested interpreters were Python 3.12.16 and 3.13.5. |
| Python packages | NumPy and Pillow. The dashboard, HTTP server, tests, parser and data export use Python's standard library and bundled web assets. |
| Disk | Allow about 1 GiB free for extraction, an environment, package installation and several runs. Actual installed size depends on package versions and architecture. |
| Compute | A starting allowance of 2 vCPUs and 4 GiB guest RAM is reasonable. This is a planning figure. GPU, physical camera and flight controller are unnecessary for the included replay. |
| Connectivity | Package installation normally needs internet access or a local wheel cache. Once installed, the core demo runs offline. |
| GitHub | Git is useful for version control. An account and GitHub CLI are optional until you decide to publish. |

## Run it in Kali

Extract the ZIP. Open a terminal **inside the extracted SentinelCam-AI folder**. Inspect your environment before installing anything.

```bash
python3 --version
python3 tools/check_environment.py
```

If your interpreter is 3.11 or later, create a project environment and start the included run.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py serve --run demonstrations/medical-delivery/run
```

Open **http://127.0.0.1:8765** in the browser **inside the same VM**. The terminal prints a fresh viewer code and analyst code. Select the matching role on the login screen and paste its code. The **analyst** can export the incident CSV, timeline CSV and metrics JSON. The viewer can scrub the same recording. Stop the server with **Ctrl+C**. Each restart creates new sign-in codes.

If venv creation reports that ensurepip is unavailable, first confirm the message and the Python version. On Kali with the distribution's default Python, the targeted package is typically `python3-venv`. Install it only if missing, then retry. A version-specific interpreter can require its matching venv package. If the default port is busy, add `--port 8766` and use the URL printed by the server. [Kali Python environments](https://www.kali.org/docs/general-use/python3-external-packages/)

## Generate, analyse and test

Run each command from the repository root with the venv active. The first command creates both the fixture and its evaluated run. Output directories must be new. The included recording remains available for comparison.

```bash
python main.py demo --out runs/my-first-flight --seed 42
python main.py verify --dir runs/my-first-flight/run
python main.py serve --run runs/my-first-flight/run
```

Use separate stages when comparing configurations or reviewing evidence.

```bash
python main.py generate --scenario control --seed 9 --out runs/control-input
python main.py replay --input runs/control-input --out runs/control-report
python main.py demo --config configs/slow-camera.json --out runs/slower-camera
python main.py research --out runs/aerospace
python network_security/flow_review.py datasets/flow_summary.csv
python digital_forensics/image_audit.py demonstrations/medical-delivery/fixture/empty-pad.png
python -m unittest discover -s tests -v
```

The optional installable CLI uses `python -m pip install .` followed by `sentinelcam --help`. The source-checkout commands above need only the two dependencies. [Python venv](https://docs.python.org/3/library/venv.html)

## What the release implements

| Area | Delivered behaviour | Where to read the code |
|---|---|---|
| Virtual camera | Generated RGB frames, reference pad, local authenticated timed MJPEG stream and scrub-able synchronized playback | [fixtures.py](src/sentinelcam/fixtures.py), [server.py](src/sentinelcam/server.py) |
| Vision and AI | Lighting-compensated frame comparison, a logistic occupancy classifier trained on 80 generated calibration examples, a fixed-threshold baseline, bounding overlay and an explicit unknown state | [vision.py](src/sentinelcam/vision.py) |
| UAV navigation | 500 m local ENU reference, intermittent GPS, NavIC, inverse-variance fusion, constant-velocity Kalman filtering and receiver-specific error metrics | [flight.py](src/sentinelcam/flight.py), [replay.py](src/sentinelcam/replay.py) |
| Defensive monitoring | Login-burst aggregation, camera/telemetry freshness, sequence gaps, cross-sensor disagreement, SHA-256 manifests and a separate HMAC record-verification experiment | [security.py](src/sentinelcam/security.py), [common.py](src/sentinelcam/common.py) |
| Evidence tools | Offline service-flow rate analysis, consented local image metadata review, and integrity verification | [flow_review.py](network_security/flow_review.py), [image_audit.py](digital_forensics/image_audit.py) |
| Aerospace studies | A* and a discrete grid-based RRT variant, flood segmentation using synthetic green/NIR bands, simulated surface defect candidates and runway debris segmentation | [research.py](src/sentinelcam/research.py) |
| Dashboard | Time scrubber, playback speed, altitude/speed/position/battery charts, incident filtering, role-gated exports, light and dark themes | [Web source](src/sentinelcam/web/) |
| Extensions | MATLAB animation, a Simulink altitude loop, ROS 2 replay, PX4 SITL log export, OpenCV motion analysis and a local YOLO inference example | [Extension setup and verification status](docs/EXTENSIONS.md) |

## Architecture

```mermaid
flowchart TD
    Cam["Camera frames"] --> Vision["Vision classifier"]
    Flight["UAV telemetry CSV"] --> Nav["GNSS fusion and sensor checks"]
    Log["Authentication records"] --> Rules["Windowed login rules"]
    Vision --> Clock["Replay clock and source health"]
    Nav --> Clock
    Rules --> Clock
    Clock --> Files["Run JSON and incident CSV"]
    Files --> UI["Local dashboard"]
    Files --> Score["Evaluation"]
    Labels["Held-out run labels"] --> Score
```

## Actual reference run

These results come from the included **mixed, seed 42** run at 4 Hz, including both endpoints. All inputs and reference positions are synthetic. There are 241 decision ticks, 213 available camera frames and 55 received telemetry samples out of 61 scheduled. The obstruction starts at tick 48 (12 seconds). The second obstruction begins during the camera outage.

| Vision result | Raw difference baseline with last observation held | Lighting compensation + classifier + freshness |
|---|---:|---:|
| Correct blocked ticks / all blocked ticks | 32 / 56 | 32 / 56 |
| Obstructed ticks incorrectly reported clear | 24 | 0 |
| False blocked ticks in clear intervals | 16 | 0 |
| Ticks reported unknown | 0 | 25 |
| Recall over all obstructed ticks | 57.14% | 57.14% |

The unchanged recall matters. Once the camera goes stale, the system cannot see the obstruction. Its improvement is that it reports uncertainty during that interval. This comparison changes both lighting handling and freshness. Separate ablations are needed to attribute an aggregate performance difference to either change alone.

| Navigation estimate | Valid / scheduled samples | Horizontal RMSE |
|---|---:|---:|
| GPS | 45 / 61 | 3.8804 m |
| NavIC | 55 / 61 | 3.0721 m |
| Inverse-variance fusion | 55 / 61 | 2.5157 m |
| Kalman estimate at received telemetry times | 55 / 61 | 2.1955 m |

Error summaries are conditional on each method's available timestamps. Availability is reported alongside error. These values describe the programmed noise and outage assumptions for this run. [Full metrics](demonstrations/medical-delivery/run/metrics.json) · [Incident timeline](demonstrations/medical-delivery/run/incidents.csv) · [Methods and limitations](docs/ENGINEERING.md)

## Project files

- [main.py](main.py) is the source-checkout entry point. [src/sentinelcam](src/sentinelcam/) contains the individual Python modules.
- [configs](configs/) holds configuration overrides. [datasets](datasets/) holds small example inputs. Generated frames, labels, telemetry and reports are in [demonstrations](demonstrations/).
- [tests](tests/) contains the Python regression suite and a JavaScript dashboard test. [GitHub Actions](.github/workflows/checks.yml) configures tests for pushes and pull requests.
- [Step-by-step Kali and GitHub guide](docs/SETUP-AND-GITHUB.md) covers setup, command meanings, troubleshooting and publishing to your own repository.
- [Verification record](docs/VERIFICATION.md) distinguishes completed checks from checks requiring optional tools. [60-day study plan](docs/60-day-study-plan.md) provides the original mentoring sequence.
- [Security policy](SECURITY.md), [contribution guide](CONTRIBUTING.md), [changelog](CHANGELOG.md), [citation metadata](CITATION.cff) and [MIT licence](LICENSE) are included.

## Portfolio demonstration

1. Sign in as analyst and select the incident at **12 s**. Point to the bounded obstruction in the image.
2. Jump to **27.75 s**. Explain that the last frame is one second old. At **30 s** the landing state is unknown while telemetry remains fresh.
3. Jump to **41 s** and compare the two independent health indicators. At **46 s**, telemetry recovers and the six-sample gap is logged.
4. Export the timeline, show the two vision columns and explain why zero false clears can coexist with 57.14% recall.
5. Use the SHA-256 verification command and the test suite to show how a second person can reproduce the demonstration.

**Release scope.** This is an educational software prototype for reviewing synthetic recordings. The supplied dashboard binds to loopback, and the core has no aircraft-control interface. The generated studies do not establish operational landing safety, real-camera accuracy, actual GPS/NavIC performance or publication novelty. The source archive is ready to commit and publish under an account you control.
