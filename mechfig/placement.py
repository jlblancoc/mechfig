"""Automatic label placement.

Every drawn path is an obstacle: stroked paths as thick polylines, filled
closed paths as polygons. Labels are placed one by one (by priority); each
one picks, among its candidate positions, the one with the lowest penalty:
overlaps with the drawing or with labels already placed are very expensive,
distance from the preferred spot is cheap. Placed labels become obstacles.
"""

from __future__ import annotations

import numpy as np

from . import geometry as g

CLEARANCE = 0.35        # minimum free space between a label and the drawing (mm)
LABEL_CLEARANCE = 1.0   # minimum free space between two labels (mm)


class Obstacles:
    def __init__(self):
        self.segments = []   # (a, b, half_width)
        self.polygons = []   # (points, bbox)
        self.rects = []      # placed labels

    def add_path(self, path):
        st = path.style
        own = path.owner if path.body else None
        for pts, closed in path.polylines():
            if st.fill and closed and len(pts) >= 3:
                a = np.array(pts)
                self.polygons.append((pts, (a[:, 0].min(), a[:, 1].min(), a[:, 0].max(), a[:, 1].max()),
                                      own))
            if st.stroke:
                hw = st.width_mm / 2
                seq = list(pts) + ([pts[0]] if closed else [])
                for a, b in zip(seq[:-1], seq[1:]):
                    self.segments.append((a, b, hw, own))

    def add_rect(self, rect):
        self.rects.append(rect)

    def penalty(self, rect, skip_owner=None) -> float:
        x0, y0, x1, y1 = rect
        grown = (x0 - CLEARANCE, y0 - CLEARANCE, x1 + CLEARANCE, y1 + CLEARANCE)
        pen = 0.0
        for a, b, hw, own in self.segments:
            if skip_owner is not None and own == skip_owner:
                continue
            # quick reject
            if (max(a[0], b[0]) + hw < grown[0] or min(a[0], b[0]) - hw > grown[2]
                    or max(a[1], b[1]) + hw < grown[1] or min(a[1], b[1]) - hw > grown[3]):
                continue
            d = g.rect_segment_distance(rect, a, b)
            lim = hw + CLEARANCE
            if d < lim:
                pen += 12.0 + 40.0 * (lim - d)
        for pts, bb, own in self.polygons:
            if skip_owner is not None and own == skip_owner:
                continue
            if bb[2] < grown[0] or bb[0] > grown[2] or bb[3] < grown[1] or bb[1] > grown[3]:
                continue
            if not _rect_polygon_intersect(grown, pts):
                continue
            inside = 0
            n = 0
            for fx in (0.1, 0.5, 0.9):
                for fy in (0.15, 0.5, 0.85):
                    n += 1
                    if g.point_in_polygon((x0 + fx * (x1 - x0), y0 + fy * (y1 - y0)), pts):
                        inside += 1
            pen += 15.0 + 60.0 * inside / n
        lg = (x0 - LABEL_CLEARANCE, y0 - LABEL_CLEARANCE, x1 + LABEL_CLEARANCE, y1 + LABEL_CLEARANCE)
        for r in self.rects:
            a = g.rect_overlap_area(lg, r)
            if a > 0:
                pen += 30.0 + 20.0 * a
        return pen


def _rect_polygon_intersect(rect, pts) -> bool:
    x0, y0, x1, y1 = rect
    for p in pts:
        if x0 <= p[0] <= x1 and y0 <= p[1] <= y1:
            return True
    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    if any(g.point_in_polygon(c, pts) for c in corners):
        return True
    m = len(pts)
    for i in range(m):
        a, b = pts[i], pts[(i + 1) % m]
        for k in range(4):
            if g.segments_intersect(a, b, corners[k], corners[(k + 1) % 4]):
                return True
    return False


def place_labels(labels, obstacles: Obstacles, frame=None):
    """Chooses the position of every label with candidates.

    ``frame`` is the bounding box of the drawing; labels that stick out of it
    are slightly penalized, so the figure stays compact.
    """
    for lab in sorted(labels, key=lambda l: l.priority):
        w, h = lab.size
        cands = lab.candidates(w, h) if callable(lab.candidates) else lab.candidates
        if not cands:
            continue
        best = None
        # cheapest candidates first: the first one free of overlaps wins
        for c, pen0 in sorted(cands, key=lambda cp: cp[1]):
            if best is not None and pen0 >= best[0]:
                break
            r = lab.rect_at(c)
            extra = obstacles.penalty(r, lab.owner if lab.ignore_owner else None)
            if frame is not None:
                out = (max(frame[0] - r[0], 0) + max(r[2] - frame[2], 0)
                       + max(frame[1] - r[1], 0) + max(r[3] - frame[3], 0))
                extra += 0.25 * out
            if best is None or pen0 + extra < best[0]:
                best = (pen0 + extra, c)
        c = best[1]
        lab.pos = np.array([c[0] - w / 2, c[1] - h / 2])
        if lab.obstacle:
            obstacles.add_rect(lab.rect)
