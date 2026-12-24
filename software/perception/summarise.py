"""Combines the scores of the unseen drives into results/camera_error.json. The braking scenes in 08-simulation use the last four numbers."""
import csv, json, os, sys, numpy as np
O = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results'); U = ['0048', '0052', '0014', '0059']; R = [r for d in U for r in csv.DictReader(open('%s/objects_%s.csv' % (O, d)))]
T = lambda r: float(r['true_distance_m']); E = lambda q: np.array([float(r['stereo_distance_m']) - T(r) for r in q if r['stereo_distance_m']]); B = []
for lo, hi in ((0, 10), (10, 20), (20, 30), (30, 45)):
    q = [r for r in R if lo <= T(r) < hi]; e = E(q); B.append(dict(from_m=lo, to_m=hi, objects=len(q), found=len(e), median_error_m=round(float(np.median(e)), 2), median_abs_error_m=round(float(np.median(abs(e))), 2), p90_abs_error_m=round(float(np.percentile(abs(e), 90)), 2)))
near = [r for r in R if T(r) < 20 and abs(float(r['true_side_m'])) < 3]; rs = lambda q: 1.4826 * float(np.median(abs(E(q) - np.median(E(q))))); a, b = rs([r for r in R if T(r) < 15]), rs([r for r in R if 15 <= T(r) < 35]); k = max(0, (b - a) / 16)
out = dict(tuned_on=['0005'], scored_on=U, bands=B, ahead_within_20_m=dict(objects=len(near), found=len(E(near))), bias_m=round(float(np.median(E([r for r in R if T(r) < 30]))), 3), sd_per_m=round(k, 4), sd0_m=round(max(.05, a - 9 * k), 3), miss_rate=round(max(1 - len(E(near)) / len(near), 3 / len(near)), 3))   # never better than the sample can prove
json.dump(out, open(O + '/camera_error.json', 'w'), indent=1); print(json.dumps(out))
