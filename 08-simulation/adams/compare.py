"""Reads the Adams request files and compares them with the MATLAB results. args: folder with the .req files"""
import sys, os, csv, json, math
D = sys.argv[1]; H = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(H, '..', '..'); C = lambda p: list(csv.DictReader(open(os.path.join(R, p), encoding='utf-8-sig')))
def req(n):
    L = open(os.path.join(D, n + '.req')).read().split('\n'); q = int(L[2].split()[0]); L = L[3 + q:]; o = []
    while len(L) > q and L[0].strip(): o.append((float(L[0]), [[float(v) for v in l.split()] for l in L[1:q + 1]])); L = L[q + 1:]
    return o
def at(T, x, k): return min(T, key=lambda r: abs(float(r['travel_mm']) - x))[k]
S = req('sweep'); cf, cr = C('02-suspension/data/curves_front.csv'), C('02-suspension/data/curves_rear.csv'); J = json.load(open(os.path.join(R, '02-suspension/data/hardpoints.json'))); out = []; sw = []; deg = math.degrees
for t, q in S:
    tr = round(-75 + 175 * t); cam = [-deg(math.atan2(q[2][0], 1)), -deg(math.atan2(q[2][2], 1))]; toe = -deg(math.asin(q[1][0])); sw.append([tr, round(cam[0], 3), float(at(cf, tr, 'camber_deg')), round(cam[1], 3), float(at(cr, tr, 'camber_deg')), round(toe, 3), float(at(cf, tr, 'toe_in_deg')), round(q[3][0], 1), float(at(cf, tr, 'shock_len_mm'))])
with open(H + '/sweep.csv', 'w', newline='') as f: w = csv.writer(f); w.writerow('travel_mm,front_camber_adams,front_camber_matlab,rear_camber_adams,rear_camber_matlab,front_toe_adams,front_toe_matlab,front_shock_adams,front_shock_matlab'.split(',')); w.writerows(sw)
m = lambda a, b: max(abs(r[a] - r[b]) for r in sw); res = dict(camber_front_max_diff_deg=m(1, 2), camber_rear_max_diff_deg=m(3, 4), toe_max_diff_deg=m(5, 6), shock_max_diff_mm=m(7, 8)); print(res)
V = {(int(r['speed_kmh']), int(r['wheel_angle_deg'])): float(r['yaw_rate_buggy_model']) for r in C('08-simulation/vdb_check.csv')}; res['steady_turn'] = []
for u in (10, 20, 30):
    q = req('steer_%d' % u); y = sum(deg(r[0][4]) for _, r in q[-100:]) / 100; res['steady_turn'].append(dict(speed_kmh=u, adams_deg_s=round(y, 2), matlab_deg_s=round(V[u, 3], 2), diff_pct=round(100 * (y / V[u, 3] - 1), 1), roll_deg=round(q[-1][1][1][0], 2)))
W = 1.48; w1, w2 = 1.1 * W + .25, W + 1; res['lane'] = []; best = 0; path = {}
for u in range(20, 31):
    q = req('lane_%d' % u); P = [(r[0][0] / 1000, r[0][1] / 1000) for _, r in q]
    mg = min([w1 / 2 - abs(y) - W / 2 for x, y in P if 0 <= x <= 12 or 47 <= x <= 60] + [w2 / 2 - abs(y - 2.6) - W / 2 for x, y in P if 24 <= x <= 35]); ok = mg > 0 and P[-1][0] > 60
    if ok and best in (0, u - 1): best = u
    path[u] = P; ml = [r for r in C('08-simulation/maneuvers.csv') if r['manoeuvre'] == 'Double lane change' and int(r['speed_kmh']) == u]
    res['lane'].append(dict(speed_kmh=u, cleared=ok, smallest_gap_m=round(mg, 3), peak_g=round(max(abs(r[0][3]) for _, r in q), 2), peak_roll_deg=round(max(abs(r[1][0]) for _, r in q), 2), speed_end=round(q[-1][1][1][1] * .0036, 1), matlab_gap_m=round(float(ml[0]['margin_m_or_rise_s']), 3) if ml else None, matlab_roll=round(float(ml[0]['peak_roll_deg']), 2) if ml else None))
res['lane_cleared_kmh'] = best
q = req('bump_30'); sh = lambda k: [r[2][k] for _, r in q]; n = [i for i, (t, r) in enumerate(q) if t < 1.0]; tab = lambda T, L: next(a['t'] + (L - a['s']) * (b['t'] - a['t']) / (b['s'] - a['s']) for a, b in zip(T, T[1:]) if min(a['s'], b['s']) <= L <= max(a['s'], b['s'])); ts = lambda T: [dict(t=float(r['travel_mm']), s=float(r['shock_len_mm'])) for r in T]; r0 = C('02-suspension/data/bump_ride.csv')[2]
res['bump'] = dict(front_up_mm=round(tab(ts(cf), min(sh(0))), 1), rear_up_mm=round(tab(ts(cr), min(sh(2))), 1), body_peak_g=round(max(r[1][2] for _, r in q), 2), matlab_front_mm=round(float(r0['front_bump_mm']), 1), matlab_rear_mm=round(float(r0['rear_bump_mm']), 1), matlab_g=round(float(r0['peak_body_g']), 2))
json.dump(res, open(H + '/results.json', 'w'), indent=1); print(json.dumps(res, indent=0)[:3500])
M = C('08-simulation/double_lane_change.csv')[::50]
with open(H + '/lane_path_26.csv', 'w', newline='') as f: w = csv.writer(f); w.writerow(['x_m', 'y_adams_m', 'y_matlab_m']); w.writerows([[x, round(min(path[26], key=lambda p: abs(p[0] - x))[1], 3), round(float(min(M, key=lambda r: abs(float(r['x']) - x))['y']), 3)] for x in range(0, 61)])
