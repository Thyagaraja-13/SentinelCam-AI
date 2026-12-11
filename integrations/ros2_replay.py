"""Publish a saved synthetic run as JSON strings on a local ROS 2 training topic."""
import argparse
import json
import os
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_json", type=Path)
    args = parser.parse_args()
    os.environ["ROS_AUTOMATIC_DISCOVERY_RANGE"] = "LOCALHOST"
    try:
        import rclpy
        from std_msgs.msg import String
        data = json.loads(args.run_json.read_text(encoding="utf-8"))
        if data["source"] != "synthetic":
            raise ValueError("Expected synthetic replay")
        fps = float(data["config"]["fps"])
        if not 1 <= fps <= 12:
            raise ValueError("Invalid sample frequency")
    except (ImportError, OSError, ValueError, KeyError) as err:
        parser.exit(1, f"Setup error: {err}\n")
    rclpy.init(args=[])
    node = rclpy.create_node("sentinelcam_replay")
    pub = node.create_publisher(String, "/sentinelcam/replay", 10)
    samples = iter(data["samples"])
    complete = False

    def step():
        nonlocal complete
        sample = next(samples, None)
        if sample is None:
            complete = True
        else:
            pub.publish(String(data=json.dumps(sample, allow_nan=False)))

    node.create_timer(1 / fps, step)
    try:
        while rclpy.ok() and not complete:
            rclpy.spin_once(node, timeout_sec=1)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
