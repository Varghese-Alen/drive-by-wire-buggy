"""Scores the camera software against public driving data. args: data folder, output folder

data/kitti/raw, data/kitti/road   KITTI Vision Benchmark, CC BY-NC-SA 3.0
data/rellis                       RELLIS-3D example pictures, CC BY-NC-SA 3.0
data/model/yolox.onnx             YOLOX-S from OpenCV Zoo, Apache 2.0
"""
import sys, os, glob, json, csv, math, time
import xml.etree.ElementTree as ET
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from buggy_vision import *
D, O = sys.argv[1], sys.argv[2]; part = sys.argv[3]; os.makedirs(O, exist_ok=True)
CAM = Camera(721.5377, 609.5593, 172.854, 0.5327, 1.65)

def lanes(held):
    rows = []; T = []      # every third picture was used for tuning, the rest only for the final score
    for p in sorted(glob.glob(D + '/kitti/road/data_road/training/image_2/um_*.png')):
        if (int(p[-10:-4]) % 3 != 0) != held: continue
        n = os.path.basename(p)[3:9]; im = cv2.imread(p); gt = cv2.imread(D + '/kitti/road/data_road/training/gt_image_2/um_lane_%s.png' % n)
        P = [l.split() for l in open(D + '/kitti/road/data_road/training/calib/um_%s.txt' % n)]; q = [float(v) for v in next(l for l in P if l and l[0] == 'P2:')[1:]]
        lf = LaneFinder(Camera(q[0], q[2], q[6], .5327, 1.65)); t = time.perf_counter(); r = lf.find(im); T.append(time.perf_counter() - t)
        g = cv2.warpPerspective(((gt[:, :, 0] > 0) * 255).astype(np.uint8), lf.H, (lf.w, lf.h), flags=cv2.INTER_NEAREST)
        e = []; wt = []
        for x in (8, 10, 12, 15):
            u = np.nonzero(g[int((lf.X1 - x) / lf.RES)])[0]
            if len(u) < 30 or u[0] <= 1 or u[-1] >= lf.w - 2: continue
            yl, yr = lf.Y - u[0] * lf.RES, lf.Y - u[-1] * lf.RES; wt.append(yl - yr)
            if r['ok']: e.append(LaneFinder.centre(r, x) - (yl + yr) / 2)
        rows.append([n, int(r['ok']), r.get('why', ''), '%.2f' % np.mean(wt) if wt else '', '%.3f' % np.mean(e) if e else '', '%.3f' % np.max(np.abs(e)) if e else ''])
    with open(O + '/lane_results%s.csv' % ('_heldout' if held else '_tuning'), 'w', newline='') as f: w = csv.writer(f); w.writerow('picture,lane_found,reason_if_not,true_width_m,mean_centre_error_m,worst_centre_error_m'.split(',')); w.writerows(rows)
    e = np.array([float(r[4]) for r in rows if r[4]]); n = len(rows)
    off = [LaneFinder(Camera(1400, 960, 600, .5, 1.6)).find(cv2.imread(p)) for p in sorted(glob.glob(D + '/rellis/ex/*/pylon_camera_node/*.jpg'))]
    return dict(pictures=n, found=sum(r[1] for r in rows), scored=len(e), median_abs_error_m=float(np.median(abs(e))), p90_abs_error_m=float(np.percentile(abs(e), 90)),
                wrong_over_half_metre=int((abs(e) > .5).sum()), ms_per_picture=1000 * float(np.median(T)), offroad_pictures=len(off), offroad_false_lanes=sum(o['ok'] for o in off))

def tracklets(path):
    T = []
    for it in ET.parse(path).getroot().find('tracklets').findall('item'):
        g = lambda k: it.find(k).text; f0 = int(g('first_frame'))
        P = [[float(p.find(k).text) for k in ('tx', 'ty', 'tz', 'rz')] for p in it.find('poses').findall('item')]
        T.append(dict(type=g('objectType'), h=float(g('h')), w=float(g('w')), l=float(g('l')), f0=f0, P=P))
    return T

def cal(name):
    c = {}
    for l in open(D + '/kitti/calib/2011_09_26/' + name):
        k, _, v = l.partition(':')
        try: c[k] = np.array([float(x) for x in v.split()])
        except ValueError: pass
    return c

def objects(drive, dt_step=2):
    base = D + '/kitti/raw/2011_09_26/2011_09_26_drive_%s_sync' % drive; L = sorted(glob.glob(base + '/image_02/data/*.png'))
    v2c = cal('calib_velo_to_cam.txt'); c2c = cal('calib_cam_to_cam.txt'); Tr = np.eye(4); Tr[:3, :3] = v2c['R'].reshape(3, 3); Tr[:3, 3] = v2c['T']
    R0 = np.eye(4); R0[:3, :3] = c2c['R_rect_00'].reshape(3, 3); P2 = c2c['P_rect_02'].reshape(3, 4)
    truth = tracklets(glob.glob(D + '/kitti/t%s/*/*/tracklet_labels.xml' % drive)[0]); net = ObjectFinder(D + '/model/yolox.onnx'); st = Stereo(CAM); lf = LaneFinder(CAM); trk = Tracker(); rows = []; seen = {}; tm = []; shots = []
    for p in L:
        i = int(os.path.basename(p)[:-4]); im = cv2.imread(p); ri = cv2.imread(p.replace('image_02', 'image_03')); v = float(open(base + '/oxts/data/%010d.txt' % i).read().split()[8])
        t0 = time.perf_counter(); det = net.run(im); t1 = time.perf_counter(); disp = st.disparity(im, ri); M = []
        for nme, s, x0, y0, x1, y1 in det:
            q = st.box_distance(disp, (x0, y0, x1, y1))
            if q and q[0] < 60: M.append((nme, q[0], q[1], (x0, y0, x1, y1)))
        T = trk.step(M, .1 * dt_step); lane = lf.find(im); tm.append((t1 - t0, time.perf_counter() - t1)); G = []
        for k, t in enumerate(truth):
            j = i - t['f0']
            if not 0 <= j < len(t['P']): continue
            x, y, z, a = t['P'][j]; c, s = math.cos(a), math.sin(a); C = np.array([[x + c * dx * t['l'] / 2 - s * dy * t['w'] / 2, y + s * dx * t['l'] / 2 + c * dy * t['w'] / 2, z + dz * t['h'], 1] for dx in (-1, 1) for dy in (-1, 1) for dz in (0, 1)]).T
            q = R0 @ Tr @ C
            if q[2].min() < 1: continue
            u = P2 @ q; u = u[:2] / u[2]; b = (max(u[0].min(), 0), max(u[1].min(), 0), min(u[0].max(), 1241), min(u[1].max(), 374))
            if b[2] - b[0] < 8 or b[3] - b[1] < 15: continue
            ctr = R0 @ Tr @ np.array([x, y, z, 1]); G.append((k, t['type'], float(q[2].min()), -float(ctr[0]), b))
        used = set()
        for k, ty, gz, gy, b in G:
            best = None
            for m, (nme, z, y, a) in enumerate(M):
                ix = max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1])); iou = ix / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - ix)
                if iou > .3 and m not in used and (best is None or iou > best[0]): best = (iou, m, z, y, nme)
            if best: used.add(best[1])
            f = next((t for t in T if best and t.box == M[best[1]][3]), None); pr = seen.get(k); seen[k] = (i, gz); gc = (pr[1] - gz) / (.1 * (i - pr[0])) if pr and i - pr[0] <= 4 else None
            rows.append([drive, i, k, ty, '%.2f' % gz, '%.2f' % gy, '%.2f' % best[2] if best else '', '%.2f' % f.s[0] if f else '', '%.2f' % gc if gc is not None else '', '%.2f' % f.s[1] if f else '', best[4] if best else '', '%.2f' % (v * 3.6)])
        ev = [t for t in T if in_path(t)]; near = min(ev, key=lambda t: t.s[0]) if ev else None
        if near: near = dict(name=near.name, gap=float(near.s[0]), closing=float(near.s[1]), brake=bool(brake_now(near.s[0], near.s[1])))
        shots.append(dict(frame=i, speed=v, dt=.1 * dt_step, meas=[[n, float(z), float(y), [float(q) for q in b]] for n, z, y, b in M], truth=[[k, ty, gz, gy] for k, ty, gz, gy, b in G], lane=bool(lane['ok']), near=near, tracks=[dict(id=t.id, name=t.name, gap=float(t.s[0]), y=float(t.y), box=[float(q) for q in t.box]) for t in T if t.miss == 0]))
    return rows, shots, tm

if part.startswith('lane'):
    r = lanes(part == 'lane_heldout'); json.dump(r, open(O + '/%s.json' % part, 'w'), indent=1); print(json.dumps(r))
else:
    r, s, tm = objects(part, 4 if part == '0052' else 2); json.dump(s, open(O + '/drive_%s.json' % part, 'w'))
    with open(O + '/objects_%s.csv' % part, 'w', newline='') as f: w = csv.writer(f); w.writerow('drive,frame,object,type,true_distance_m,true_side_m,stereo_distance_m,tracked_distance_m,true_closing_mps,tracked_closing_mps,found_as,own_speed_kmh'.split(',')); w.writerows(r)
    tm = np.median(np.array(tm), 0) * 1000; print('frames', len(s), 'object ms %.0f stereo+rest ms %.0f' % tuple(tm)); json.dump(dict(frames=len(s), object_ms=tm[0], stereo_ms=tm[1]), open(O + '/time_%s.json' % part, 'w'))
    for lo, hi in ((0, 10), (10, 20), (20, 30), (30, 45)):
        q = [x for x in r if lo <= float(x[4]) < hi]; h = [float(x[6]) - float(x[4]) for x in q if x[6]]
        if q: print('%d-%d m: seen %d of %d, median err %.2f, abs med %.2f, p90 %.2f' % (lo, hi, len(h), len(q), np.median(h) if h else 0, np.median(np.abs(h)) if h else 0, np.percentile(np.abs(h), 90) if h else 0))
