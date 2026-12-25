"""Off-road driving from two camera pictures: see the track, find solid things, choose a path and a speed.

Input: the left and right picture, wheel speed and turn rate. Output: steering column angle, speed and brake for the low-level controller.
It knows nothing else about the world. Units are metres, seconds and radians. x is forward and y is left, from the middle of the rear axle.
"""
import math
import os
import sys
import cv2
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'perception'))
from buggy_vision import Camera, Stereo

CAM_X, CAM_Z = .852, 1.422                          # camera place on the car, from the CAD model
CAM = Camera(f=380, cx=320, cy=192, base=.12, height=CAM_Z, pitch=math.radians(10))
RATIO, WHEELBASE = 4.0616, 1.4478                   # column degrees per road wheel degree, from the steering table
HALF, NOSE, TAIL = .74, 1.75, -.35                  # half width, front and rear end of the car
RES, X1, Y1 = .1, 18., 9.                           # ground map: 10 cm cells, 18 m ahead, 9 m to each side


class Eyes:
    """Turns one stereo picture into a map of the ground: how likely each cell is track, and which cells hold something solid."""
    def __init__(self, onnx):
        self.net = cv2.dnn.readNet(onnx); self.stereo = Stereo(CAM, maxdisp=64); self.mem = [[None, 0], [None, 0]]; self.maybe = []
        self.nx, self.ny = int(X1 / RES), int(2 * Y1 / RES); gx = (np.arange(self.nx) + .5) * RES; gy = Y1 - (np.arange(self.ny) + .5) * RES; self.GX, self.GY = [g.astype(np.float32) for g in np.meshgrid(gx, gy, indexing='ij')]
        v, u = np.mgrid[0:384:2, 0:640:2]; self.u, self.v = (u - CAM.cx) / CAM.f, (v - CAM.cy) / CAM.f; self.plane = np.array([0, 0, 0, 0, 0, 0.])

    def healthy(self, img, lens):
        """A black, blinded or frozen picture must not be driven on."""
        g = cv2.resize(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (80, 48), interpolation=cv2.INTER_AREA).astype(np.float32); m, s = float(g.mean()), float(g.std())
        k = self.mem[lens]; k[1] = k[1] + 1 if k[0] is not None and float(np.abs(g - k[0]).max()) == 0 else 0; k[0] = g
        return m > 6 and m < 249 and s > 3 and k[1] < 2

    def look(self, left, right):
        x = cv2.dnn.blobFromImage(cv2.resize(left, (320, 192), interpolation=cv2.INTER_AREA), 1 / 255.); self.net.setInput(x); y = self.net.forward()[0]
        y = np.exp(y - y.max(0)); y /= y.sum(0); track, thing, body = [cv2.resize(q, (320, 192)) for q in (y[1], y[2] + y[4], y[4])]; self.body_img = body; self.track_img, self.thing_img = track, thing
        d = self.stereo.disparity(left, right)[::2, ::2]; ok = d > 1.5; Z = CAM.f * CAM.base / np.maximum(d, .1); c, s = math.cos(CAM.pitch), math.sin(CAM.pitch)
        X, Y, H = Z * c - self.v * Z * s + CAM_X, -self.u * Z, CAM_Z - (Z * s + self.v * Z * c)         # every point in the car's own frame
        # shape of the ground, fitted to points the network calls track
        q = ok & (track > .6) & (X > 2) & (X < 16); n = int(q.sum()); P = self.plane.copy()
        basis = lambda x, y: np.stack([np.ones_like(x), x, y, x * x / 10, x * y / 10, y * y / 10], -1)
        if n > 400:
            i = np.flatnonzero(q)[::max(1, n // 3000)]; x, yy, h = X.flat[i], Y.flat[i], H.flat[i]; A = basis(x, yy); w0 = 1 / (.02 + .0022 * x * x) ** 2; reg = np.diag([1, 30, 30, 300, 300, 600.]) * 40
            for _ in range(4):
                r = h - A @ P; w = w0 / (1 + (r / (.04 + .004 * x * x)) ** 2); P = np.linalg.solve((A * w[:, None]).T @ A + reg, (A * w[:, None]).T @ h + reg @ (self.plane * .8))
            if abs(P[0]) < .5 and abs(P[1]) < .4 and abs(P[2]) < .4: self.plane = P
        P = self.plane; gz = (basis(self.GX, self.GY) @ P).astype(np.float32); self.gz = gz
        # each map cell, projected into the picture
        fx, dz = self.GX - CAM_X, CAM_Z - gz; z = fx * c + dz * s; t = dz * c - fx * s; z = np.maximum(z, .1); px, py = (CAM.cx - CAM.f * self.GY / z) / 2, (CAM.cy + CAM.f * t / z) / 2
        seen = (fx > .5) & (px > 1) & (px < 318) & (py > 1) & (py < 190); m = cv2.remap(track.astype(np.float32), px.astype(np.float32), py.astype(np.float32), cv2.INTER_LINEAR)
        # solid things: many points well above the ground in the same cell
        up = H - basis(X, Y) @ P; lim = np.maximum(.17, .0035 * X * X); q = ok & (X > 1.5) & (X < X1 - .1) & (abs(Y) < Y1 - .1) & (up > lim) & (up < 2.1); w = (.35 + thing)[q]
        i, j = (X[q] / RES).astype(int), ((Y1 - Y[q]) / RES).astype(int); cnt = np.zeros((self.nx, self.ny), np.float32); np.add.at(cnt, (i, j), w); cnt = cv2.boxFilter(cnt, -1, (3, 3), normalize=False)
        before, self.maybe, self.people = self.maybe, [], []; n, lab, st, _ = cv2.connectedComponentsWithStats((body > .5).astype(np.uint8))
        for k in range(1, n):                                       # each person: nearest solid distance and side position
            if st[k, 4] < 14: continue
            a = (lab == k) & (d > 1.); a[:] = a & (up > .1)
            if a.sum() < 8: continue
            z0 = float(np.percentile(X[a], 20)); a &= abs(X - z0) < .5 + .05 * z0      # only the nearest part, not the bush behind
            if a.sum() < 8: continue
            z, y, tall, wide = float(np.percentile(X[a], 30)), float(np.median(Y[a])), float(np.percentile(up[a], 97)), st[k, 2] * 2 / CAM.f * float(np.median(Z[a]))
            cut = z < 6 and (st[k, 0] < 3 or st[k, 0] + st[k, 2] > 317 or st[k, 1] < 3 or st[k, 1] + st[k, 3] > 189)      # partly outside the picture
            if z > 16 or tall > 2.6 or wide > 1.6 or (tall < .8 and not cut): continue           # not the size of a person
            self.maybe.append((z, y, tall < .8))
            if any(math.hypot(z - q[0], y - q[1]) < 1.6 for q in before): self.people.append((z, y, tall < .8))     # seen twice
        need = 9 + 2200 / np.maximum(self.GX - CAM_X, 1.5) ** 2 * .12; return m, seen, cnt / need


class Planner:
    """Tries 651 smooth paths on the map, throws away those that hit something, and takes the best of the rest.
    Every path starts from the present steering angle and turns no faster than the steering unit can."""
    N, DS = 46, .25
    def __init__(self):
        k1, k2 = np.meshgrid(np.r_[np.linspace(-.40, .40, 31)], np.linspace(-.25, .25, 21), indexing='ij'); self.k1, self.k2 = k1.ravel(), k2.ravel(); self.s = np.arange(self.N) * self.DS; self.last = 0.

    @staticmethod
    def _ix(x, y): i, j = np.floor(x / RES).astype(int), np.floor((Y1 - y) / RES).astype(int); ok = (i >= 0) & (i < int(X1 / RES)) & (j >= 0) & (j < int(2 * Y1 / RES)); return np.where(ok, i * int(2 * Y1 / RES) + j, -1)

    def paths(self, v, know):
        per_m = math.radians((60. if v * 3.6 > 15 else 120.) / RATIO) / WHEELBASE / max(v, 1.); lag = v * .12; near = 2.0 + .35 * v      # curvature change per metre, and metres driven before the wheels move
        k = np.empty((len(self.k1), self.N)); q = np.full(len(self.k1), know)
        for i, s in enumerate(self.s): k[:, i] = q; q = q if s < lag else q + np.clip((self.k1 if s < near else self.k2) - q, -per_m * self.DS, per_m * self.DS)
        a = np.cumsum(k, 1) * self.DS; a = np.c_[np.zeros(len(a)), a[:, :-1]]; c, z = np.cos(a), np.sin(a); self.x, self.y = np.cumsum(c, 1) * self.DS - self.DS, np.cumsum(z, 1) * self.DS; self.kmax = np.abs(k[:, :24]).max(1)
        return [self._ix(self.x + b * c, self.y + b * z) for b in (.2, .9, 1.45)], [self._ix(self.x + b * c - l * z, self.y + b * z + l * c) for b in (0, 1.35) for l in (-.62, 0, .62)]

    def choose(self, track, solid, v, know):
        body, tyre = self.paths(v, know); gap = cv2.distanceTransform((~solid).astype(np.uint8), cv2.DIST_L2, 3) * RES; g = np.append(gap.ravel(), 9.); t = np.append(track.ravel(), .35); clear = np.min([g[i] for i in body], 0); on = np.array([t[i] for i in tyre])
        near = self.s < .3; bad = (clear < .80) & ~near[None]; off = (on.mean(0) < .42); off[:, :6] = False; off = off & np.c_[off[:, 1:], off[:, -1:]]
        first = lambda b: np.where(b.any(1), b.argmax(1), self.N - 1); hit, leave = first(bad), first(off); end = np.minimum(hit, leave); free = self.s[end]
        inside = np.arange(self.N)[None] <= end[:, None]; n = inside.sum(1); wet = ((1 - on.min(0)) * inside).sum(1) / n; mid = ((1 - on.mean(0)) * inside).sum(1) / n; close = (np.clip(1.25 - clear, 0, .5) * inside).sum(1) / n
        cost = -1.0 * np.minimum(free, 11) + 4 * wet + 3 * mid + 6 * close + 1.5 * abs(self.k1 - self.last) + 1.0 * abs(self.k1) + .5 * abs(self.k2 - self.k1) + 25 * np.maximum(0, self.kmax * v * v - 4.2) / 4
        b = int(np.argmin(cost)); self.last = float(self.k1[b]); return b, float(free[b]), bool(hit[b] <= leave[b] and bad[b].any())


class Driver:
    """One step for every picture. Keeps a short memory of the ground so things under the nose are not forgotten."""
    STOP_GAP, DECEL, PUSH, SIDE = 1.6, 2.8, 1.1, 2.3             # PUSH: ask for little more than the present speed, or the rear wheels spin on dirt
    def __init__(self, onnx, top_kmh=20., delay=.12):
        self.eyes, self.plan, self.top, self.delay = Eyes(onnx), Planner(), top_kmh / 3.6, delay; e = self.eyes; self.track = np.full((e.nx, e.ny), .35, np.float32); self.solid = np.zeros((e.nx, e.ny), np.float32); self.blind = 0; self.braking = False; self.why = ''; self.path = None; self.column = 0.; self.hold = 0; self.people = []; self.late = self.asked = self.v0 = 0.

    def _move(self, ds, dyaw):
        """Shift the remembered map by how far the wheels say the car has moved."""
        c, s = math.cos(dyaw), math.sin(dyaw); ny = self.eyes.ny; P = np.float32([[0, 0], [0, 100], [100, 0]]); Q = []
        for u, v in P: x, y = v * RES, Y1 - u * RES; X, Y = ds + c * x - s * y, s * x + c * y; Q.append(((Y1 - Y) / RES, X / RES))
        M = cv2.getAffineTransform(P, np.float32(Q)); f = cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP
        self.people = [[c * (x - ds) + s * y, -s * (x - ds) + c * y, a] for x, y, a in self.people]
        self.track = cv2.warpAffine(self.track, M, (ny, self.eyes.nx), flags=f, borderValue=.35); self.solid = cv2.warpAffine(self.solid, M, (ny, self.eyes.nx), flags=f, borderValue=0)

    def step(self, left, right, v, yawrate, dt, column=None):
        self._move(v * dt, yawrate * dt)
        if not (self.eyes.healthy(left, 0) & self.eyes.healthy(right, 1)):
            self.blind += 1; self.why = 'camera'; self.braking = True; return dict(column=self.column, speed=0., brake=.45, why='camera', free=0.)
        m, seen, ev = self.eyes.look(left, right); self.track = np.where(seen, .45 * self.track + .55 * m, self.track); self.solid = np.where(seen, np.clip(self.solid * .72 + .42 * np.minimum(ev, 1.5) - .04, 0, 1), self.solid * .995)
        solid = self.solid > .5; solid[:int((NOSE - .15) / RES), int((Y1 - HALF) / RES):int((Y1 + HALF) / RES)] = False        # the car itself
        b, free, thing = self.plan.choose(self.track, solid, v, math.tan(math.radians((self.column if column is None else column) / RATIO)) / WHEELBASE); k = float(self.plan.k1[b]); self.path = b
        room = max(0., free - (self.STOP_GAP if thing else .3)); bend = float(self.plan.kmax[b]); want = min(self.top, math.sqrt(self.SIDE / max(bend, 1e-3)), max(0., math.sqrt(2 * self.DECEL * room + (self.DECEL * self.delay * 2) ** 2) - self.DECEL * self.delay * 2))
        px, py = self.plan.x[b], self.plan.y[b]; person = 99.
        for p in self.people: p[2] += dt
        for x, y, part in self.eyes.people:
            q = next((p for p in self.people if math.hypot(p[0] - x, p[1] - y) < 1.8), None)
            if q: q[:] = [x, y, 0.]
            elif not part: self.people.append([x, y, 0.])           # a part of a shape can confirm a person, not make a new one
        self.people = [p for p in self.people if p[2] < (3. if p[0] < 5.5 else .6) and p[0] > -1]      # close ones are remembered longer: the camera loses them
        for x, y, _ in self.people:                               # people move: slow down near them, stop if they are close to the path
            i = int(np.argmin(np.hypot(px - x, py - y))); side = float(np.hypot(px[i] - x, py[i] - y)) if x < px[-1] else abs(y - py[-1])
            if x > -.5 and side < 3.2: gap = x - NOSE - 1.8 - .3 * v; near = side < 2.3; person = min(person, gap); want = min(want, math.sqrt(max(0., 2 * 2.0 * max(gap, 0))) if near else max(1.7, math.sqrt(2 * 2.2 * max(gap, 0))))
        if person < 40: self.hold = 8
        elif self.hold > 0: self.hold -= 1; want = min(want, 1.7)    # a person just out of sight is still there
        room = min(room, max(person, 0.) if want < .7 else room)
        if want < .7: want = 0.
        need = (v * v / (2 * max(room - v * self.delay, .15))) if v > .3 else 0.; brake = 0.
        if want == 0: brake = max(.35, min(1., need / 7.)) if v > .05 else .35
        elif v > want + (.2 if person < 40 else .5): brake = float(np.clip((max(need, 1.6 * (v - want)) + self.late) / 7.8, .08, 1.))
        # going downhill the same brake slows the car less: add what was missing
        self.late = float(np.clip(self.late + .5 * (self.asked - (self.v0 - v) / dt), 0, 4)) if self.asked > 1 and brake > 0 else 0.; self.asked, self.v0 = brake * 7.8, v
        self.why = 'person' if person < 6 else 'object' if want < self.top * .5 and thing else 'no track' if want == 0 else ''; col = math.degrees(math.atan(WHEELBASE * k)) * RATIO; self.column = float(np.clip(col, -147, 147))
        now = 0. if column is None else math.tan(math.radians(column / RATIO)) / WHEELBASE; ask = min(want, v + self.PUSH * max(.25, 1 - (v * v * abs(now) / 3.2) ** 2))   # grip used for turning is not there for pushing
        self.slide = v > 2 and abs(yawrate - v * now) > .35
        if self.slide: ask = 0.                                     # the car turns more than the wheels ask: lift off
        return dict(column=self.column, speed=ask * 3.6, brake=brake, why=self.why, free=free)
