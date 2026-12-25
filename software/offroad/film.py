"""Film of one run: the buggy from behind, what its camera sees, and the ground map with the chosen path.

film.py mesh <folder of OBJ files> <buggy.npz>                                    CAD model, made light enough to draw quickly
film.py run <trail.onnx> <plant library> <buggy.npz> <scene> <seed> <out.mp4> <ffmpeg> [first s] [last s]
"""
import math, os, re, subprocess, sys
import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); COL = {}


def paint():
    """The same colours as the still pictures."""
    s = open(os.path.join(HERE, '..', '..', 'media', 'source', 'render.py'), encoding='utf8').read(); c = {k: np.array(eval(v)) for k, v in re.findall(r"mat\('(\w+)',(\([^)]*\))", s)}; return c, re.findall(r"\('(\w+)','(\w+)'\)", s[s.index('R=['):s.index('O={}')])


def mesh(folder, out):
    col, rule = paint(); parts = {k: [] for k in ('body', 'FL', 'FR', 'RL', 'RR')}
    for f in sorted(os.listdir(folder)):
        n = f[:-4]
        if not f.endswith('.obj') or n.startswith('Wiring'): continue
        V, F = [], []
        for l in open(os.path.join(folder, f)):
            if l.startswith('v '): V.append(l.split()[1:4])
            elif l.startswith('f '): q = [int(a.split('/')[0]) - 1 for a in l.split()[1:]]; F += [(q[0], q[i], q[i + 1]) for i in range(1, len(q) - 1)]
        V, F = np.array(V, float), np.array(F); size = np.ptp(V, 0).max()
        if size < .02: continue
        cell = .012 if n.startswith(('Tyre', 'Rim')) else .006; key = np.round(V / cell).astype(np.int64); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); m = np.zeros((len(first), 3)); np.add.at(m, inv, V); m /= np.bincount(inv)[:, None]
        F = inv[F]; F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
        if not len(F): continue
        T = m[F]; g = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); L = np.linalg.norm(g, axis=1); q = L > 1e-10; T, g, L, F = T[q], g[q], L[q], F[q]; vn = np.zeros_like(m); [np.add.at(vn, F[:, k], g) for k in range(3)]; vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-12
        g = g / L[:, None]; N = np.stack([vn[F[:, k]] for k in range(3)], 1); N = np.where((N * g[:, None]).sum(2, keepdims=True) > .75, N, g[:, None]); k = next((b for a, b in rule if n.startswith(a)), 'frame'); c = np.array(col[k]) ** (1 / 2.2) * (.9 if k in ('alu', 'steel', 'disc') else 1)
        w = next((n[-3] + n[-1] for a in ('Tyre', 'Rim') if n.startswith(a)), 'body'); o = np.concatenate([T, N, np.broadcast_to(c, T.shape)], 2).reshape(-1, 9); parts[w].append(o)
    parts = {k: np.concatenate(v).astype('f4') for k, v in parts.items()}; print({k: len(v) // 3 for k, v in parts.items()}, 'triangles'); np.savez(out, **parts)


def buggy(R, file):
    from world import COMMON
    R.cp = R.c.program(vertex_shader="#version 330\nin vec3 p; in vec3 n; in vec3 c; uniform mat4 vp,M; out vec3 w; out vec3 nn; out vec3 cc; void main(){vec4 q=M*vec4(p,1);w=q.xyz;nn=mat3(M)*n;cc=c;gl_Position=vp*q;}",
        fragment_shader="#version 330\n" + COMMON + "in vec3 w; in vec3 nn; in vec3 cc; out vec4 o; void main(){vec3 n=normalize(gl_FrontFacing?nn:-nn),v=normalize(eye-w); float s=pow(max(dot(n,normalize(sun+v)),0.),40.)*shade(w); vec3 c=cc*cc; float f=pow(1.-max(dot(n,v),0.),4.); o=vec4(finish(sqrt(c+.012),n,w)*.95+sunCol*s*.35+skyCol*f*.22,1);}")
    R.cs = R.c.program(vertex_shader="#version 330\nin vec3 p; uniform mat4 vp,M; void main(){gl_Position=vp*M*vec4(p,1);}", fragment_shader="#version 330\nvoid main(){}"); R.more, R.more_shadow = [R.cp], [R.cs]
    class Part:
        def __init__(s, a): b = R.c.buffer(a.tobytes()); s.v, s.s, s.M = R.c.vertex_array(R.cp, [(b, '3f 3f 3f', 'p', 'n', 'c')]), R.c.vertex_array(R.cs, [(b, '3f 24x', 'p')]), np.eye(4)
        def draw(s, v, p): p['M'].write(s.M.T.astype('f4').tobytes()); v.render()
    class Call:
        def __init__(s, p, v, prog): s.p, s.v, s.g = p, v, prog
        def render(s, instances=1): s.p.draw(s.v, s.g)
    P = {k: Part(v) for k, v in np.load(file).items()}; return P, [(Call(p, p.v, R.cp), Call(p, p.s, R.cs), 1) for p in P.values()]


def pose(P, base, M, steer, roll):
    A = np.eye(4); A[:3, :3] = M; A[:3, 3] = base; P['body'].M = A
    for k, c in dict(FL=(1.4478, .6413), FR=(1.4478, -.6413), RL=(0, .6159), RR=(0, -.6159)).items():
        B, s, t = np.eye(4), steer if k[0] == 'F' else 0, roll; Z = np.array([[math.cos(s), -math.sin(s), 0], [math.sin(s), math.cos(s), 0], [0, 0, 1]]); Y = np.array([[math.cos(t), 0, math.sin(t)], [0, 1, 0], [-math.sin(t), 0, math.cos(t)]]); q = np.array([*c, .2852]); B[:3, :3] = Z @ Y; B[:3, 3] = q - B[:3, :3] @ q; P[k].M = A @ B


INK, CREAM, PLUM = (22, 24, 28), (224, 236, 243), (52, 38, 88)


def run_film(onnx, lib, npz, scene, seed, out, ff, t0=0., t1=99.):
    from world import Renderer, rot
    from drive import Y1, RES
    import simulate as S
    from PIL import Image, ImageDraw, ImageFont
    font = lambda z, b=False: ImageFont.truetype('C:/Windows/Fonts/' + ('segoeuib.ttf' if b else 'segoeui.ttf'), z); fb, fs, fn = font(30, True), font(17), font(17, True); K = []
    def keep(W, car, drv, L, i):
        a = cv2.resize(L, (400, 240), interpolation=cv2.INTER_AREA); e = drv.eyes
        if hasattr(e, 'track_img'):
            for m, c in ((e.track_img, (210, 190, 120)), (e.thing_img, (60, 130, 245)), (e.body_img, (70, 40, 230))): q = (cv2.resize(m, (400, 240)) > .5)[:, :, None]; a = np.where(q, a * .55 + np.array(c) * .45, a).astype(np.uint8)
        g = drv.track[:140, 20:160, None]; b = (np.array(INK) * (1 - g) + np.array([150, 185, 205]) * g).astype(np.uint8); b[drv.solid[:140, 20:160] > .5] = (60, 130, 245); b = cv2.resize(b, (240, 240), interpolation=cv2.INTER_LINEAR)
        if drv.path is not None: p = np.stack([(Y1 - 2 - drv.plan.y[drv.path]) / 14 * 240, drv.plan.x[drv.path] / 14 * 240], 1); cv2.polylines(b, [np.round(p * 8).astype(np.int32)], False, (250, 250, 250), 3, cv2.LINE_AA, 3)
        b = b[::-1].copy(); cv2.rectangle(b, (107, 210), (133, 240), PLUM, -1); w = W.person(0); K.append(dict(i, base=i['base'].copy(), a=a, b=b, v=car.v, col=car.col, phi=car.phi, mode=car.mode, why=i['cmd']['why'] or ('person' if drv.hold > 0 or any(-.5 < p[0] < 10 for p in drv.people) else ''), walk=dict(W.walker) if W.walker else None))
    R = Renderer(); q = S.run(R, onnx, lib, seed, scene, keep); print(q); W = R.W; P, parts = buggy(R, npz); R.load(W); spin = 0; cam = None; w, h = 1280, 720
    p = subprocess.Popen([ff, '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{w}x{h}', '-r', '30', '-i', '-', '-c:v', 'libx264', '-crf', '26', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    if t0 < 0:                                                      # pick the interesting part: passing the rock, or the stop
        at = getattr(W, 'event_at', None); e = next((k['t'] for k in K if at and k['s'] > at - 1), None) if q['result'] == 'finished' else next((k['t'] for k in K if k['v'] < .05 and k['t'] > 4), K[-1]['t']); e = 14. if e is None else e; t0, t1 = max(0, e + t0), e + t1
    for n in range(int(t0 * 30), int(min(t1, K[-1]['t'] + 1.) * 30)):
        f = min(n / 3, len(K) - 1.001); i = int(f); u = f - i; A, B = K[i], K[i + 1]; base = A['base'] * (1 - u) + B['base'] * u; M = A['M'] * (1 - u) + B['M'] * u; x = M[:, 0] / np.linalg.norm(M[:, 0]); z = np.cross(x, M[:, 1]); z /= np.linalg.norm(z); M = np.stack([x, np.cross(z, x), z], 1); v = A['v'] * (1 - u) + B['v'] * u
        spin += v / 30 / .285 if n / 3 < len(K) - 1 else 0; pose(P, base, M, math.radians((A['col'] * (1 - u) + B['col'] * u) / 4.06), spin)
        if A['walk']: W.walker = dict(A['walk'], t=A['walk'].get('t', 0.) + (u * .1 if A['walk'].get('t', 0.) > 0 and B['walk'].get('t', 0.) > A['walk'].get('t', 0.) else 0))
        yaw = math.atan2(x[1], x[0]); cam = yaw if cam is None else cam + .06 * math.atan2(math.sin(yaw - cam), math.cos(yaw - cam)); d = np.array([math.cos(cam + .16), math.sin(cam + .16), 0]); eye = base - d * 4.6 + np.array([0, 0, 2.5]); eye[2] = max(eye[2], W.height(eye[0], eye[1]) + 1.2); t = base + np.array([math.cos(cam), math.sin(cam), 0]) * 1.9 + np.array([0, 0, .75]); fw = t - eye; fw /= np.linalg.norm(fw); l = np.cross([0, 0, 1.], fw); l /= np.linalg.norm(l)
        im = R.draw(eye, np.stack([fw, l, np.cross(fw, l)], 1), 820, w, h, extra=parts).copy()
        for pic, x0 in ((A['a'], 24), (A['b'], 1016)): hh, ww = pic.shape[:2]; im[h - 24 - hh - 3:h - 21, x0 - 3:x0 + ww + 3] = CREAM; im[h - 24 - hh:h - 24, x0:x0 + ww] = pic
        s = Image.fromarray(im[:, :, ::-1]); D = ImageDraw.Draw(s, 'RGBA'); state = {'person': 'Person near', 'object': 'Something in the way', 'no track': 'No track seen', 'camera': 'Camera failed'}.get(A['why'], 'Track is clear'); state = 'Safe stop' if A['mode'] == 5 else state
        if v < .1 and n > t0 * 30 + 60: state += ', stopped'
        D.rounded_rectangle((24, 24, 330, 104), 8, fill=(243, 236, 224, 235)); D.text((42, 30), '%d km/h' % round(v * 3.6), font=fb, fill=(28, 24, 22)); D.text((42, 70), state, font=fs, fill=(88, 38, 52))
        for tx, x0 in (('What the camera software sees', 24), ('Its map and chosen path', 1016)): D.rounded_rectangle((x0 - 3, h - 296, x0 + D.textlength(tx, font=fn) + 19, h - 267), 4, fill=(243, 236, 224, 255)); D.text((x0 + 8, h - 293), tx, font=fn, fill=(28, 24, 22))
        D.text((w - 24, 44), 'Simulation', font=fs, fill=(255, 255, 255, 235), anchor='rs'); p.stdin.write(np.array(s)[:, :, ::-1].tobytes())
    p.stdin.close(); p.wait(); return q


if __name__ == '__main__':
    if sys.argv[1] == 'mesh': mesh(sys.argv[2], sys.argv[3])
    else: cv2.setNumThreads(3); a = sys.argv; run_film(a[2], a[3], a[4], a[5], int(a[6]), a[7], a[8], *map(float, a[9:]))
