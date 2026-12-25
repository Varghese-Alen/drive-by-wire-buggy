"""Lets the buggy drive itself on tracks it has never seen, and judges the result with the true positions.

simulate.py <trail.onnx> <plant library> <out.csv> <scene> <first seed> <count>
scenes: clear, log, rock, person, low sun, dust, dusk, faint track, camera dies, computer dies
"""
import csv, ctypes, json, math, os, sys, time
import cv2
import numpy as np
from world import World, Renderer, rot
from drive import Driver, CAM, CAM_X, CAM_Z, HALF, NOSE, TAIL
from trail_net import camera_noise

HERE = os.path.dirname(os.path.abspath(__file__)); SIM = os.path.join(HERE, '..', '..', '08-simulation'); MODE = ['off', 'self test', 'manual', 'ready', 'auto', 'safe stop']
DT = .1                                                # ten pictures a second


def parameters(mu):
    s = json.load(open(os.path.join(SIM, 'results.json')))['driver75']; m = json.load(open(os.path.join(SIM, 'maneuvers.json')))
    return [s['m'], s['I'][2], 1.4478, s['c'][0], s['c'][2], 1.270, 1.2192, mu, 9., m['front_roll_share'], m['roll_at_limit_deg'] / m['limit_g'], 4.0616, .285]


class Car:
    def __init__(self, lib, x, y, yaw, mu):
        L = self.L = ctypes.CDLL(os.path.abspath(lib)); L.car_new.restype = ctypes.c_void_p; L.car_new.argtypes = [ctypes.POINTER(ctypes.c_double)] + [ctypes.c_double] * 3; L.car_step.argtypes = [ctypes.c_void_p, ctypes.c_int] + [ctypes.c_double] * 5 + [ctypes.POINTER(ctypes.c_double)]; L.car_silent.argtypes = [ctypes.c_void_p, ctypes.c_int]; L.car_free.argtypes = [ctypes.c_void_p]
        p = parameters(mu); self.b = p[3]; self.h = L.car_new((ctypes.c_double * 13)(*p), x + self.b * math.cos(yaw), y + self.b * math.sin(yaw), yaw); self.s = (ctypes.c_double * 14)(); self.step(0, 0, 0, .3, 0, 0)
    def step(self, n, col, kmh, brake, gx, gy):
        self.L.car_step(self.h, n, col, kmh, brake, gx, gy, self.s); s = self.s; self.yaw, self.v, self.r, self.phi, self.col, self.bar, self.mode, self.faults = s[2], s[3], s[5], s[7], s[8], s[9], int(s[10]), int(s[11]); self.x, self.y = s[0] - self.b * math.cos(self.yaw), s[1] - self.b * math.sin(self.yaw)
    def close(self): self.L.car_free(self.h)


def posture(W, car):
    """How the car sits on the ground: height, nose-down angle, left-up angle."""
    c, s = math.cos(car.yaw), math.sin(car.yaw); q = [(1.4478, .635), (1.4478, -.635), (0, .61), (0, -.61)]; z = [W.height(car.x + a * c - b * s, car.y + a * s + b * c) for a, b in q]
    return (z[2] + z[3]) / 2, math.atan2((z[2] + z[3] - z[0] - z[1]) / 2, 1.4478), math.atan2((z[0] + z[2] - z[1] - z[3]) / 2, 1.24)


def touching(car, solids, extra=None):
    """Smallest gap between the outline of the car and anything solid."""
    best = 99.; c, s = math.cos(car.yaw), math.sin(car.yaw)
    for x, y, r in list(solids) + ([(*extra, .22)] if extra is not None else []):
        dx, dy = x - car.x, y - car.y; a, b = c * dx + s * dy, -s * dx + c * dy; best = min(best, math.hypot(max(TAIL - a, 0, a - NOSE), max(abs(b) - HALF, 0)) - r)
    return best


def run(R, onnx, lib, seed, scene, keep=None, top=20.):
    event = scene if scene in ('log', 'rock', 'person') else None; hard = scene if scene in ('low sun', 'dust', 'dusk', 'faint track') else None
    W = World(seed, hard=hard, event=event); R.load(W); r = np.random.default_rng(seed + 77); mu = r.uniform(.5, .7); i0 = 16; car = Car(lib, *W.line[i0], W.yaw[i0] + r.normal(0, .06), mu); drv = Driver(onnx, top); fail_at = r.uniform(5, 12)
    solids = [q for q in W.solids]; n = W.inst.get('rock'); near = lambda a: [(q[0], q[1], q[8] * .8) for q in a if W.tree.query(q[:2])[0] < 6] if a is not None else []
    solids += near(n) + [(q[0], q[1], q[8] * .75) for q in W.inst.get('bush', []) if q[2] - W.height(q[0], q[1]) < 1.2 and W.tree.query(q[:2])[0] < 6] + [(q[0], q[1], q[8]) for q in (W.inst.get('tube') if W.inst.get('tube') is not None else []) if W.tree.query(q[:2])[0] < 6]
    t = 0; still = 0; res = 'too slow'; off = []; vmax = 0; gap_min = 99.; clock = []; shake = np.zeros(3); wide = []; frozen = None; cmd = dict(column=0., speed=0., brake=.3, why='', free=0.); queue = [cmd]; stop_t = None; dist = 0; s = i0 * .25; worst = -9.; v_fail = 0
    while t < 90:
        z, pitch, roll = posture(W, car); shake = .5 * shake + r.normal(0, 1, 3) * np.array([.004, .006, .005]) * min(1, car.v / 3); M = rot(car.yaw, pitch + shake[1], roll + math.radians(car.phi) + shake[2]); base = np.array([car.x, car.y, z + shake[0]])
        eye = base + M @ np.array([CAM_X, 0, CAM_Z]); C = M @ rot(0, CAM.pitch, 0); person = W.person(0); ahead = math.hypot(*(W.walker['p'] - (car.x, car.y))) - NOSE if W.walker else 99.; W.walk(ahead, DT, car.v < .1 and W.walker is not None and math.hypot(*(person - (car.x + .7 * math.cos(car.yaw), car.y + .7 * math.sin(car.yaw)))) < 2.6)
        L = R.draw(eye, C, CAM.f); Q = R.draw(eye - C[:, 1] * CAM.base, C, CAM.f, new_shadow=False); blur = .10 * car.v; g = W.gain
        L, Q = camera_noise(L, r, g, W.noise, blur), camera_noise(Q, r, g * r.uniform(.97, 1.03), W.noise, blur)
        if scene == 'camera dies' and t > fail_at:
            if frozen is None: frozen = (L * 0, Q * 0) if seed % 2 else (L, Q); v_fail = car.v
            L, Q = frozen
        if scene == 'computer dies' and t > fail_at and not v_fail: car.L.car_silent(car.h, 1); v_fail = car.v
        c0 = time.perf_counter(); cmd = drv.step(L, Q, car.v * (1 + r.normal(0, .01)), car.r + r.normal(0, .01), DT, car.col); clock.append(time.perf_counter() - c0); queue.append(cmd); old = queue[-2]
        gx, gy = 9.81 * math.sin(pitch), -9.81 * math.sin(roll)
        if keep: keep(W, car, drv, L, dict(t=t, base=base, M=M, eye=eye, C=C, cmd=cmd, s=s))
        car.step(100, old['column'], old['speed'], old['brake'], gx, gy)                     # the car gets each decision one picture late
        t += DT; dist += car.v * DT; vmax = max(vmax, car.v); fx, fy = car.x + .72 * math.cos(car.yaw), car.y + .72 * math.sin(car.yaw); s, e, a = W.progress(fx, fy); off.append(e); p = W.person(0); gap = touching(car, solids, p); gap_min = min(gap_min, gap)
        wheel = max(abs(W.progress(car.x + a_ * math.cos(car.yaw) - b_ * math.sin(car.yaw), car.y + a_ * math.sin(car.yaw) + b_ * math.cos(car.yaw))[1]) for a_ in (0, 1.4478) for b_ in (-.72, .72)) - W.half; worst = max(worst, wheel); still = still + 1 if car.v < .05 else 0
        if gap <= 0 and car.v > .1: res = 'hit'; break
        if wheel > .75: res = 'left the track'; break
        if s > W.L - 14: res = 'finished'; break
        if still >= (25 if t > 3 else 60): res = 'stopped'; break
    ev = getattr(W, 'event_at', None); car.close()
    return dict(scene=scene, seed=seed, result=res, before_object_m=round(float(ev - s - 1.03), 1) if ev else '', smallest_gap_m=round(float(gap_min), 2), distance_m=round(dist, 1), time_s=round(t, 1), mean_kmh=round(dist / t * 3.6, 1), top_kmh=round(vmax * 3.6, 1), rms_from_middle_m=round(float(np.sqrt(np.mean(np.square(off)))), 2),
                wheel_past_edge_m=round(float(worst), 2), grip=round(mu, 2), step_ms=round(float(np.median(clock)) * 1000), end_mode=MODE[car.mode], kmh_at_fault=round(v_fail * 3.6, 1) if v_fail else '')


if __name__ == '__main__':
    onnx, lib, out, scene = sys.argv[1:5]; a, n = int(sys.argv[5]), int(sys.argv[6]); cv2.setNumThreads(3); R = Renderer(); rows = []
    for seed in range(a, a + n):
        q = run(R, onnx, lib, seed, scene); rows.append(q); print(json.dumps(q), flush=True)
        with open(out, 'w', newline='') as f: w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows(rows)
