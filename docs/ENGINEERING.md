# Engineering notes and reproducibility

## Coordinates, timing and observation health

The reference mission climbs to 20 m over the first 10% of the run, cruises east from 0 to 500 m until 84% of the elapsed time, then descends vertically. This is a prescribed trajectory. Payload dynamics, wind, pilot action, optical geometry of the UAV and autopilot control are outside this model. The synthetic camera is a fixed landing-area monitor. The separate grid planner explores a different map and its detour length should be compared with the map's 500 m endpoint displacement.

Each camera observation has a capture tick. Telemetry has an observation time and sequence number. A source is fresh while elapsed time since the last observation is strictly less than its configured timeout. Gaps are detected even with unchanged scenery because freshness depends on sample arrival. The assumption is that a newly numbered frame is a new observation; an upstream device repeating frozen pixels with new timestamps would require an independent freeze detector.

The raw baseline retains its last valid observation. The improved method compensates for a global colour offset using a reference strip, computes a changed-pixel mask inside the pad, and produces an occupancy estimate only while the camera is fresh. The foreground bounding box encloses the mask. Multiple distinct objects can merge into one box. The calibration assumes a fixed viewpoint and a clean reference image.

## Model and measurements

For each ROI mask, the feature vector is the changed-pixel count divided by 200 and the maximum number of changed pixels in one row divided by 17. The class probability is the logistic function of a learned linear score. Training minimizes binary cross-entropy with a small L2 penalty on the feature weights. Training scenes use eight calibration seeds (100 through 107), five lighting offsets and two occupancy labels. The default evaluation uses seed 42 and a separate temporal sequence. The shared rendering template makes this an easy synthetic task. Avoid calibration seeds when constructing additional held-out runs.

The decision cutoff is 0.5. The per-pixel difference threshold is 26 in 8-bit intensity. Both settings are fixed in the release. They were not fitted on field imagery. Replay ignores truth labels until after it has completed its observation timeline. The classifier is trained locally in memory at replay startup. No model download is needed.

For independent unbiased receiver measurements with known scalar standard deviations, minimizing weighted squared error gives weights proportional to inverse variance. Here GPS uses σ = 3 m and NavIC uses σ = 2.5 m per horizontal axis. With one receiver available, fusion uses its observation. The covariance of the fused coordinate is the reciprocal of the summed precision. Correlated receiver errors violate the independence assumption.

The Kalman state is [east, north, east velocity, north velocity]. Its transition integrates velocity for the actual interval Δt. Process covariance is 2GGᵀ, with position rows of G equal to (Δt²/2)I and velocity rows equal to Δt I. Measurement covariance uses the fusion variance. The filter emits estimates at received telemetry times. Metrics use the common local ENU frame.

| Metric | Definition used here |
|---|---|
| Horizontal RMSE | Square root of the mean of squared two-dimensional distances to truth over available estimates |
| Availability | Count of estimates divided by scheduled one-second epochs, including both endpoints |
| Precision | Correct blocked ticks divided by all reported blocked ticks |
| Recall | Correct blocked ticks divided by all truly obstructed ticks, including obscured intervals |
| False-clear rate | Truly obstructed ticks reported clear divided by all truly obstructed ticks |
| Unknown fraction | Unknown ticks divided by all decision ticks |
| Mask IoU | True-positive pixels divided by the union of predicted and labelled pixels |
| Inference latency | Wall-clock duration of both occupancy methods on each received, decoded frame. File I/O and rendering are excluded. |

Undefined ratios are represented by JSON null. A single run cannot establish confidence intervals or which GNSS constellation is generally more accurate. For comparative evaluation, vary seeds, shapes, lighting, camera placement and failure intervals; use a paired timestamp subset for an accuracy-only GNSS comparison.

## File contracts

| File | Required contents |
|---|---|
| fixture.json | Format version, source, scenario and configuration |
| frames.csv | Increasing integer tick and matching relative PNG path |
| empty-pad.png | 240 × 136 RGB calibration scene |
| telemetry.csv | Integer-second observation time, sequence number, paired receiver coordinates, altitude and barometer in m, speed in m/s, battery percentage, phase |
| auth.jsonl | Fictional record ID, time in s, user alias and success/failure outcome |
| truth.csv | One labelled row per tick with occupancy and reference ENU position |
| manifest.json | SHA-256 of files under the corresponding fixture or run |
| run.json | Shared replay data for the dashboard, samples, events, configuration and metrics |
| timeline.csv / incidents.csv | Per-tick observations / event transitions |
| metrics.json | Classification counts and ratios, navigation statistics and host-specific processing times |

Run any available project command with `--help`. Configuration overlays support fps (1–12), seconds (60–180), seed (nonnegative 32-bit integer), camera and telemetry timeouts (0.1–10 seconds), login window (1–60 seconds) and failed-login count (1–20). Numeric limits are validated before generation. The incident times are fixed examples in the first minute. Source directories are intended for locally generated project fixtures. An existing destination is preserved on retries. After a crash, a stale adjacent lock directory may require review before reusing the output name.

## Aerospace studies

The grid cell size is 10 m. A* uses four neighbours, equal step cost and a Manhattan-distance heuristic. The RRT variant extends one adjacent free cell toward a sampled grid point. Each exported vertex and step is collision-checked on this 2-D map. Obstacle clearance, vehicle envelope and turn radius remain separate engineering questions.

The flood example thresholds (green − NIR)/(green + NIR) using synthetic reflectance. The surface study thresholds synthetic dark marks. The runway study compares synthetic pixels against a fixed calibration image. Each experiment generates predicted and reference masks and reports pixel IoU. The bundled comparison images show input, prediction and truth from left to right. All assets are generated by this repository.

## References

- [Python virtual environments](https://docs.python.org/3/library/venv.html)
- [NumPy reference](https://numpy.org/doc/stable/reference/)
- [Pillow documentation](https://pillow.readthedocs.io/)
- [Kali Python package guidance](https://www.kali.org/docs/general-use/python3-external-packages/)
- [Oracle VirtualBox internal networking](https://docs.oracle.com/en/virtualization/virtualbox/7.2/user/networkingdetails.html)
- [PX4 local position message](https://docs.px4.io/main/en/msg_docs/VehicleLocalPosition)
- [Open Robotics Jazzy platforms](https://www.openrobotics.org/blog/2024/5/ros-jazzy-jalisco-released)
- [MATLAB Linux requirements by release](https://www.mathworks.com/support/requirements/matlab-linux.html)
