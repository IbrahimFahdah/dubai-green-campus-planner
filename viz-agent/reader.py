"""Preflight only. No Blender dependency or scene construction."""
from shapely.affinity import translate

from contract import PROJECT, features, metric_geometry, read_package


def load(path):
    data = read_package(path)
    east, north = PROJECT.transform(*data["visualization.json"]["origin"])
    return data, {f["id"]: translate(metric_geometry(f), -east, -north) for f in features(data)}
