"""Camera software for the buggy: lane finder, object finder, distance from stereo, tracker and brake decision.

Units are metres, seconds and radians. x is forward, y is left, measured from the camera.
The object finder uses the YOLOX-S network from OpenCV Zoo (Apache 2.0). Everything else is written for this project.
"""
from dataclasses import dataclass, field
import math
import cv2
import numpy as np


@dataclass
class Camera:
    f: float            # focal length, pixels
    cx: float
    cy: float
    base: float         # distance between the two lenses
    height: float       # lens height above the ground
    pitch: float = 0.0  # nose-down angle


# ---------------------------------------------------------------- lane
class LaneFinder:
    """Flat-ground view from above, bright narrow lines, then one straight or curved fit per side."""
    X0, X1, Y, RES = 5.0, 25.0, 5.0, 0.05     # look 5 to 25 m ahead, 5 m to each side, 5 cm per pixel

    STRIPS = np.arange(5.0, 25.1, 2.5)

    def __init__(self, cam, width=(2.4, 4.6)):
        self.cam, self.width = cam, width
        self.h, self.w = int((self.X1 - self.X0) / self.RES), int(2 * self.Y / self.RES)
        c, s = math.cos(cam.pitch), math.sin(cam.pitch)
        dst, src = [], []
        for x, y in ((self.X0, self.Y), (self.X0, -self.Y), (self.X1, self.Y), (self.X1, -self.Y)):
            z, yc = x * c + cam.height * s, cam.height * c - x * s       # ground point in the camera frame
            src.append((cam.cx - cam.f * y / z, cam.cy + cam.f * yc / z))
            dst.append(((self.Y - y) / self.RES, (self.X1 - x) / self.RES))
        self.H = cv2.getPerspectiveTransform(np.float32(src), np.float32(dst))

    def top(self, img):
        return cv2.warpPerspective(img, self.H, (self.w, self.h), flags=cv2.INTER_LINEAR)

    def lines(self, bev):
        """Pixels brighter than the ground on both sides of a 10 to 25 cm wide strip."""
        g = cv2.GaussianBlur(cv2.cvtColor(bev, cv2.COLOR_BGR2GRAY), (3, 9), 0).astype(np.float32)
        d = int(0.25 / self.RES)
        left, right = np.roll(g, d, 1), np.roll(g, -d, 1)
        r = np.minimum(g - left, g - right)
        r[:, :d] = r[:, -d:] = 0
        valid = cv2.erode((bev.max(2) > 0).astype(np.uint8), np.ones((9, 9)))
        r[valid == 0] = 0
        noise = np.median(np.abs(r[valid > 0])) + 1.0
        m = ((r > max(12, 5 * noise)) * 255).astype(np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((7, 1), np.uint8))   # paint is long, stones are not
        return m

    def find(self, img):
        """Returns dict(ok, y(x) of both sides, offset, heading, curvature, width) or ok=False with a reason."""
        m = self.lines(self.top(img))
        v, u = np.nonzero(m)
        if len(v) < 60:
            return dict(ok=False, why='no line pixels')
        x, y = self.X1 - v * self.RES, self.Y - u * self.RES
        best = None
        for yaw in np.linspace(-.25, .25, 21):               # both lines share one direction and one curve
            for k in np.linspace(-.03, .03, 13):
                b = y - yaw * x - .5 * k * x * x
                g, _, e = np.histogram2d(x, b, bins=(self.STRIPS, np.arange(-4.5, 4.51, .1)))
                g[:, 1:-1] = g[:, :-2] + g[:, 1:-1] + g[:, 2:]
                h = np.minimum(g / 8, 1).sum(0)             # length of road covered, not the number of bright pixels
                c = (e[:-1] + e[1:]) / 2
                at = c + yaw * 8 + .5 * k * 64                # where each candidate is, 8 m ahead
                L, R = (at > .4) & (at < 4), (at < -.4) & (at > -4)
                if not L.any() or not R.any():
                    continue
                hl, hr, cl, cr = h[L], h[R], c[L], c[R]
                W = cl[:, None] - cr[None, :]
                sc = np.minimum(hl[:, None], hr[None, :]) + .5 * np.maximum(hl[:, None], hr[None, :])
                sc = np.where((W > self.width[0]) & (W < self.width[1]), sc, -1) - 1.5 * abs(k) / .03 - .8 * abs(yaw) / .25
                i, j = np.unravel_index(np.argmax(sc), sc.shape)
                if best is None or sc[i, j] > best[0]:
                    best = (sc[i, j], yaw, k, cl[i], cr[j], hl[i], hr[j])
        if best is None or min(best[5], best[6]) < 2 or max(best[5], best[6]) < 3.5:
            return dict(ok=False, why='only one side or too weak')
        _, yaw, k, bl, br, nl, nr = best
        # least squares on the inliers, one shared shape
        r = y - yaw * x - .5 * k * x * x
        for tol in (.25, .15):
            sl, sr = abs(r - bl) < tol, abs(r - br) < tol
            q = sl | sr
            A = np.c_[x[q], .5 * x[q] ** 2, sl[q], sr[q]].astype(float)
            reg = np.diag([1.0, 60.0 ** 2, 1e-3, 1e-3])
            prior = np.array([yaw, 0, bl, br])
            try:
                yaw, k, bl, br = np.linalg.solve(A.T @ A + reg, A.T @ y[q] + reg @ prior)
            except np.linalg.LinAlgError:
                return dict(ok=False, why='fit failed')
            r = y - yaw * x - .5 * k * x * x
        if not self.width[0] - .2 < bl - br < self.width[1] + .2 or abs(yaw) > .35:
            return dict(ok=False, why='shape not possible')
        seen = [np.unique((x[s] // 2.5).astype(int)).size for s in (abs(r - bl) < .15, abs(r - br) < .15)]
        span = [np.ptp(x[s]) if s.any() else 0 for s in (abs(r - bl) < .15, abs(r - br) < .15)]
        if min(seen) < 2 or max(seen) < 4 or min(span) < 5:  # a puddle edge is short, a painted line is long
            return dict(ok=False, why='line too short')
        mid = (bl + br) / 2
        return dict(ok=True, left=bl, right=br, offset=-mid, heading=-yaw, curvature=k, width=bl - br, yaw=yaw, strips=seen)

    @staticmethod
    def centre(lane, x):
        return (lane['left'] + lane['right']) / 2 + lane['yaw'] * x + .5 * lane['curvature'] * x * x


# ---------------------------------------------------------------- objects
NAMES = {0: 'person', 1: 'bicycle', 2: 'car', 3: 'motorcycle', 5: 'bus', 7: 'truck', 14: 'bird', 15: 'cat', 16: 'dog',
         17: 'horse', 18: 'sheep', 19: 'cow', 24: 'backpack', 28: 'suitcase', 32: 'ball', 56: 'chair', 58: 'plant'}


class ObjectFinder:
    def __init__(self, onnx, conf=.4, nms=.5):
        self.net, self.conf, self.nms, self.n = cv2.dnn.readNet(onnx), conf, nms, 640
        g, s = [], []
        for st in (8, 16, 32):
            k = self.n // st
            yy, xx = np.meshgrid(np.arange(k), np.arange(k), indexing='ij')
            g.append(np.stack([xx, yy], -1).reshape(-1, 2)); s.append(np.full((k * k, 1), st))
        self.grid, self.st = np.concatenate(g), np.concatenate(s)

    def run(self, img):
        """List of (name, score, x0, y0, x1, y1). Wide pictures are cut in two squares so far objects stay big enough."""
        H, W = img.shape[:2]
        tiles = [0] if W < 1.5 * H else [int(t) for t in np.linspace(0, W - min(W, 640), 3)]
        side = max(H, W) if len(tiles) == 1 else 640
        B, S, C = [], [], []
        for t in tiles:
            crop = img[:, t:t + side]
            k = min(self.n / crop.shape[0], self.n / crop.shape[1])
            r = cv2.resize(crop, None, fx=k, fy=k)
            p = np.full((self.n, self.n, 3), 114, np.uint8); p[:r.shape[0], :r.shape[1]] = r
            self.net.setInput(cv2.dnn.blobFromImage(p.astype(np.float32), swapRB=True))
            o = self.net.forward()[0]
            c = (o[:, :2] + self.grid) * self.st; wh = np.exp(o[:, 2:4]) * self.st
            sc = o[:, 4:5] * o[:, 5:]; cl = sc.argmax(1); s = sc[np.arange(len(cl)), cl]
            q = (s > self.conf) & np.isin(cl, list(NAMES))
            b = np.c_[c - wh / 2, wh][q] / k; b[:, 0] += t
            B += b.tolist(); S += s[q].tolist(); C += cl[q].tolist()
        if not B:
            return []
        keep = np.array(cv2.dnn.NMSBoxes(B, S, self.conf, self.nms)).reshape(-1)
        return [(NAMES[C[i]], S[i], B[i][0], B[i][1], B[i][0] + B[i][2], B[i][1] + B[i][3]) for i in keep]


# ---------------------------------------------------------------- distance
class Stereo:
    MARGIN = .4      # bumpers and wheels stick out in front of the surface the camera measures

    def __init__(self, cam, maxdisp=128, near=85):
        self.cam, self.near = cam, near      # percentile of disparity: the near face matters for braking
        self.m = cv2.StereoSGBM_create(0, maxdisp, 5, 8 * 25, 32 * 25, 1, 31, 8, 100, 2, cv2.STEREO_SGBM_MODE_SGBM_3WAY)

    def disparity(self, left, right):
        g = [cv2.cvtColor(i, cv2.COLOR_BGR2GRAY) for i in (left, right)]
        return self.m.compute(*g).astype(np.float32) / 16

    def box_distance(self, disp, box):
        """Forward distance to the near face of the object, and its sideways position."""
        x0, y0, x1, y1 = box; w, h = x1 - x0, y1 - y0
        a, b = int(max(x0 + .12 * w, 0)), int(x1 - .12 * w); c, d = int(max(y0 + .25 * h, 0)), int(y1 - .25 * h)
        p = disp[c:d, a:b]; p = p[p > 1]
        if p.size < 25:
            return None
        h, e = np.histogram(np.log(p), 40, (0, 5)); k = int(np.argmax(np.convolve(h, [1, 1, 1], 'same')))   # largest surface in the box
        q = p[abs(np.log(p) - (e[k] + e[k + 1]) / 2) < .15]                    # drops the background and poles in front
        z = self.cam.f * self.cam.base / float(np.percentile(q, self.near)) - self.MARGIN
        return z, -((x0 + x1) / 2 - self.cam.cx) * z / self.cam.f


# ---------------------------------------------------------------- tracking and braking
@dataclass
class Track:
    id: int
    name: str
    s: np.ndarray                         # gap, closing speed (positive when the gap shrinks)
    P: np.ndarray
    y: float
    hits: int = 1
    miss: int = 0
    box: tuple = field(default=None)


SPREAD = .35                                                  # m, measured spread of the stereo distance
OVER = .2                                                     # least overlap of two boxes to be the same object


def overlap(a, b):
    w = max(0, min(a[2], b[2]) - max(a[0], b[0])); h = max(0, min(a[3], b[3]) - max(a[1], b[1])); i = w * h
    return i / max(1e-6, (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i)


class Tracker:
    """Constant closing speed filter for each object. An object counts after three sightings."""
    def __init__(self):
        self.t, self.n = [], 0

    def step(self, meas, dt):
        F = np.array([[1, -dt], [0, 1]]); G = np.array([[dt * dt / 2], [dt]]); Q = G @ G.T * 3.0 ** 2
        for t in self.t:
            t.s = F @ t.s; t.P = F @ t.P @ F.T + Q; t.miss += 1
        free = set(range(len(meas)))
        for t in sorted(self.t, key=lambda t: -t.hits):
            c = [(1 - overlap(t.box, meas[i][3]) + .1 * abs(meas[i][1] - t.s[0]), i) for i in free
                 if overlap(t.box, meas[i][3]) > OVER and abs(meas[i][1] - t.s[0]) < max(2.0, .15 * t.s[0])]
            if not c:
                continue
            i = min(c)[1]
            name, z, y, box = meas[i]; free.discard(i)
            R = SPREAD ** 2 + (.0009 * z * z) ** 2                   # stereo error grows with distance squared
            S = t.P[0, 0] + R; K = t.P[:, 0] / S
            t.s = t.s + K * (z - t.s[0]); t.P = t.P - np.outer(K, t.P[0]); t.y += .5 * (y - t.y)
            t.hits += 1; t.miss = 0; t.box = box; t.name = name
        for i in free:
            name, z, y, box = meas[i]; self.n += 1
            self.t.append(Track(self.n, name, np.array([z, 0.0]), np.diag([.5, 36.0]), y, box=box))
        self.t = [t for t in self.t if t.miss <= 3]
        return [t for t in self.t if t.hits >= 3]


def in_path(t, lane=None, half=1.0):
    """Is the object inside the strip the buggy will drive through?"""
    x = t.s[0]
    c = LaneFinder.centre(lane, x) if lane and lane.get('ok') and x < 25 else 0.0
    return abs(t.y - c) < half


def brake_now(gap, closing, stop_gap=6.0, decel=3.0, delay=.12):
    """Same rule as the MATLAB vehicle model: brake when a gentle stop would only just fit."""
    return closing > .5 and gap - stop_gap <= closing * abs(closing) / (2 * decel) + closing * delay


def brake_for(tracks):
    """The object to brake for, or None. Seen in this picture or the last one."""
    c = [t for t in tracks if in_path(t) and t.miss <= 1 and brake_now(t.s[0], t.s[1])]
    return min(c, key=lambda t: t.s[0]) if c else None
