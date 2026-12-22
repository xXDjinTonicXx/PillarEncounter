"""Detect overlapping triangles inside one Blender mesh in centimetres.

Use on a complete master before splitting. A shared edge, a touching corner or
two back-to-back faces (solid-to-solid contact) do not count as a conflict.
This geometric check includes hidden faces. Sums are pairwise, not union areas.
"""
from collections import defaultdict
from typing import NamedTuple

from mathutils import Vector


class Overlap(NamedTuple):
    first: int
    second: int
    area_cm2: float
    center: Vector


def _intersection(subject, clipper):
    """Sutherland-Hodgman clipping for two projected triangles of either winding."""
    (ax, ay), (bx, by), (cx, cy) = clipper
    sign = 1 if (bx - ax) * (cy - ay) > (by - ay) * (cx - ax) else -1
    for (x, y), (end_x, end_y) in zip(clipper, clipper[1:] + clipper[:1]):
        nx, ny = (y - end_y) * sign, (end_x - x) * sign
        result = []
        ox, oy = subject[-1]
        previous = nx * (ox - x) + ny * (oy - y)
        for cx, cy in subject:
            current = nx * (cx - x) + ny * (cy - y)
            if (current >= 0) != (previous >= 0):
                t = previous / (previous - current)
                result.append((ox + t * (cx - ox), oy + t * (cy - oy)))
            if current >= 0:
                result.append((cx, cy))
            ox, oy, previous = cx, cy, current
        if len(result) < 3:
            return []
        subject = result
    return subject


def _candidates(triangles):
    """Group by orientation, then sweep the projected bounding boxes."""
    groups = defaultdict(list)
    for index, (vertices, normal) in enumerate(triangles):
        k = max(range(3), key=lambda axis: abs(normal[axis]))
        if abs(normal[k]) < .001:
            continue
        i, j = (k + 1) % 3, (k + 2) % 3
        # Wall planes repeat frequently. A separate bin per axial plane
        # avoids comparing all the floors, sill boards and ceiling strips.
        level = round(vertices[0][k], 2) if abs(normal[i]) + abs(normal[j]) < 1e-6 else None
        key = (k, tuple(round(v, 3) for v in normal), level)
        x, y = zip(*[(p[i], p[j]) for p in vertices])
        groups[key].append((min(x), max(x), min(y), max(y), index))
    for (k, _, _), group in groups.items():
        group.sort()
        for start, (_, right, bottom, top, a) in enumerate(group):
            for other in range(start + 1, len(group)):
                left, _, low, high, b = group[other]
                if left >= right - .00001:
                    break
                if low < top - .00001 and high > bottom + .00001:
                    yield a, b, k


def coplanar_overlaps(mesh, min_area_cm2=.05, tolerance_cm=.0009):
    """Yield matching triangle indices and overlap locations in local coordinates."""
    mesh.calc_loop_triangles()
    vertices = [v.co.copy() for v in mesh.vertices]
    triangles = []
    for face in mesh.loop_triangles:
        a, b, c = (vertices[i] for i in face.vertices)
        triangles.append(((a, b, c), (b - a).cross(c - a).normalized()))
    for a, b, k in _candidates(triangles):
        va, n = triangles[a]
        vb, other = triangles[b]
        if (n - other).length_squared > 1e-7:
            continue
        if any(abs((p - va[0]).dot(n)) > tolerance_cm for p in vb):
            continue
        i, j = (k + 1) % 3, (k + 2) % 3
        poly = _intersection([(v[i], v[j]) for v in va], [(v[i], v[j]) for v in vb])
        if not poly:
            continue
        # Divide by the projected normal to recover area in 3D.
        area = abs(sum(x * y2 - y * x2 for (x, y), (x2, y2)
                       in zip(poly, poly[1:] + poly[:1]))) / (2 * abs(n[k]))
        if area < min_area_cm2:
            continue
        center = Vector((0., 0., 0.))
        center[i] = sum(v[0] for v in poly) / len(poly)
        center[j] = sum(v[1] for v in poly) / len(poly)
        center[k] = (va[0].dot(n) - center[i] * n[i] - center[j] * n[j]) / n[k]
        yield Overlap(a, b, area, center)
