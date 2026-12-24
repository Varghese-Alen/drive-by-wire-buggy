"""Writes Adams Solver models of the buggy (.adm and .acf) from the same points, masses and springs as the CAD and MATLAB work.
args: output folder. Units mm, kg, N, s. x forward from the rear axle, y left, z up from the ground.
  sweep      body held still, each wheel driven from -75 to +100 mm: camber and toe
  bump_30    full car over a 100 mm high, 500 mm long bump at 30 km/h
  steer_VV   3 degree steady turn at 10, 20 and 30 km/h
  lane_VV    double lane change with a driver model that looks ahead, 20 to 30 km/h
Simple on purpose: rigid parts, wheels do not spin, tyre force from slip angle, load and grip 0.7 (the same formula as maneuvers.m)."""
import sys, os, json, csv, math
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(H, '..', '..'); J = lambda p: json.load(open(os.path.join(R, p)))
P, S = J('02-suspension/data/hardpoints.json'), J('08-simulation/results.json'); V = P['vehicle']; L = V['wheelbase']
MT = {r['part']: float(r['mass_kg']) for r in csv.DictReader(open(os.path.join(R, 'parts/mass_table.csv'), encoding='utf-8-sig'))}
CS = list(csv.DictReader(open(os.path.join(R, '02-suspension/data/curves_steer.csv'))))
def cross(a, b): return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
def unit(a): n = math.sqrt(sum(q * q for q in a)); return [q / n for q in a]
def sub(a, b): return [p - q for p, q in zip(a, b)]
class Model:
    def __init__(s, title): s.o = [title, 'UNITS/FORCE=NEWTON, MASS=KILOGRAM, LENGTH=MILLIMETER, TIME=SECOND']; s.np = s.nm = s.nj = s.nq = 0; s.vel = 0
    def w(s, t):
        while len(t) > 78:                                     # Adams lines are short; "," in column 1 continues
            k = max(t.rfind(',', 0, 76), t.rfind('+', 0, 76), t.rfind('*', 0, 76)) + 1; s.o.append(t[:k]); t = ',' + t[k:]
        s.o.append(t)
    def part(s, name, m=None, cm=None, I=None):
        s.np += 1; p = s.np; s.o.append('! ' + name)
        if m is None: s.o.append('PART/%d, GROUND' % p); return p
        c = s.nm + 1; s.w('PART/%d, MASS=%.5g, CM=%d, IP=%.6g,%.6g,%.6g, VX=%.6g' % (p, m, c, *I, s.vel)); s.mark(p, cm); return p
    def mark(s, p, q, d=None):
        s.nm += 1; t = 'MARKER/%d, PART=%d, QP=%.6f,%.6f,%.6f' % (s.nm, p, *q)
        if d: d = unit(d); t += ', REULER=%.8f,%.8f,0' % (math.atan2(d[0], -d[1]), math.acos(max(-1, min(1, d[2]))))
        s.w(t); return s.nm
    def joint(s, k, a, b, q, da=None, db=None): s.nj += 1; i, j = s.mark(a, q, da), s.mark(b, q, db or da); s.w('JOINT/%d, %s, I=%d, J=%d' % (s.nj, k, i, j)); return s.nj
    def req(s, *f):
        s.nq += 1; s.o.append('REQUEST/%d' % s.nq)
        for k, e in zip((2, 3, 4, 6, 7, 8), f): s.o.append(', F%d=%s\\' % (k, e))
def car(title, U=0, fixed=False, road='0', steer=None):
    m = Model(title); m.vel = U; g = m.part('ground'); G = m.mark(g, [0, 0, 0]); D = S['driver75']; c = [1000 * q for q in D['c']]; M = D['m']
    # unsprung corners and arms from the CAD masses; the body gets what is left, so the whole car keeps its mass, balance and inertia
    wm = [MT['Tyre_F_L'] + MT['Rim_F_L'] + MT['FrontHub_L'] + MT['StubAxle_L'] + MT['Knuckle_7075_L'], MT['Tyre_R_L'] + MT['Rim_R_L'] + MT['RearHub_L'] + MT['RearUpright_7075_L']] if 'Tyre_F_L' in MT else [9.74, 9.55]
    am = dict(LA=MT['LowerArm_L'], UA=MT['UpperArm_L'], TR=MT['TieRod_L'], HA=MT['H_Arm_L'], UL=MT['UpperLink_L']); F, B = P['front'], P['rear']; mid = lambda *q: [sum(x[i] for x in q) / len(q) for i in range(3)]
    U_ = []
    for sg in (1, -1):
        f = lambda q: [q[0], sg * q[1], q[2]]; U_ += [(wm[0], f(F['WC'])), (wm[1], f(B['WC'])), (am['LA'], f(mid(F['LF'], F['LR'], F['LBJ']))), (am['UA'], f(mid(F['UF'], F['UR'], F['UBJ']))), (am['TR'], f(mid(F['TRI'], F['TRO']))), (am['HA'], f(mid(B['LIF'], B['LIR'], B['LOF'], B['LOR']))), (am['UL'], f(mid(B['UI'], B['UO'])))]
    U_.append((MT.get('Rack', 1.5), [F['TRI'][0], 0, F['TRI'][2]])); ms = M - sum(q[0] for q in U_); cs = [(M * c[i] - sum(q[0] * q[1][i] for q in U_)) / ms for i in range(3)]; I = [q * 1e6 for q in D['I']]
    par = lambda mm, q: [mm * ((q[1] - c[1]) ** 2 + (q[2] - c[2]) ** 2), mm * ((q[0] - c[0]) ** 2 + (q[2] - c[2]) ** 2), mm * ((q[0] - c[0]) ** 2 + (q[1] - c[1]) ** 2)]
    for mm, q in U_ + [(ms, cs)]: I = [a - b for a, b in zip(I, par(mm, q))]
    I = [a - 2 * b for a, b in zip(I, (.37e6, .65e6, .37e6))]; body = m.part('body with a 75 kg driver', ms, cs, I); bc = m.nm
    if fixed: m.joint('FIXED', body, g, cs, [0, 0, 1])
    rk = m.part('rack', U_[-1][0], U_[-1][1], [2e4, 2e3, 2e4]); jr = m.joint('TRANSLATIONAL', rk, body, U_[-1][1], [0, 1, 0]); W = []; SH = []
    kt, ct = 60., 0.; bal = c[0] / L; Fst = [M * 9.80665 * bal / 2, M * 9.80665 * (1 - bal) / 2]; ks = [q / 1000 for q in S['spring_rate_Npm']]; cd = [q / 1000 for q in S['damper_shock_Nspm']]; MR = [P['results']['MRf'], P['results']['MRr']]
    ideal = m.mark(body, cs, [0, 0, 1])
    for ax, Q in enumerate((F, B)):
        for sg in (1, -1):
            f = lambda q: [q[0], sg * q[1], q[2]]; q = {k: f(v) for k, v in Q.items() if k != 'spin'}; tag = 'front ' if ax == 0 else 'rear '; tag += 'left' if sg > 0 else 'right'
            up = m.part('wheel and carrier ' + tag, wm[ax], q['WC'], [.187e6, .326e6, .187e6]); wc = m.mark(up, q['WC']); sp = Q.get('spin') or [0, math.cos(math.radians(1.5)), math.sin(math.radians(1.5))]; w2 = m.mark(up, [q['WC'][0], q['WC'][1] + sp[1] * 100, q['WC'][2] + sg * sp[2] * 100])
            if ax == 0:
                a = m.part('lower arm ' + tag, am['LA'], mid(q['LF'], q['LR'], q['LBJ']), [2e4, 1e4, 3e4]); m.joint('REVOLUTE', a, body, mid(q['LF'], q['LR']), sub(q['LF'], q['LR'])); m.joint('SPHERICAL', a, up, q['LBJ'])
                u = m.part('upper arm ' + tag, am['UA'], mid(q['UF'], q['UR'], q['UBJ']), [2e4, 1e4, 3e4]); m.joint('REVOLUTE', u, body, mid(q['UF'], q['UR']), sub(q['UF'], q['UR'])); m.joint('SPHERICAL', u, up, q['UBJ']); sh = u
                t = m.part('tie rod ' + tag, am['TR'], mid(q['TRI'], q['TRO']), [4e3, 1e2, 4e3]); d = sub(q['TRO'], q['TRI']); m.joint('UNIVERSAL', t, rk, q['TRI'], cross(d, [1, 0, 0]), [1, 0, 0]); m.joint('SPHERICAL', t, up, q['TRO'])
            else:
                a = m.part('H-arm ' + tag, am['HA'], mid(q['LIF'], q['LIR'], q['LOF'], q['LOR']), [3e4, 3e4, 5e4]); m.joint('REVOLUTE', a, body, mid(q['LIF'], q['LIR']), [1, 0, 0]); m.joint('REVOLUTE', a, up, mid(q['LOF'], q['LOR']), [1, 0, 0]); sh = a
                t = m.part('upper link ' + tag, am['UL'], mid(q['UI'], q['UO']), [4e3, 1e2, 4e3]); d = sub(q['UO'], q['UI']); m.joint('UNIVERSAL', t, body, q['UI'], cross(d, [1, 0, 0]), [1, 0, 0]); m.joint('SPHERICAL', t, up, q['UO'])
            i, j = m.mark(sh, q['SL']), m.mark(body, q['SU']); L0 = math.dist(q['SL'], q['SU']); arms = wm[ax] + (am['LA'] + am['UA']) * .5 if ax == 0 else wm[1] + am['HA'] * .5; pre = (Fst[ax] - arms * 9.80665) / MR[ax]
            lo, hi = [P['results'][('shockF_range', 'shockR_range')[ax]][k] for k in (0, 1)]
            if not fixed: m.nj += 1; m.w('SFORCE/%d, TRANSLATIONAL, I=%d, J=%d, FUNCTION=%.6g-%.6g*(DM(%d,%d)-%.6g)-%.6g*(1+.3*TANH(VR(%d,%d)/20))*VR(%d,%d)+%.6g*MAX(0,%.6g-DM(%d,%d))+%.6g*MAX(0,%.6g-DM(%d,%d))**2-%.6g*MAX(0,DM(%d,%d)-%.6g)' % (m.nj, i, j, pre, ks[ax], i, j, L0, cd[ax], i, j, i, j, 400 / MR[ax] ** 2, lo + 13, i, j, 4 / MR[ax] ** 3, lo + 13, i, j, 400 / MR[ax] ** 2, i, j, hi - 6.5))
            W.append((wc, w2, up)); SH.append((i, j))
    if fixed:
        m.w('MOTION/1, JOINT=%d, TRANSLATION, FUNCTION=0' % jr)
        for k, (wc, w2, up) in enumerate(W): gm = m.mark(g, [L if k < 2 else 0, 0, 285]); m.w('MOTION/%d, I=%d, J=%d, Z, FUNCTION=-75+175*TIME' % (k + 2, wc, gm))
    else:
        # tyres. n: length of the spin axis seen from above; lateral direction l=(ux,uy)/n, forward h=(uy,-ux)/n
        v = 0
        def var(t, ic=None): nonlocal v; v += 1; m.w('VARIABLE/%d, %sFUNCTION=%s' % (v, 'IC=%.6g, ' % ic if ic is not None else '', t)); return 'VARVAL(%d)' % v
        FZ = []
        for k, (wc, w2, up) in enumerate(W):
            ax = k // 2; hz = road.replace('XW', 'DX(%d,%d)' % (wc, G)); s_ = '' if k % 2 == 0 else ''
            ux, uy = var('DX(%d,%d)/100' % (w2, wc)), var('DY(%d,%d)/100' % (w2, wc), 1)
            z0 = 285 + Fst[ax] / kt; Fz = var('MAX(0,%.6g*(%.7g+%s-DZ(%d,%d))-%.6g*VZ(%d,%d))' % (kt, z0, hz, wc, G, ct, wc, G), Fst[ax])
            FZ.append(Fz); vl = var('VX(%d,%d)*%s+VY(%d,%d)*%s' % (wc, G, ux, wc, G, uy)); vf = var('VX(%d,%d)*%s-VY(%d,%d)*%s' % (wc, G, uy, wc, G, ux), max(U, 1)); mu = var('MIN(.77,MAX(.4,.7*(1-.12*(%s/700-1))))' % Fz, .7)
            Fy = var('-%s*%s*TANH(9*ATAN(%s/MAX(500,%s))/%s)' % (mu, Fz, vl, vf, mu), 0); Fx = var('%.6g*(%.6g-VX(%d,%d)*COS(YAW(%d,%d))-VY(%d,%d)*SIN(YAW(%d,%d)))' % (M * 4 / 2 / 1000, U, bc, G, bc, G, bc, G, bc, G), 0) if ax else '0'
            fx, fy = '%s*%s+%s*%s' % (Fx, uy, Fy, ux), '%s*%s-%s*%s' % (Fy, uy, Fx, ux); m.nm += 1; m.w('MARKER/%d, PART=%d, FLOATING' % (m.nm, g))
            m.w('GFORCE/%d, I=%d, JFLOAT=%d, RM=%d, FX=%s\\FY=%s\\FZ=%s\\TX=285*(%s)\\TY=0\\TZ=0\\' % (k + 1, wc, m.nm, G, fx, fy, Fz, fy))
        yaw = 'YAW(%d,%d)' % (bc, G); ay = var('(ACCY(%d)*COS(%s)-ACCX(%d)*SIN(%s))/9806.65' % (bc, yaw, bc, yaw), 0)
        # steering: road wheel angle -> rack travel from the MATLAB steering table, 40 deg/s limit
        T = sorted(((float(r['left_steer_deg']) + float(r['right_steer_deg'])) / 2 * math.pi / 180, -float(r['rack_mm'])) for r in CS); m.w('SPLINE/1, X=%s, Y=%s' % (','.join('%.5g' % t[0] for t in T), ','.join('%.5g' % t[1] for t in T)))
        if steer == 'driver':
            La = max(2200, 320 * U / 1000 + 800); ref = m.mark(body, [c[0], 0, 285]); X, Y = 'DX(%d,%d)' % (ref, G), 'DY(%d,%d)' % (ref, G)
            xa = var('(%s+%.6g*COS(%s))/1000' % (X, La, yaw), 0); ya = var('2600*(STEP5(%s,13,0,24,1)-STEP5(%s,35,0,47,1))' % (xa, xa), 0); al = var('ATAN2(%s-%s,1000*%s-%s)-%s' % (ya, Y, xa, X, yaw), 0); dc = var('ATAN(%.6g*SIN(%s)/%.6g)+.1177*%s' % (2 * L, al, La, ay), 0)
        else: dc = var('%s' % steer, 0)
        m.w('DIFF/1, IC=0, FUNCTION=MAX(-.698,MIN(.698,(%s-DIF(1))/.077))' % dc); m.w('MOTION/1, JOINT=%d, TRANSLATION, FUNCTION=AKISPL(MAX(-.6,MIN(.6,DIF(1))),0,1,0)' % jr)
        ref = m.mark(body, [c[0], 0, 285]); m.req('DX(%d,%d)' % (ref, G), 'DY(%d,%d)' % (ref, G), yaw, ay, 'WZ(%d,%d)' % (bc, G), 'DIF(1)')
        top, rl = m.mark(body, [cs[0], cs[1] + 100, cs[2]]), 0; m.req('ASIN(DZ(%d,%d)/100)*RTOD' % (top, bc), 'VM(%d,%d)' % (bc, G), 'ACCZ(%d)/9806.65' % bc, 'DZ(%d,%d)' % (bc, G))
        m.req(*['DM(%d,%d)' % q for q in SH]); m.req(*FZ)
        top2 = [m.mark(up, [0, 0, 0]) for _, _, up in W]
    m.req(*['DZ(%d,%d)' % (w[0], G) for w in W]); m.req(*['DX(%d,%d)/100' % (w[1], w[0]) for w in W]); m.req(*['DZ(%d,%d)/100' % (w[1], w[0]) for w in W]); m.req(*['DM(%d,%d)' % q for q in SH])
    m.o += ['ACCGRAV/KGRAV=-9806.65', 'OUTPUT/REQSAVE', 'RESULTS/FORMATTED, XRF', 'INTEGRATOR/GSTIFF, SI2, ERROR=1E-3, HMAX=2E-3', 'END']; return m
def main(out):
    os.makedirs(out, exist_ok=True); C = {'sweep': (dict(fixed=True), 'SIMULATE/KINEMATICS, END=1.0, STEPS=35')}
    C['bump_30'] = (dict(U=30000 / 3.6, road='100*.5*(1-COS(2*PI*(MIN(MAX(XW-12000,0),500))/500))', steer='0'), 'SIMULATE/DYNAMICS, END=3.2, STEPS=1600')
    for u in (10, 20, 30): C['steer_%d' % u] = (dict(U=u / .0036, steer='3*DTOR*STEP(TIME,.5,0,.7,1)'), 'SIMULATE/DYNAMICS, END=5.0, STEPS=500')
    for u in range(20, 31): C['lane_%d' % u] = (dict(U=u / .0036, steer='driver'), 'SIMULATE/DYNAMICS, END=%.2f, STEPS=800' % (70 / (u / 3.6)))
    for n, (k, cmd) in C.items():
        open(os.path.join(out, n + '.adm'), 'w', newline='\n').write('\n'.join(car('Buggy ' + n, **k).o) + '\n'); open(os.path.join(out, n + '.acf'), 'w', newline='\n').write('%s\n%s\n%s\nSTOP\n' % (n, n, cmd))
    print(len(C), 'models in', out)
if __name__ == '__main__': main(sys.argv[1])
