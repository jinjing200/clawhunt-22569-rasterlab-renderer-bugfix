"""网格：JSON 存储（vertices / normals / uvs / indices），三角形顶点索引共用。"""
import json
import os


class Mesh(object):
    def __init__(self, doc):
        self.name = doc.get("name", "")
        self.vertices = [tuple(float(c) for c in p) for p in doc["vertices"]]
        self.normals = [tuple(float(c) for c in p) for p in doc.get("normals", [])]
        self.uvs = [tuple(float(c) for c in p) for p in doc.get("uvs", [])]
        self.indices = [tuple(int(i) for i in t) for t in doc["indices"]]
        if not self.normals:
            self.normals = [self._face_normal(i) for i in range(len(self.vertices))]
        if not self.uvs:
            self.uvs = [(0.0, 0.0)] * len(self.vertices)

    def _face_normal(self, _i):
        return (0.0, 0.0, 1.0)


def load_mesh(path):
    with open(path, "r", encoding="utf-8") as fh:
        return Mesh(json.load(fh))


def load_texture(path):
    from .texture import Texture
    with open(path, "r", encoding="utf-8") as fh:
        doc = json.load(fh)
    return Texture(doc["width"], doc["height"], doc["pixels"])


def resolve(base_dir, rel):
    return os.path.normpath(os.path.join(base_dir, rel))
