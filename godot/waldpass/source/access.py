"""Route access from each actual front to the existing road and lane network."""
from heapq import heappop, heappush
from itertools import product

import numpy as np


VEHICLE_KITS = {"barn", "warehouse", "garage", "workshop"}


def rectangle_distance(x, z, center, width, depth, yaw):
    dx, dz = x - center[0], z - center[1]
    angle = np.radians(yaw)
    u = dx * np.cos(angle) - dz * np.sin(angle)
    v = dx * np.sin(angle) + dz * np.cos(angle)
    return np.hypot(np.maximum(abs(u) - width / 2, 0), np.maximum(abs(v) - depth / 2, 0))


def lane_distance(x, z, traces):
    result = np.full(np.shape(x), np.inf)
    for points in traces:
        for a, b in zip(points, points[1:]):
            if max(a[0], b[0]) + 2 < x[0, 0] or min(a[0], b[0]) - 2 > x[-1, -1]:
                continue
            if max(a[1], b[1]) + 2 < z[0, 0] or min(a[1], b[1]) - 2 > z[-1, -1]:
                continue
            d = b - a
            t = np.clip(((x - a[0]) * d[0] + (z - a[1]) * d[1]) / (d @ d), 0, 1)
            result = np.minimum(result, np.hypot(x - a[0] - t * d[0], z - a[1] - t * d[1]))
    return result


def front_layout(building):
    yaw = np.radians(building["yaw"])
    front = np.array([np.sin(yaw), np.cos(yaw)])
    vehicle = building["kit"] in VEHICLE_KITS
    width = 3.2 if vehicle else 1.15
    setback = 3.4 if vehicle else 1.6
    x, floor, z = building["at"]
    edge = np.array([x, z]) + front * building["depth"] / 2
    threshold = floor + (0.03 if building["kit"] == "shelter" else 0.35)
    return edge, front, setback, width, threshold


def author_access(buildings, routes, settlement, elevation):
    traces = [np.asarray(route["points"])[:, [0, 2]] for route in routes if route["vehiclePassable"]]
    traces += [np.asarray(lane["points"]) for lane in settlement["properties"] if lane["type"] == "lane"]
    offsets = [(u, v) for u, v in product((-1, 0, 1), repeat=2) if u or v]
    for building in buildings:
        edge, front, setback, width, threshold = front_layout(building)
        vehicle = building["kit"] in VEHICLE_KITS
        porch = edge + front * setback
        # The local lattice is anchored to the apron, so the first node is
        # on the front centreline and retains the authored facing.
        step = 1.5
        axes = np.arange(-66, 66 + step, step)
        xx, zz = np.meshgrid(axes + porch[0], axes + porch[1], indexing="ij")
        hh = elevation(xx, zz)
        building_gap = np.full(xx.shape, np.inf)
        for other in buildings:
            center = other["at"][0], other["at"][2]
            depth = other["depth"]
            building_gap = np.minimum(building_gap, rectangle_distance(
                xx, zz, center, other["width"], depth, other["yaw"]))
        clear = building_gap > width * 0.53
        if vehicle:
            # Leave a clear turning apron outside the width of the dock.
            clear &= building_gap > 1.55
        dimensions = {"fence": (4, 0.22), "hatchback": (1.7, 3.9), "logs": (2.56, 4.4),
                      "pallets": (1.2, 0.8), "barrels": (1.05, 1.2), "fountain": (2.56, 2.56),
                      "stonewall": (4.0, 0.52), "cutstump": (0.5, 0.5)}
        for kind, a, b, rotation in settlement["props"]:
            if kind in dimensions:
                clear &= rectangle_distance(xx, zz, (a, b), *dimensions[kind], rotation) > width / 2
        reached = lane_distance(xx, zz, traces) <= 1.5
        start = (len(axes) // 2, len(axes) // 2)
        if not clear[start]:
            raise ValueError(f"{building['name']}: front apron intersects an obstruction")
        queue = [(0.0, start)]
        cost = {start: 0.0}
        previous = {}
        limit = 0.30 if vehicle else 0.48
        while queue:
            score, here = heappop(queue)
            if score != cost[here]:
                continue
            if reached[here]:
                line = [here]
                while line[-1] in previous:
                    line.append(previous[line[-1]])
                points = [[round(float(xx[p]), 3), round(float(hh[p]), 3), round(float(zz[p]), 3)]
                          for p in reversed(line)]
                building["access"] = {"kind": "vehicle" if vehicle else "foot", "widthM": width,
                                      "points": points, "thresholdY": round(threshold, 3),
                                      "door": [round(float(edge[0]), 3), round(threshold, 3), round(float(edge[1]), 3)]}
                break
            for du, dv in offsets:
                i, j = here
                there = i + du, j + dv
                if not (0 <= there[0] < len(axes) and 0 <= there[1] < len(axes) and clear[there]):
                    continue
                if du and dv and not (clear[i + du, j] and clear[i, j + dv]):
                    continue
                distance = step * np.hypot(du, dv)
                grade = abs(hh[there] - hh[here]) / distance
                if grade > limit:
                    continue
                candidate = score + distance * (1 + 6 * grade * grade)
                if candidate < cost.get(there, np.inf):
                    cost[there] = candidate
                    previous[there] = here
                    heappush(queue, (candidate, there))
        else:
            raise ValueError(f"{building['name']}: no connection to the lane network")
