
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "sdk" / "python"))

from atlas_client import AtlasClient


def move(client, position, yaw, speed=0.30):
    result = client.move_to_pose(
        client.create_top_down_pose(position, yaw),
        {"speedScale": speed, "mode": "linear"}
    )

    if result.get("ok") is False:
        raise RuntimeError(
            f"Movement failed: {result.get('code')} - "
            f"{result.get('message')}"
        )

    return result


def run_mission(client):
    env = client.scan_environment()["data"]

    objects = env["objects"]
    destination = env["destination"]
    obstacles = env["obstacles"]

    target = next(
        obj for obj in objects
        if obj["id"] == destination["targetObjectId"]
    )

    obj_pose = client.get_object_pose(target["id"])["data"]

    source = obj_pose.get("position", target["position"])
    yaw = obj_pose.get("yaw", target.get("yaw", 0))
    dest = destination["position"]

    object_size = target.get("size", [0.07, 0.07, 0.08])
    object_radius = max(object_size[0], object_size[1]) / 2

    # Check whether a tall cylindrical obstacle exists.
    pillar = next(
        (
            obstacle for obstacle in obstacles
            if obstacle.get("type") == "cylinder"
        ),
        None
    )

    if pillar:
        # Travel around the pillar instead of over it.
        carry_z = max(0.28, source[2] + 0.16)

        clearance = (
            pillar["radius"] + object_radius + 0.06
        )

        route_x = pillar["position"][0] - clearance

        # Keep the route inside the workspace.
        workspace = env.get("workspace", {})
        x_min = workspace.get("xMin", -0.75)
        x_max = workspace.get("xMax", 0.85)

        if route_x < x_min + 0.05:
            route_x = pillar["position"][0] + clearance

        if route_x > x_max - 0.05:
            raise RuntimeError("No safe side route around pillar")

        waypoints = [
            [route_x, source[1], carry_z],
            [route_x, dest[1], carry_z],
            [dest[0], dest[1], carry_z]
        ]

    else:
        # Find a safe vertical corridor between overlapping box obstacles.
        half_height = object_size[2] / 2
        clearance = 0.04
        corridors = []

        boxes = []
        for obstacle in obstacles:
            size = obstacle.get("size")
            if size and len(size) >= 3:
                center = obstacle["position"]
                boxes.append({
                    "xmin": center[0] - size[0] / 2,
                    "xmax": center[0] + size[0] / 2,
                    "ymin": center[1] - size[1] / 2,
                    "ymax": center[1] + size[1] / 2,
                    "bottom": center[2] - size[2] / 2,
                    "top": center[2] + size[2] / 2
                })

        for lower in boxes:
            for upper in boxes:
                if lower["top"] >= upper["bottom"]:
                    continue

                overlap_x = min(lower["xmax"], upper["xmax"]) - max(lower["xmin"], upper["xmin"])
                overlap_y = min(lower["ymax"], upper["ymax"]) - max(lower["ymin"], upper["ymin"])

                if overlap_x <= 0 or overlap_y <= 0:
                    continue

                low_z = lower["top"] + half_height + clearance
                high_z = upper["bottom"] - half_height - clearance

                if high_z > low_z:
                    corridors.append((high_z - low_z, (low_z + high_z) / 2))

        if corridors:
            carry_z = max(corridors, key=lambda item: item[0])[1] - 0.06
        else:
            obstacle_tops = []
            for obstacle in obstacles:
                center_z = obstacle["position"][2]
                if "height" in obstacle:
                    height = obstacle["height"]
                elif "size" in obstacle:
                    height = obstacle["size"][2]
                else:
                    height = 0
                obstacle_tops.append(center_z + height / 2 + half_height + clearance)

            carry_z = max([0.40, source[2] + 0.16] + obstacle_tops)

        waypoints = [[dest[0], dest[1], carry_z]]

    above_source = [
        source[0],
        source[1],
        carry_z
    ]

    grasp_pose = [
        source[0],
        source[1],
        source[2] + 0.025
    ]

    client.open_gripper()

    # Pick the object, retrying if necessary.
    for attempt in range(3):
        move(client, above_source, yaw, 0.30)
        move(client, grasp_pose, yaw, 0.20)

        client.close_gripper()
        grip = client.inspect_gripper()

        if grip.get("data", {}).get("holdingObjectId") == target["id"]:
            break

        client.open_gripper()
    else:
        raise RuntimeError("Unable to grasp EM-01")

    # Lift the object.
    move(client, above_source, yaw, 0.25)

    # Follow the calculated safe route.
    for waypoint in waypoints:
        move(client, waypoint, yaw, 0.25)

    # Release at the correct height.
    grasp_offset = grasp_pose[2] - source[2]

    release_pose = [
        dest[0],
        dest[1],
        dest[2] + grasp_offset
    ]

    move(client, release_pose, yaw, 0.20)

    client.open_gripper()

    status = client.get_mission_status()
    print("Mission status:", status)

    return status


if __name__ == "__main__":
    with AtlasClient() as client:
        run_mission(client)
