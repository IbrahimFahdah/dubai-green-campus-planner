"""Planner boundary only. Preserve display coordinates and expose projected shapes."""
from contract import features, metric_geometry, read_package


def load(path):
    data = read_package(path)
    return data, {f["id"]: metric_geometry(f) for f in features(data)}
