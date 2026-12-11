# Optional integrations

The core has two Python dependencies. Use a separate environment for optional tools according to the resources available on your machine. The main README covers the working application, which already includes a classifier and camera replay.

| Extension | Additional requirement | Input and output | Release verification |
|---|---|---|---|
| MATLAB navigation | MATLAB with readtable, tiledlayout and animatedline | Bundled synthetic telemetry and truth → 3-D trajectory animation, horizontal errors, printed RMSE | Script supplied; no MATLAB runtime available in the build environment |
| Simulink altitude loop | MATLAB and Simulink | In-memory feedback model of an illustrative vertical plant → simulated response | Script supplied; runtime execution pending |
| PX4 SITL offline log | Local SITL .ulg with vehicle_local_position and Python package pyulog | Valid NED positions → ENU CSV with relative estimator time | Coordinate transform and valid flags unit-tested; reading a real ULog requires a compatible file and parser |
| ROS 2 replay | Configured ROS 2 environment with rclpy and std_msgs (e.g. Jazzy on Ubuntu 24.04) | Saved run.json → local ROS topic /sentinelcam/replay with JSON String messages | Adapter supplied; full ROS environment not exercised |
| OpenCV motion | opencv-python-headless | Consecutive PNG frames → CSV rows of changed-pixel counts | Adapter supplied; optional dependency untested here |
| YOLO inference | Compatible Ultralytics installation and trusted, locally stored licensed weights | One generated frame → class, score and box JSON | Adapter supplied; weights and external model accuracy not included |
| Browser acceptance | Node for DOM tests; Playwright and Chromium for full browser interaction | Local web console → assertions on sign-in, scrubbing, playback, mobile width and downloads | DOM test and desktop WebKitGTK interaction checks executed; the separate Chromium job is configured in CI |

**Check existing tools.** Use the interpreter intended for the extension.

```bash
python -m pip show pyulog opencv-python-headless ultralytics
```

If you choose an extension and its package is absent, install only that package into the relevant environment. Example for the standalone PX4 log exporter:

```bash
python -m pip install pyulog
python integrations/px4_ulog_to_csv.py YOUR-SITL-LOG.ulg runs/position-enu.csv
```

Use an existing output parent directory. The exported position is an estimator output. Establish the origin and source independently before comparing it with simulation truth. The core synthetic benchmark expects its own two-receiver and truth CSV contracts. This adapter provides a separate analysis export.

Run MATLAB from the project root with:

```matlab
run('matlab/sentinel_navigation.m')
run('matlab/sentinel_altitude_loop.m')
```

The altitude loop uses a linear plant 1/(s²+0.8s), an illustrative PID controller and a 20 m target. It does not model the actual medical UAV's propulsion or airframe.

With a configured ROS environment active:

```bash
python3 integrations/ros2_replay.py demonstrations/medical-delivery/run/run.json
```

In a second terminal with the same ROS distribution and localhost discovery policy, observe the topic:

```bash
ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST ros2 topic echo /sentinelcam/replay
```

The publisher only replays records. PX4, Gazebo, QGroundControl and a bridge to an autopilot are external tools. Refer to their matching release documentation for a full SITL installation. [ROS 2 Jazzy](https://www.openrobotics.org/blog/2024/5/ros-jazzy-jalisco-released) · [PX4 Ubuntu setup](https://docs.px4.io/v1.17/en/dev_setup/dev_env_linux_ubuntu) · [PX4 ULog parser](https://github.com/PX4/pyulog)

For local computer vision extensions, after installing the required package in its environment:

```bash
python integrations/opencv_motion.py demonstrations/medical-delivery/fixture
python integrations/yolo_local.py YOUR-TRUSTED-MODEL.pt demonstrations/medical-delivery/fixture 56
```

The pixel-motion example skips gaps between frames. A general-purpose trained model may return no boxes on schematic objects. Check the licence for your specific code, weights and outputs before redistributing them. [Model prediction interface](https://docs.ultralytics.com/modes/predict/)
