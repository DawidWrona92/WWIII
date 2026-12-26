"""Models of the map: buildings, props and vegetation exported to GLB, each rebuilt when its data or the code that makes it changes."""
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).parent
PROPS = {"barrels", "bench", "cutstump", "fence", "fountain", "gardenbed", "hatchback", "ladder", "lightpole", "logs", "noticeboard", "pallets",
         "planter", "rainbarrel", "road_post", "road_town", "road_warning", "stonewall", "washline", "woodpile"}      # kinds of assets.prop
# Stone carries its colour in vertex colours; the procedural pattern texture renders it white in Godot.
UNPATTERNED_PROPS = {"stonewall"}
# Street furniture taken as Kuźnia makes it (forge.gen.streets, recipes/map/street_styles.json).
STREET_KITS = {"street_lamp", "bin", "bollard", "crossing_sign"}

# Fences taken as Kuźnia makes them, four metres of each: its builder and parameters.
FENCES = {"mesh_fence": ("mesh_fence", {}),
          "picket_fence": ("rail_fence", {"height": 1.0, "rails": 2, "spacing": 2.0, "post": "wood", "rail": "wood", "pickets": 0.16, "picket": "wood"})}


@lru_cache(maxsize=1)
def generators():
    """The code every model comes from: Kuźnia's package and this map's assets.py."""
    import forge
    digest = hashlib.sha256()
    for path in [*sorted(Path(forge.__file__).parent.rglob("*.py")), HERE / "assets.py"]:
        digest.update(path.read_bytes().replace(b"\r\n", b"\n"))
    return digest.hexdigest()


class Shelf:
    """The models already on disk with the digest each was built from: `fresh(name, digest)` is False when it must be built again."""

    def __init__(self, directory):
        self.directory, self.path = directory, directory / ".models.json"
        self.built = json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else {}

    def fresh(self, name, digest, files):
        return self.built.get(name) == digest and all((self.directory / f).exists() for f in files)

    def keep(self, digests):
        self.built.update(digests)
        self.path.write_text(json.dumps(self.built, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def _digest(*what):
    return hashlib.sha256(json.dumps([generators(), *what], sort_keys=True).encode()).hexdigest()[:16]


def _export_building(job):
    path, kit, spec, seed = job
    from assets import building, export
    if not export(building(kit, spec, seed), path, patterns=True):
        raise ValueError(f"No export report for {path.name}")


def export_buildings(directory, jobs, processes):
    """jobs: {asset: (kit, spec, seed)}; returns the library entries."""
    shelf = Shelf(directory)
    digests = {asset: _digest(*job) for asset, job in jobs.items()}
    pending = [a for a in jobs if not shelf.fresh(a, digests[a], [f"{a}.glb"])]
    work = [(directory / f"{a}.glb", *jobs[a]) for a in pending]
    if processes > 1 and len(work) > 1:
        with ProcessPoolExecutor(max_workers=processes) as pool:
            list(pool.map(_export_building, work))
    else:
        list(map(_export_building, work))
    shelf.keep({a: digests[a] for a in pending})
    return {a: {"filename": f"{a}.glb"} for a in jobs}


def fence(key):
    from forge.gen import modern, props
    kind, params = FENCES[key]
    build = {"mesh_fence": modern.build_mesh_fence, "rail_fence": props.build_rail_fence}[kind]
    return build([(-2.0, 0.0), (2.0, 0.0)], 1, **params)


def export_props(directory, kinds):
    from assets import export, prop
    from forge.gen.compose import KITS
    from forge.scene import Scene, SceneObject
    shelf, digest, library = Shelf(directory), _digest("props"), {}
    for key in sorted(kinds):
        library[key] = {"filename": f"{key}.glb"}
        if shelf.fresh(key, digest, [f"{key}.glb"]):
            continue
        merged = Scene()
        merged.add(SceneObject(key, (KITS[key](None, 1) if key in STREET_KITS else fence(key) if key in FENCES else prop(key)).merged_mesh()))
        export(merged, directory / f"{key}.glb", patterns=key not in UNPATTERNED_PROPS)
        shelf.keep({key: digest})
    return library


def export_crops(directory, crops):
    """The patch of each crop and its far model, an eighth of the leaves."""
    from assets import export
    from forge.gen.crops import CROPS, build_crop
    from forge.scene import Scene, SceneObject
    shelf, library = Shelf(directory), {}
    for key, crop in crops.items():
        digest = _digest("crops", crop)
        library[key] = {"filename": f"{key}.glb", "lod": f"{key}-far.glb"}
        if shelf.fresh(key, digest, library[key].values()):
            continue
        own = {**CROPS[crop["crop"]], **crop}
        thin = {"plant_m": 4 * own["plant_m"], "leaves": own["leaves"] // 2} if own["leaves"] else {}
        for file, change in ((library[key]["filename"], {}), (library[key]["lod"], thin)):
            merged = Scene()
            merged.add(SceneObject(key, build_crop({**crop, **change}, 1).merged_mesh()))
            export(merged, directory / file, patterns=False)
        shelf.keep({key: digest})
    return library


def export_vegetation(directory, used):
    """Each plant with its three levels of detail: the mesh, cards of the crown and a far picture."""
    from assets import export, export_cards, export_impostor, vegetation_variants
    shelf, digest, library = Shelf(directory), _digest("vegetation"), {}
    for key, source, has_impostor in vegetation_variants():
        if key not in used:
            continue
        library[key] = {"filename": f"{key}.glb"}
        if has_impostor:
            library[key] |= {"mid": f"{key}-mid.glb", "lod": f"{key}-far.glb"}
        if shelf.fresh(key, digest, library[key].values()):
            continue
        export(source, directory / f"{key}.glb", patterns=False)
        if has_impostor:
            export_cards(source, directory / library[key]["mid"])
            export_impostor(source, directory / library[key]["lod"])
        shelf.keep({key: digest})
    return library
