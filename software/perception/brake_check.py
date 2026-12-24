"""Scores every brake decision against the dataset labels. args: folder with drive_*.json from evaluate.py, drive numbers...
The label answer uses the same rule with the true gap and true closing speed (from the previous labelled frame)."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from buggy_vision import Tracker, in_path, brake_now, brake_for
def score(D, drive, show=False):
    J = json.load(open('%s/drive_%s.json' % (D, drive))); trk = Tracker(); last = {}; n = dict(frames=0, right_brake=0, false_brake=0, missed_brake=0, right_clear=0)
    for x in J:
        T = trk.step([(a, b, c, tuple(d)) for a, b, c, d in x['meas']], x['dt']); got = brake_for(T); want = False; why = ''
        for k, ty, z, y in x['truth']:
            v = (last[k][1] - z) / (.1 * (x['frame'] - last[k][0])) if k in last and x['frame'] - last[k][0] <= 5 else None
            if v is not None and abs(y) < 1.0 and brake_now(z, v): want = True; why += '%s %.1f m %.1f m/s ' % (ty, z, v)
            last[k] = (x['frame'], z)
        n['frames'] += 1; k = ('right_brake' if want else 'false_brake') if got else ('missed_brake' if want else 'right_clear'); n[k] += 1
        if show and k in ('false_brake', 'missed_brake'): print('  ', drive, x['frame'], k, '| labels:', why or [(q[1], round(q[2], 1), round(q[3], 1)) for q in x['truth'] if abs(q[3]) < 1.5], '| tracker:', '%s %.1f m %.1f m/s' % (got.name, got.s[0], got.s[1]) if got else '-')
    return n
if __name__ == '__main__':
    R = {d: score(sys.argv[1], d, True) for d in sys.argv[2:]}; print(json.dumps(R)); json.dump(R, open(sys.argv[1] + '/brake_check.json', 'w'), indent=1)
