# SentinelCam AI

> Original study roadmap for learning the project independently. The repository README and verification record describe the delivered release. Progress checkboxes below refer to the learner’s own Kali environment.

## Project field guide and 60-day learning plan

**Intelligent Vision and Cybersecurity Framework for Aerospace, UAV and IoT Systems**  
**Workload** · 60 study days × 4 hours = 240 hours  
**Starting point** · Existing Kali Linux guest in VirtualBox, Python and local Git  
**Status** · Project design prepared. Day 1 guest inspection awaits your terminal output. All implementation, measurements and release milestones are pending.

## 1. The engineering problem

Imagine reviewing the final approach of your 500 m medical-delivery UAV simulation. A box enters the marked landing area, the camera freezes a few seconds later, and the flight recorder misses three position reports. A reviewer should be able to answer three different questions. **What did the camera observe? Was that observation recent enough to use? Was the telemetry still arriving?** An empty image, a stale image and a clear landing area are three different observations.

SentinelCam AI will replay the video, telemetry and service records against a common clock. It will associate each alert with its source and time, and produce an incident timeline that another student can reproduce. The first user is an engineer reviewing a recorded experiment. The system reports observations and source health. All flight decisions in this project belong to a simulator or a human reviewer.

**Project scope.** Build one end-to-end replay on a small VM. Add local camera authentication, network monitoring, baseline computer vision and a configurable alert engine. Extend the same interfaces to a dashboard, simulated avionics records, MATLAB comparisons and, where hardware allows, PX4 software-in-the-loop (SITL). Runway debris, structural inspection, satellite imagery and disaster assessment are extensions. Each needs its own dataset, evaluation and limitations.

**Research question.** On the same held-out synthetic runs, how does accounting for camera and telemetry freshness change the rate of incorrect “area clear” reports? Record how often the system returns **unknown**, too. A system that always returns unknown can otherwise appear deceptively good. Research novelty remains an open question until the literature review and experiments are complete.

## 2. System architecture

```mermaid
flowchart TD
    Camera["Synthetic video and frame times"] --> Vision["Motion and landing-area observations"]
    Telemetry["Simulated UAV telemetry"] --> Flight["Timestamp and sensor checks"]
    Logs["Camera and authentication records"] --> Security["Availability and authentication rules"]
    Vision --> Events["Validated events on the replay clock"]
    Flight --> Events
    Security --> Events
    Events --> History["Local incident timeline"]
    History --> View["Dashboard and incident export"]
    History --> Score["Evaluation against scenario labels"]
    Truth["Held-out ground truth"] --> Score
```

| Interface | First working representation | Engineering decision |
|---|---|---|
| Camera → vision | Small generated clip plus frame number and capture time | Start at 640 × 360 and 5 frames/s. Draw an object crossing a fixed polygon in a synthetic scene. |
| Simulator → telemetry reader | CSV with relative time in seconds, east/north/up position in metres, speed in m/s and sequence number | Use a local coordinate frame and a defined start time. Preserve missing and duplicate samples as evidence. |
| Services → security rules | Local JSON Lines records for sign-in outcomes and camera heartbeats | Use fictional device and account labels. Record one JSON object per line. |
| Detectors → timeline | Run ID, source, event type, observation time, detection time, source health, explanation | Keep capture and detection times separate so latency can be measured. |
| Scenario labels → evaluation only | Labelled intervals and source outages in a separate file | Keep labels away from the detector. Split complete runs before tuning. |
| Timeline → outputs | Local report first, dashboard next | The CLI and dashboard must read the same event data. Include the run ID in every export. |

## 3. The first working demonstration

Use one reproducible, 60-second replay with one synthetic camera, one telemetry file and a local event log. Generate normal intervals, an object entering the landing area, a camera outage and a separate telemetry gap. Supply an unobstructed control run. Record the scenario seed, thresholds, units, input checksums and software versions.

| Acceptance case | What the reviewer should see | Evidence to retain |
|---|---|---|
| Clear view with fresh data | Current area observation, camera healthy and telemetry healthy | Ground-truth interval and corresponding timeline rows |
| Object crosses the marked area | At least one intrusion event within the labelled interval, with a frame number | Annotated synthetic frame and event time |
| Camera stops while telemetry continues | Camera becomes stale after the configured timeout. Area state becomes unknown. Telemetry retains its own health state. | Last frame time, timeout and first stale event |
| Telemetry stops while camera continues | Telemetry becomes stale. Fresh camera observations remain available. | Last telemetry sequence and elapsed gap |
| Source recovers | A recovery event and return to a valid state once a fresh sample arrives | First fresh sample and recovery timestamp |
| Same fixture replayed twice | Same ordered event kinds and replay timestamps under the same configuration | Comparison of two exports, excluding run-time metadata |

**First-demo completion target:** Day 30, with an offline timeline and a small regression suite. **Portfolio completion target:** Day 60, with a dashboard, reproducible evaluation and an evidence-backed demonstration. These are acceptance targets. No performance result has been measured.

## 4. Hardware, software and compatibility

| Stage | Working budget for planning | Software | If the measured machine is smaller |
|---|---|---|---|
| Day 1 | Existing VM and terminal. The inspection needs no new disk allocation. | Existing shell, GNU utilities, Python 3, venv support and Git, subject to inspection | Report missing commands. Review the actual gap before deciding on a package. |
| Core replay and classical vision | Aim for 2 guest vCPUs, 4 GiB guest RAM and 5–10 GiB free on the project filesystem. A 30–40 GiB virtual disk is a reasonable starting capacity for Kali plus project space. | Python standard library first, then a compatible OpenCV build and its NumPy dependency. Add FFmpeg or Streamlit when their modules use them. | Shorten recordings or lower frame size. Keep the local file replay as the main workflow. |
| Optional SITL and Gazebo | Initial allowance of 4 guest vCPUs, 8 GiB guest RAM and 30–50 GiB free for a separate Ubuntu environment, tools and build products | Version-matched PX4, Gazebo and ROS 2 where required. QGroundControl is optional for viewing telemetry. | Use a recorded or deterministic synthetic telemetry fixture. Mark SITL experiments pending until actually run. |
| Host | An SSD and about 16 GiB host RAM are a practical planning target for running one substantial guest at a time. Keep headroom for the host OS, snapshots and virtual-disk growth. | Existing VirtualBox, plus an existing licensed MATLAB/Simulink installation for later work | Run heavy tools separately. Exchange small CSV files between MATLAB and the replay. |

These are project allowances, not benchmarks on your computer. Kali's own baseline guidance for its default Xfce desktop is at least 2 GB RAM and 20 GB disk. The reported guest disk and the host drive backing it can have different amounts of free space. [Kali installation requirements](https://www.kali.org/docs/installation/hard-disk-install/)

**Kali assessment.** Kali suits the local Python, Git, logging and packet-analysis lessons. Package availability depends on the guest's rolling release, Python version and CPU architecture. Use a project virtual environment for Python dependencies. Test that it has a working interpreter and pip during setup. [Kali Python packaging guidance](https://www.kali.org/docs/general-use/python3-external-packages/) · [Python venv](https://docs.python.org/3/library/venv.html)

**Flight simulation.** Ubuntu 24.04 is a supported choice for ROS 2 Jazzy and a documented PX4 v1.17 development platform. Recheck the version pairing and graphics support when starting SITL. A populated PX4 build tree and Gazebo graphics have different resource demands from a CSV replay. [ROS 2 Jazzy platform announcement](https://www.openrobotics.org/blog/2024/5/ros-jazzy-jalisco-released) · [PX4 v1.17 Ubuntu environment](https://docs.px4.io/v1.17/en/dev_setup/dev_env_linux_ubuntu)

**MATLAB and Simulink.** Use your existing licensed installation and check the platform requirements for its release. MathWorks lists supported Linux distributions by release. Kali is outside the R2026b validated list. Record which toolboxes a simulation actually used. [MathWorks Linux system requirements](https://www.mathworks.com/support/requirements/matlab-linux.html)

**Lab network.** Single-machine replay can run completely offline. For the later two-VM exercise, place both guests on the same named VirtualBox Internal Network and review all enabled adapters. An extra NAT or bridged adapter changes isolation. Synthetic prerequisites can be prepared in a separate maintenance session. Keep the dashboard on loopback for the single-VM demo. [Oracle VirtualBox networking manual](https://docs.oracle.com/en/virtualization/virtualbox/7.2/user/networkingdetails.html)

**Storage calculation.** Uncompressed 8-bit RGB video needs width × height × 3 × frame rate × seconds bytes. A 640 × 360 clip at 5 frames/s for 60 s uses 207,360,000 bytes, about 198 MiB, before container overhead. Encoded video at an *assumed* 1 Mbit/s uses approximately 7.5 MB for the same duration, before overhead. Measure an actual fixture before budgeting a collection. The first demo needs no camera, aircraft, flight controller or dedicated GPU.

## 5. Repository layout

Proposed local root: `~/SentinelCam-AI/`. Create a directory when its first working module needs it. This avoids maintaining empty folders. The root entry point will replay one run. Features share schemas in `src/`.

| When used | Relative paths | Contents |
|---|---|---|
| Foundation | `README.md`, `.gitignore`, `docs/`, `.venv/` | Setup, scope, sanitized lab notes and ignored local interpreter environment |
| First replay | `main.py`, `src/`, `configs/`, `datasets/`, `tests/` | Entry point, common schema, thresholds, small generated fixtures and regression tests |
| Lab and evidence | `camera_lab/`, `network_security/`, `cybersecurity/`, `osint/`, `digital_forensics/` | Synthetic camera, lab traffic, event rules, synthetic exposure audit and integrity records |
| Vision and flight | `computer_vision/`, `artificial_intelligence/`, `aerospace/`, `uav_simulation/`, `avionics_security/`, `matlab/`, `satellite_imagery/` | Independently testable detection, simulation, monitoring, comparison and optional imagery modules |
| Presentation | `dashboard/`, `screenshots/`, `demonstrations/` | Local app, labelled evidence and a short demonstration |
| Packaging and release | `pyproject.toml`, `requirements.txt`, `.github/workflows/`, `LICENSE`, `SECURITY.md`, `CONTRIBUTING.md`, `CHANGELOG.md`, `.env.example` | Tested setup, dependencies, CI and project policies. The example environment file contains only sample names or values. |

Git should track source, small synthetic fixtures, documentation and tests. Keep virtual environments, local credentials, raw captures and generated large media outside tracked history. Choose a public-safe author identity before publishing. The proposed MIT licence applies to original project code. Record third-party licences separately.

## 6. The 60 study days

Read each row left to right. Each work column represents **one hour**. Hour 4 ends with a test result, a note about the actual outcome and a meaningful commit when the module passes. An unavailable optional tool gets a documented deferred experiment and a replay-based exercise for that session.

### Days 1–10 · Linux, Git, networking and evidence

| Day | Hour 1 · Understand | Hour 2 · Try | Hour 3 · Build | Hour 4 · Verify and retain |
|---|---|---|---|---|
| 1 | Host, guest, shell, filesystem, venv and Git | Inspect the actual Kali guest and review its output | After review, create and check the project directory, then the venv and local repository in stages | Verify package isolation and Git root. Save a sanitized setup note. |
| 2 | Paths, permissions, owners and groups | Inspect permissions on self-created sample files | Create a least-privilege input and output layout | Test expected read/write behaviour and retain the permissions table. |
| 3 | Processes, memory, services and logs | Observe a harmless local process and its exit status | Write a small Bash health summary. Distinguish shell variables from exported variables. | Check normal and missing-process cases. Save a troubleshooting note. |
| 4 | Accounts, MFA, package sources, backups and hardening | Review the guest's adapters, enabled services and backup options | Draft the lab boundary and make a recoverable project backup | Restore one test file and compare its digest. Record the boundary. |
| 5 | Working tree, staging, commits, branches and remotes | Set a public-safe local Git identity and exercise a local branch | Write scope, setup instructions and ignore rules. Review GitHub visibility and MFA settings. | Merge a small documentation change. Check that generated and private files stay out of Git. |
| 6 | Ethernet, IP, MAC, ARP, OSI and TCP/IP | Examine a supplied synthetic packet trace | Draw the internal lab addressing plan and calculate a subnet | Label an example packet by layer. Retain the addressing worksheet. |
| 7 | TCP, UDP, ports, routing, DNS, DHCP and NAT | Compare a local request trace with a UDP telemetry fixture | Document the planned video and telemetry flows | Identify endpoints and timestamps in the fixture. Record what each observer can see. |
| 8 | OSINT provenance, consent and false matches | Inspect a fictional profile export and a generated image | Write an exposure audit distinguishing observations from inferences | Remove a deliberate false match and explain why it failed. |
| 9 | File metadata, SHA-256 and evidence handling | Hash an original synthetic clip and a modified copy | Create an evidence manifest with acquisition time and provenance | Confirm the original matches and the changed copy fails verification. |
| 10 | Incident timelines and clock offsets | Sort a prepared set of camera and service records | Produce a short forensic report with event times and uncertainty | Rebuild the sequence independently from the same inputs. |

### Days 11–20 · Isolated camera and monitoring foundations

| Day | Hour 1 · Understand | Hour 2 · Try | Hour 3 · Build | Hour 4 · Verify and retain |
|---|---|---|---|---|
| 11 | Threat models, authentication, access control and assessment scope | Review a fictional camera configuration and a public vendor advisory | Write a component inventory, trust boundaries and risk register | Document evidence, impact, remediation and a defensive verification for one finding. |
| 12 | Sensors, DVR/NVR, codecs, RTSP/RTP and bandwidth | Compare two encodings of one generated scene | Generate a short local clip with reproducible scene labels | Check dimensions, duration and hash. Measure encoded size. |
| 13 | Loopback, internal networking and service exposure | Confirm the lab topology and play the generated clip locally | Provide a simulated camera interface and heartbeat, confined to the intended lab interface | Verify local playback, expected access boundary and clean shutdown. |
| 14 | Roles, session handling, encryption and logging | Review allowed and denied actions for fictional viewer and administrator roles | Apply access checks to the simulated interface and log outcomes | Test both roles, review logged fields and save the access matrix. |
| 15 | Camera hardening and availability | Compare two sample configurations and inspect own lab traffic | Add a heartbeat timeout and configuration checklist | Stop and restart the synthetic feed. Record outage, recovery and observed exposure. |
| 16 | Python types, loops, functions and exceptions | Read a short telemetry CSV with one bad record | Build a small parser with input validation and useful errors | Run tests with valid, empty and malformed input. |
| 17 | JSON, configuration, logging and reproducibility | Read threshold settings and compare dictionary fields | Define the event schema and run configuration | Reject invalid thresholds and missing units with specific messages. |
| 18 | Sequence numbers, timestamps and stale sources | Arrange records with gaps, duplicates and out-of-order arrivals | Build a telemetry availability monitor | Test each fixture and retain its expected event sequence. |
| 19 | Socket basics, polling, queues and concurrency | Compare sequential and queued processing of local fixtures | Separate record collection from event processing | Measure backlog and exercise clean shutdown with a short stream. |
| 20 | Unit tests, replay clocks and reliability | Replay a fixed input twice | Connect the parser, monitor and JSON Lines export | Compare ordered outputs and document reproducibility conditions. |

### Days 21–30 · Computer vision, AI and first integrated replay

| Day | Hour 1 · Understand | Hour 2 · Try | Hour 3 · Build | Hour 4 · Verify and retain |
|---|---|---|---|---|
| 21 | Pixels, channels, frame rate and coordinates | Read the first and last synthetic frames with OpenCV | Write a frame reader that records frame ID and capture time | Check colour ordering, dimensions and end-of-file behaviour. |
| 22 | Greyscale, filtering, thresholding and contours | Vary lighting and object size on generated scenes | Build a threshold-based motion baseline | Save annotated frames and identify a false detection. |
| 23 | Background subtraction, motion and lighting change | Replay an intrusion and a scene-wide lighting change | Build a fixed polygon and an overlap rule | Test boundary crossings and a moving object outside the polygon. |
| 24 | Projection, calibration and perspective | Map four known points on a synthetic plane | Overlay a landing-area polygon in image coordinates | Measure reprojection error on unused points and record the planar assumption. |
| 25 | Ground truth, class balance and data leakage | Label complete runs and reserve held-out scenarios | Create a scene manifest and per-run split | Check that frames from one run never span training and test sets. |
| 26 | Features, supervised learning and model selection | Compare an interpretable feature-based detector with the baseline | Add a selectable classifier or detector; record data and model licences | Use validation runs to choose a threshold and freeze it. |
| 27 | Bounding boxes, IoU, precision–recall and inference cost | Evaluate detections against labelled boxes | Benchmark the baseline; try a small licensed pretrained model if feasible | Report IoU rule, precision, recall and latency. Mark model-specific metrics pending if deferred. |
| 28 | Authentication event rules and time windows | Replay synthetic successful and failed sign-ins | Implement a configurable event-count rule with a recovery condition | Test boundary timestamps, a benign retry and duplicate records. |
| 29 | Source health and event correlation | Replay separate and overlapping camera and telemetry outages | Merge sources on the replay clock and propagate unknown observations | Verify that a frozen camera cannot keep reporting the area clear. |
| 30 | End-to-end acceptance and reproducibility | Run clear, intrusion, outage and recovery cases | Package a single offline replay entry point and incident report | Run all MVP acceptance cases and keep the configuration, commit and measured exceptions. |

### Days 31–40 · Medical-UAV simulation and aerospace vision

| Day | Hour 1 · Understand | Hour 2 · Try | Hour 3 · Build | Hour 4 · Verify and retain |
|---|---|---|---|---|
| 31 | East–north–up coordinates, units and mission phases | Sketch start, pickup, delivery and a designated home site | Generate a deterministic 500 m outbound reference trajectory | Measure path length and check axes, units and endpoint. |
| 32 | SITL, autopilot, ground station and simulator roles | Review disk/graphics capacity and a matched PX4/Gazebo toolchain | Run a simple SITL scenario if feasible, otherwise add a replay adapter | Record exact source, versions, run status and a sample telemetry row. |
| 33 | ROS 2 nodes, topics, clocks and MAVLink message roles | Follow a simulated position message from publisher to observer | Map timestamps and fields to the common schema using a fixture or simulator | Compare message rates and document any clock offset. |
| 34 | GNSS errors, GPS/NavIC availability and sensor fusion | Simulate a repeatable outage against known ground truth | Add separate receiver and fused position series | Plot errors, mark missing estimates and record assumptions on receiver noise. |
| 35 | Waypoints, A*, RRT and route evaluation | Compare candidate paths on a synthetic map | Link a selected civilian delivery path to the replay | Check endpoint, path length, configuration and reproducibility of random seeds. |
| 36 | Landing-area occupancy, visibility and uncertainty | Generate clear, obstructed and unobservable approach views | Build a three-state area indicator | Compare outputs against labelled intervals, including unknown. |
| 37 | Optical flow, stabilisation and camera motion | Apply known image shifts to a synthetic aerial scene | Estimate and compensate image motion | Compare estimated and imposed motion and inspect low-texture failure. |
| 38 | Runway debris and false alarms | Generate a tiny runway scene at two object scales | Reuse the region detector for foreign-object evidence | Report detections and misses by object size. |
| 39 | Aircraft surface inspection and texture | Inspect synthetic scratch, stain and intact patches | Build a simple defect-candidate visualisation | Compare contrast sensitivity and record the gap to real inspection. |
| 40 | Earth observation, terrain and disaster imagery | Examine a synthetic or openly licensed flood scene | Map a coverage area and candidate review zones | Document provenance, scale and one failure case; retain the map. |

### Days 41–50 · Avionics, MATLAB and engineering evaluation

| Day | Hour 1 · Understand | Hour 2 · Try | Hour 3 · Build | Hour 4 · Verify and retain |
|---|---|---|---|---|
| 41 | Avionics domains, flight controls, FMS and partitioning | Compare ARINC 429, MIL-STD-1553B and AFDX conceptually | Draw a simulated data-flow diagram identifying ARINC 653's partitioning role | Trace one sensor sample and record timing assumptions. |
| 42 | Telemetry integrity, authenticity, freshness and replay | Compare valid, altered and stale fictional records | Add verification to a training record format with a local test key | Check the three outcomes and confirm logs omit key material. |
| 43 | Plausibility checks and redundancy | Compare simulated altitude and vertical-speed channels | Add cross-sensor consistency checks and reason codes | Test a gradual drift, a step and a valid manoeuvre. |
| 44 | Fault detection, degraded state and recovery | Replay delayed telemetry and a simulated sensor failure | Add observable state transitions and recovery criteria | Check every transition against a small truth table. |
| 45 | Safety assessment, security assessment and development assurance | Check publishers for applicable DO-178, DO-254, DO-326, DO-356, ARP4754 and ARP4761 revisions and scope | Create a standards map and one educational traceability example | Link each claim to its publisher and distinguish prototype evidence from certification evidence. |
| 46 | Trajectory equations, sampling and coordinate frames | Import the same synthetic route into MATLAB | Write a standalone 3D trajectory animation | Check endpoints, axis labels and units against the reference CSV. |
| 47 | Measurement variance and inverse-variance weighting | Generate seeded GPS and NavIC errors with an outage | Plot separate and fused estimates with availability | Compute position RMSE and maximum error with an explicit valid-sample policy. |
| 48 | Prediction, correction and Kalman gains | Hand-check one update for a constant-velocity model | Implement a standalone MATLAB filter replay | Compare raw and filtered error on identical measurements. |
| 49 | Flight dynamics, PID and link timing | Study a simulated altitude step and delayed samples | Build a small MATLAB or Simulink altitude loop with a telemetry log | Measure overshoot, settling and sample age using stated definitions. |
| 50 | Controlled comparisons, units and timing | Feed a single labelled CSV to Python and MATLAB | Produce matched metrics and a discrepancy table | Reconcile timestamp/index conventions and report remaining differences. |

### Days 51–60 · Dashboard, reproducibility and portfolio

| Day | Hour 1 · Understand | Hour 2 · Try | Hour 3 · Build | Hour 4 · Verify and retain |
|---|---|---|---|---|
| 51 | Operator questions and dashboard layout | Sketch video, mission, source health and incident panels | Connect a local dashboard to saved replay output | Open a fresh run and verify the simulation label and units on every relevant panel. |
| 52 | Playback state, freshness and rendering cost | Pause, seek and replay the same clip | Synchronise video, telemetry and event cursors | Check the first, middle and last frames for alignment. |
| 53 | Incident triage, audit history and export | Trace one alert back to its raw synthetic evidence | Add incident filtering and explicit CSV/JSON export | Verify export count, run ID, units and timestamps against the timeline. |
| 54 | Accessibility, themes and responsive layout | Compare dark/light views and a narrow viewport | Add health indicators with text and colour | Check outage, recovery and empty states without relying on colour alone. |
| 55 | Integration and fault containment | Run the complete demo with one stream missing | Fix a reproduced integration defect and document its cause | Re-run the scenario and preserve a regression test and screenshots. |
| 56 | Test design, CI and reproducible environments | Run tests from a clean environment | Add a minimal CI workflow and reproducible install instructions | Record actual pass/fail results, elapsed time and outstanding issues. |
| 57 | Baseline comparisons, uncertainty and measurement bias | Run frozen settings on held-out scenarios | Export confusion counts, unknown fraction, latency and resource use | Check denominators, failure cases, run count and machine details. |
| 58 | Related work and research novelty | Read relevant peer-reviewed papers and verify bibliographic details | Build a comparison table and write a defensible research-gap statement | Decide whether evidence supports a paper, an engineering report or more experiments. |
| 59 | Release quality, dataset licences and reproducibility | Follow README instructions from a clean checkout | Prepare documentation, licence, security policy, citation and a short demo | Review file history and screenshots for private data before publication. |
| 60 | Communicating engineering decisions | Deliver the demo and answer a mock technical interview | Prepare a tested release, portfolio entry and results-based résumé bullets | Publish when ready; record the release tag, known limits and next research experiment. |

## 7. Milestone checklist

- [x] Project overview, architecture, MVP acceptance cases and 240-hour plan prepared.
- [ ] Day 1 · Verify actual Kali output, then create and check the local workspace.
- [ ] Day 5 · Restore a sample backup and verify the Git hygiene rules.
- [ ] Day 10 · Reproduce an evidence timeline from hashed fixtures.
- [ ] Day 15 · Demonstrate a synthetic camera outage and recovery in the isolated lab.
- [ ] Day 20 · Reproduce a validated telemetry replay.
- [ ] Day 25 · Verify the vision fixtures and per-run split.
- [ ] Day 30 · Pass the integrated MVP scenarios and retain the actual report.
- [ ] Day 35 · Integrate the medical-delivery trajectory and document telemetry provenance.
- [ ] Day 40 · Evaluate the landing-area and runway examples and log their limitations.
- [ ] Day 45 · Demonstrate a simulated avionics fault and recovery with traceable evidence.
- [ ] Day 50 · Reconcile Python and MATLAB results for the same input.
- [ ] Day 55 · Demonstrate the integrated dashboard under a missing-stream condition.
- [ ] Day 60 · Reproduce the release and present the measured outcomes.

## 8. Risk register and evaluation

| Risk | Where it becomes visible | Response or metric |
|---|---|---|
| VM storage or memory pressure | Disk fills during encoding, frame times increase or the desktop swaps | Measure disk use, available memory and capture-to-processing delay. Shorten clips or use offline replay. |
| A frozen view looks clear | The same frame persists during a camera outage | Monitor frame sequence and age. Report stale/unknown. A static scene with fresh frames is a different case. |
| Clock errors resemble transport latency | Events appear before their inputs or align differently between programs | Use one replay clock, preserve receipt and observation times, and measure clock offset explicitly for live adapters. |
| A simulation gives overconfident results | Similar generated scenes yield high scores | Separate runs by scene/seed, disclose synthetic provenance, test unseen lighting and include difficult negatives. |
| Missing data inflates accuracy | Metrics silently drop unavailable samples | Report valid sample count, total eligible count and availability alongside conditional error. |
| Sensitive material enters Git | Credentials, personal identifiers or raw traffic appear in examples | Use fictional labels, small synthetic fixtures, public-safe identity, ignore rules and staged-diff review. |
| Planned scope exceeds 240 hours | Robotics setup or model training consumes the integration window | Keep the replay milestone; carry deferred modules into an extension log with a concrete next test. |
| A demo is mistaken for operational evidence | A landing assessment or inspection label is interpreted as flight approval | Label simulations and unknowns in each output. Operational use requires separate validation and applicable assurance work. |

**Metric conventions for the first report**

| Metric | Definition and reporting rule |
|---|---|
| Precision and recall | Precision = TP/(TP+FP). Recall = TP/(TP+FN). Define the scoring unit in advance, such as one labelled interval with at most one matched alert. |
| F1 and false-positive rate | F1 = 2TP/(2TP+FP+FN). False-positive rate = FP/(FP+TN). For the latter use defined negative windows. Write “undefined” for a zero denominator. |
| Source availability | Fresh scheduled observations / scheduled observations. Record expected sample rate and timeout. |
| Position RMSE | Square each valid Euclidean position error, average, then take the square root. Report dimensions, frame, valid count and coverage. |
| False-clear rate | Labelled obstructed windows reported clear / all labelled obstructed windows. Also report the unknown rate and the count of correctly detected obstructions. Score unavailable-ground-truth windows separately. |
| Alert delay and speed | Alert delay = first matching alert time − event onset on the same clock. Report missed events separately. Processing FPS = frames processed / measured wall-clock seconds. |

## 9. Day 1 lesson · Inspect the existing Kali guest

**Lesson 1A objective.** Identify the running guest, its CPU architecture, available compute and project disk space. Establish whether Python, its environment modules and Git are visible. This is the first practical checkpoint.

**Working principle.** The physical host runs VirtualBox. The Kali guest runs its own kernel and file systems. Its terminal opens a shell that launches programs inside that guest. A project directory groups your work. A Python virtual environment gives that project its own package locations; Git records selected source and documentation changes. Guest RAM affects processing headroom; the project filesystem stores the recordings.

```mermaid
flowchart TD
    Terminal["Terminal inside Kali"] --> OS["Identify guest and architecture"]
    Terminal --> Capacity["Read guest CPU, RAM and disk"]
    Terminal --> Tools["Check Python and Git"]
    OS --> Review["Review actual output"]
    Capacity --> Review
    Tools --> Review
    Review -->|Ready| Setup["Next checkpoint: project directory"]
    Review -->|Missing or unclear| Diagnose["Explain the finding and verify the remedy"]
    Diagnose --> Review
```

**Software and hardware.** The existing host, VirtualBox, Kali guest and a terminal are sufficient for inspection. Installation commands for this checkpoint: none. You can run each line separately so an error identifies the exact check that failed.

### Copy into the Kali terminal

```bash
grep -E '^(PRETTY_NAME|ID)=' /etc/os-release
uname -m
systemd-detect-virt
nproc
free -h
df -h --output=size,avail,pcent "$HOME"
python3 --version
python3 -IB -c 'import venv, ensurepip; print("venv and ensurepip available")'
git --version
```

### Command reference and expected output

| Command | What the syntax means | What to read and why |
|---|---|---|
| `grep -E '^(PRETTY_NAME\|ID)=' /etc/os-release` | `grep` selects matching lines. `-E` enables extended patterns, `^` anchors the start, parentheses group alternatives and the vertical bar means “or”. | Two release fields, typically including `ID=kali`. The release file identifies the userspace distribution. |
| `uname -m` | `-m` asks for the machine architecture. | A label such as `x86_64` or `aarch64`. Architecture matters for prebuilt packages. |
| `systemd-detect-virt` | Queries the detected virtualization technology. | VirtualBox commonly yields `oracle`. A different result or `none` deserves a check against VirtualBox Manager. |
| `nproc` | Prints the available processing-unit count seen by this process. | An integer. Use it when budgeting simultaneous video and telemetry processing. |
| `free -h` | `-h` uses human-readable memory units. | In the `Mem:` row, read `total` and `available`. Linux can reuse some cached memory. |
| `df -h --output=size,avail,pcent "$HOME"` | Reports the filesystem containing the quoted home-directory path. `--output` selects size, available space and percentage used. | Read `Avail` for the intended project location. This omits the mount path and device name. |
| `python3 --version` | Asks the interpreter for its version and exits. | Retain the complete version string for reproducibility. |
| `python3 -IB -c '…'` | `-I` runs in isolated mode, `-B` avoids bytecode-cache writes and `-c` runs the quoted code. Python imports two modules, then prints a confirmation. | The confirmation shows the modules can be imported. Creating a working venv with pip is a separate setup test. |
| `git --version` | Asks the local Git executable to identify itself. | A Git version string confirms the command is available. A remote account is unnecessary here. |

**Example interpretation.** A line saying `venv and ensurepip available` means both imports succeeded. A `ModuleNotFoundError` naming `ensurepip` identifies the missing import for that interpreter. Neither observation measures disk headroom or proves that environment creation succeeded. The VM's real results belong in the record after review.

**Verification cases.** (1) Release fields identify Kali and the virtualization result is consistent with VirtualBox. (2) Memory and disk output have readable units and the correct target filesystem. (3) Python, module imports and Git each produce their own result. A missing command, surprising VM label or import failure is a valid finding to paste. If the shell is PowerShell or the distribution is unexpected, reopen Terminal inside the running Kali guest. If an architecture label or unit is unfamiliar, share the literal output. No screenshots, usernames, IP addresses, tokens or full environment dumps are required.

**Practice assignment.** Using your own disk output, estimate how many one-minute clips encoded at 1 Mbit/s would fit in a 100 MB *media budget*. Show your unit conversion, then explain why the estimate differs from the uncompressed RGB calculation above. Keep guest free space and the project's chosen media budget separate.

**Five revision questions**

1. Which field identifies the guest distribution, and which command reports architecture?
2. How can a guest have fewer available processing units than the physical host?
3. Which memory column is useful when deciding whether to start another program?
4. What does the argument `"$HOME"` tell `df` to measure?
5. What experiment would verify a venv beyond importing its modules?

**Interview questions**

- How would you prove a Python dependency was installed into the intended project environment?
- Two people obtain the same detection count but different FPS. Which environment details and timing methods would you compare?

**Lab notebook and Git.** After verification, document only the guest distribution, architecture, guest CPU count, RAM, available project disk, Python/Git versions, module status and any corrected issue in `docs/day-01.md`. A suitable first commit message after the local setup passes is `docs: record verified Kali development environment`. Keep the nine-line command block above as your Notepad cheat sheet.

**End of checkpoint 1A.** Paste the nine command outputs, including any errors. After review, the remaining Day 1 checkpoints are (B) check the intended home-directory location and create or inspect `~/SentinelCam-AI`, (C) create and verify its `.venv`, and (D) initialize and verify its local Git repository and first commit. Each checkpoint uses the preceding terminal output. The repository and Python environment have yet to be created or verified on your machine. [Python venv](https://docs.python.org/3/library/venv.html) · [Git initialization](https://git-scm.com/docs/git-init) · [Virtualization detection](https://www.freedesktop.org/software/systemd/man/262/systemd-detect-virt.html)
