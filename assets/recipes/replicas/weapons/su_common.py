"""Wspólne dla broni radzieckich: materiały AK-74 Kuźni i własne; części AK-74 przestawione na inny korpus."""
import build
import m16a1

MATERIALS = {**m16a1.Gun.MATERIALS, "wood": ((.115, .034, .016), 0., .42), "wood_light": ((.34, .085, .018), 0., .42), "bakelite": ((.25, .042, .014), 0., .38), "checkering": ((.05, .013, .008), 0., .7),
             "od": ((.055, .062, .026), .1, .62), "od_dark": ((.030, .035, .018), .1, .6), "glass": ((.02, .03, .05), .9, .08), "inside": ((.01, .01, .01), 0., .95)}


def ak_parts(lod, names, shift, swap=None):
    """Części AK-74 z Kuźni przesunięte o `shift` mm wzdłuż lufy; `swap` = {materiał: materiał}."""
    gun, out = build.Builder(lod), []
    for name in names:
        for mesh in getattr(gun, name)():
            if mesh is None:
                continue
            mesh.vertices = mesh.vertices + [0, 0, shift]
            mesh.materials = [(swap or {}).get(m, m) for m in mesh.materials]
            out.append(mesh)
    return out
