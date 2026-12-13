"""Mesh authoring helpers. A batch bakes transforms and materials into one draw call."""

from math import cos, sin, tau
from panda3d.core import (
    Geom,
    GeomNode,
    GeomTriangles,
    GeomVertexData,
    GeomVertexFormat,
    GeomVertexWriter,
    Vec3,
    Quat,
)


class Mesh:
    def __init__(self, name):
        self.data = GeomVertexData(name, GeomVertexFormat.getV3n3c4(), Geom.UHStatic)
        self.vertices = GeomVertexWriter(self.data, "vertex")
        self.normals = GeomVertexWriter(self.data, "normal")
        self.colors = GeomVertexWriter(self.data, "color")
        self.tris = GeomTriangles(Geom.UHStatic)
        self.tris.setIndexType(Geom.NTUint32)
        self.count = 0

    def finish(self, parent):
        geom = Geom(self.data)
        geom.addPrimitive(self.tris)
        node = GeomNode(self.data.getName())
        node.addGeom(geom)
        return parent.attachNewNode(node)

    def face(self, points, color, normals=None):
        # The alpha byte stores the finish, from matte to polished to luminous.
        rgba = bytes.fromhex(color if len(color) == 8 else color + "64")
        if normals is None:
            normal = (points[1] - points[0]).cross(points[2] - points[0]).normalized()
            normals = [normal] * len(points)
        for point, normal in zip(points, normals):
            self.vertices.addData3(point)
            self.normals.addData3(normal)
            self.colors.addData4i(*rgba)
        for i in range(1, len(points) - 1):
            self.tris.addVertices(self.count, self.count + i, self.count + i + 1)
        self.count += len(points)

    def rings(self, origin, rows, color, rotation=(0, 0, 0), smooth=False):
        quat = Quat()
        quat.setHpr(rotation)
        rings = [[Vec3(*origin) + quat.xform(Vec3(*point)) for point in row] for row in rows]
        self.face(rings[0][::-1], color)
        self.face(rings[-1], color)
        for lower, upper in zip(rings, rings[1:]):
            for i in range(len(lower)):
                quad = [lower[i - 1], lower[i], upper[i], upper[i - 1]]
                normals = None
                if smooth:
                    normals = []
                    for k in (i - 1, i, i, i - 1):
                        tangent = lower[(k + 1) % len(lower)] - lower[k - 1]
                        normals.append(tangent.cross(upper[k] - lower[k]).normalized())
                self.face(quad, color, normals)

    def lathe(self, pos, profile, color, rot=(0, 0, 0), n=24, ratio=1):
        rows = []
        for z, radius, *offset in profile:
            dy = offset[0] if offset else 0
            rows.append(
                [(radius * cos(tau * i / n), dy + radius * ratio * sin(tau * i / n), z) for i in range(n)]
            )
        self.rings(pos, rows, color, rot, True)

    def cyl(self, pos, radius, length, color, rot=(0, 0, 0), n=20, bevel=0):
        h = length / 2
        profile = [(-h, radius), (h, radius)]
        if bevel:
            b = min(bevel, h * 0.8, radius * 0.8)
            profile = [(-h, radius - b), (-h + b, radius), (h - b, radius), (h, radius - b)]
        self.lathe(pos, profile, color, rot, n)

    def box(self, pos, size, color, bevel=0.015, rot=(0, 0, 0)):
        x, y, z = (s / 2 for s in size)
        b = min(bevel, x * 0.6, y * 0.6, z * 0.6)

        def row(a, d, h, cut):
            if not cut:
                return [(-a, -d, h), (a, -d, h), (a, d, h), (-a, d, h)]
            return [
                (-a + cut, -d, h),
                (a - cut, -d, h),
                (a, -d + cut, h),
                (a, d - cut, h),
                (a - cut, d, h),
                (-a + cut, d, h),
                (-a, d - cut, h),
                (-a, -d + cut, h),
            ]

        if b:
            rows = [
                row(x - b, y - b, -z, b * 0.4),
                row(x, y, -z + b, b),
                row(x, y, z - b, b),
                row(x - b, y - b, z, b * 0.4),
            ]
        else:
            rows = [row(x, y, -z, 0), row(x, y, z, 0)]
        self.rings(pos, rows, color, rot)

    def hoop(self, pos, radius, wire, color, rot=(0, 0, 0), n=32):
        q = Quat()
        q.setHpr(rot)

        def ring(a):
            result = []
            for j in range(8):
                b = tau * j / 8
                r = radius + wire * cos(b)
                result.append(Vec3(*pos) + q.xform(Vec3(r * cos(a), r * sin(a), wire * sin(b))))
            return result

        prev = ring(0)
        for i in range(1, n + 1):
            cur = ring(tau * i / n)
            for j in range(8):
                self.face([prev[j - 1], cur[j - 1], cur[j], prev[j]], color)
            prev = cur
