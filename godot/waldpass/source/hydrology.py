"""Author local channels in the existing terrain and derive water and wetness."""
import numpy as np
from PIL import Image

from terrain import distance_field, smoothstep


def spline(anchors, interval=4.0):
    anchors = np.asarray(anchors, dtype=float)
    points = []
    for i, (a, b) in enumerate(zip(anchors, anchors[1:])):
        p = anchors[max(0, i - 1)]
        q = anchors[min(len(anchors) - 1, i + 2)]
        t = np.linspace(0, 1, max(2, int(np.ceil(np.linalg.norm(b - a) / interval))), endpoint=False)[:, None]
        points.extend(0.5 * (2*a + (b-p)*t + (2*p-5*a+4*b-q)*t*t + (-p+3*a-3*b+q)*t*t*t))
    points.append(anchors[-1])
    return np.asarray(points)


def profile(watersheds, heights, x, z, elevation, route_clearance):
    wetness = np.zeros(heights.shape)
    water_depth = np.zeros(heights.shape)
    water = []
    pool_levels = {f["name"]: float(elevation(*f["center"])) - 0.13 for f in watersheds["pools"]}
    # Only the specified narrow reaches are cut. Contract corridors are
    # excluded and remain as authored even if a future reach comes close.
    for feature in watersheds["streams"]:
        path = spline(feature["points"])
        path[:, 0] = np.clip(path[:, 0], x.min(), x.max())
        path[:, 1] = np.clip(path[:, 1], z.min(), z.max())
        raw = elevation(path[:, 0], path[:, 1])
        run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
        level = np.minimum.accumulate(raw - 0.18 + 0.007 * run) - 0.007 * run
        if feature.get("into"):
            outlet = pool_levels[feature["into"]]
            level = np.maximum(level, outlet)
            level[-1] = outlet
        points = np.column_stack((path[:, 0], level, path[:, 1]))
        width = feature["widthM"]
        distance, surface = distance_field(x, z, points, width + 15)
        weight = (1 - smoothstep((distance - width * 0.48) / 11)) * route_clearance
        depression = np.where(weight > 0, np.minimum(heights, surface - 0.39 + 0.37 * (distance / width) ** 2), heights)
        heights += (depression - heights) * weight
        wetness = np.maximum(wetness, (1 - smoothstep(distance / (width + 13))) * route_clearance)
        water_depth = np.maximum(water_depth, np.where(distance < width / 2, np.maximum(surface - heights, 0), 0))
        left, right = stream_edges(path, level, width)
        water.append({"name": feature["name"], "kind": "stream", "waterline": level.round(4).tolist(),
                      "mesh": strip(left, right)})
    for feature in watersheds["pools"]:
        cx, cz = feature["center"]
        rx, rz = feature["radius"]
        angle = np.radians(feature["rotation"])
        u, v = x - cx, z - cz
        s, c = np.sin(angle), np.cos(angle)
        local_x, local_z = (u*c - v*s) / rx, (u*s + v*c) / rz
        phase = np.arctan2(local_z, local_x)
        radial = np.hypot(local_x, local_z)
        edge = shore(phase, feature["phase"])
        norm = radial / edge
        surface = pool_levels[feature["name"]]
        depth = feature["depthM"]
        bed = surface - depth * np.clip(1 - norm**2, 0, 1)
        influence = (1 - smoothstep((norm - 0.97) / 0.5)) * route_clearance
        heights += (bed - heights) * influence
        wetness = np.maximum(wetness, (1 - smoothstep((norm - 0.70) / 1.0)) * route_clearance)
        water_depth = np.maximum(water_depth, np.where(norm <= 1, np.maximum(surface - heights, 0), 0))
        theta = np.linspace(0, 2*np.pi, 48, endpoint=False)
        radii = shore(theta, feature["phase"]) * 0.92
        bx, bz = rx * radii * np.cos(theta), rz * radii * np.sin(theta)
        outline = np.column_stack((cx + bx*c + bz*s, np.full(theta.size, surface), cz - bx*s + bz*c))
        mesh = [triangle for i, a in enumerate(outline)
                for triangle in ((cx, surface, cz), a.round(3).tolist(), outline[(i + 1) % len(outline)].round(3).tolist())]
        water.append({"name": feature["name"], "kind": "pool", "surfaceY": round(surface, 3), "mesh": mesh})
    return water, wetness, water_depth


def shore(theta, phase):
    return 1 + 0.12 * np.cos(3 * theta + phase) + 0.055 * np.sin(7 * theta - phase)


def stream_edges(path, level, width):
    tangents = np.gradient(path, axis=0)
    normals = tangents[:, [1, 0]] * [-1, 1] / np.linalg.norm(tangents, axis=1)[:, None]
    flow = np.arange(len(path))
    lateral = width * (0.36 + 0.10 * np.sin(flow * 0.19) + 0.04 * np.cos(flow * 0.35))
    left, right = path + normals * lateral[:, None], path - normals * lateral[:, None]
    return (np.column_stack((arr[:, 0], level, arr[:, 1])).round(3).tolist() for arr in (left, right))


def strip(left, right):
    triangles = []
    for i in range(len(left) - 1):
        triangles.extend((left[i], right[i], left[i+1], right[i], right[i+1], left[i+1]))
    return triangles


def save_masks(output, wetness, water_depth):
    data = np.uint8(np.clip(np.stack((wetness, water_depth / 1.2, np.zeros_like(wetness)), axis=-1), 0, 1) * 255)
    Image.fromarray(data).save(output)
