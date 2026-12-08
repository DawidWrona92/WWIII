"""Placement of road furniture from the baked lanes and canonical road axes."""
import numpy as np

from access import rectangle_distance


ROAD_FURNITURE = ("road_post", "road_warning", "road_town")


def roadside_instances(routes, buildings, contract, settlements, elevation, road_gap):
    candidates = []
    signs = []
    for route in routes:
        if not route["vehiclePassable"] or "via" in route:
            continue
        xz = np.asarray(route["points"])[:, [0, 2]]
        segment = np.diff(xz, axis=0)
        lengths = np.linalg.norm(segment, axis=1)
        chain = np.r_[0, np.cumsum(lengths)]
        # Avoid putting roadside furniture across branches at the anchors.
        for along in np.arange(53.0, chain[-1] - 47.0, 39.0):
            i = np.searchsorted(chain, along) - 1
            base = xz[i] + segment[i] * ((along - chain[i]) / lengths[i])
            tangent = segment[i] / lengths[i]
            normal = tangent[[1, 0]] * [-1, 1]
            yaw = np.degrees(np.arctan2(-tangent[0], -tangent[1]))
            offset = route["widthM"] / 2
            for side in (-1, 1) if route["surface"] == "road" else ():
                candidates.append(("road_post", base + side * normal * (offset + 2.2), yaw + (180 if side < 0 else 0), 1.0))
            if i % 4 != 0:
                shrub = base + (-1 if i % 2 else 1) * normal * (offset + 5.4 + 1.6 * np.sin(i * 0.73))
                candidates.append(("understory0" if i % 3 else "understory1", shrub, yaw, 0.68 + (i % 5) * 0.115))
        if "wp-pass-village" in (route["to"], route["from"]):
            inward = route["to"] == "wp-pass-village"
            k = np.searchsorted(chain, chain[-1] - 175.0 if inward else 175.0)
            tangent = segment[k-1] / lengths[k-1] * (1 if inward else -1)
            normal = tangent[[1, 0]] * [-1, 1]
            yaw = np.degrees(np.arctan2(-tangent[0], -tangent[1]))
            signs.extend([
                ("road_town", xz[k] + normal * (route["widthM"] / 2 + 3.3), yaw, 1.0),
                ("road_warning", xz[k] - tangent * 55 + normal * (route["widthM"] / 2 + 3.6), yaw, 1.0),
            ])
    proposed = signs + candidates
    coords = np.asarray([p[1] for p in proposed])
    xx, zz = coords.T
    valid = road_gap(xx, zz) > 1.35
    for site in contract["sites"]:
        if site["landingEligible"]:
            valid &= np.hypot(xx - site["x"], zz - site["y"]) > 32
    for building in buildings:
        at = building["at"]
        valid &= rectangle_distance(xx, zz, (at[0], at[2]), building["width"], building["depth"], building["yaw"]) > 2.2
        for p in building["access"]["points"]:
            valid &= np.hypot(xx - p[0], zz - p[2]) > building["access"]["widthM"] / 2 + 1.1
    for lane in settlements["properties"]:
        if lane["type"] != "lane":
            continue
        for a, b in zip(np.array(lane["points"]), np.array(lane["points"][1:])):
            d = b - a
            t = np.clip(((coords-a) @ d) / (d @ d), 0.0, 1.0)
            valid &= np.linalg.norm(coords - a - t[:, None] * d, axis=1) > lane["width"] / 2 + 1.1
    levels = elevation(xx, zz)
    return [[kind, float(p[0]), float(y), float(p[1]), float(yaw), float(scale)]
            for (kind, p, yaw, scale), y, clear in zip(proposed, levels, valid) if clear]
