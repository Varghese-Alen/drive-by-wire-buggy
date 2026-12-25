"""Dirt track worlds and the camera that looks at them.

Each seed gives a different track, ground, light and weather. x and y are along the ground, z is up, in metres.
The driving software never sees anything in this file except the two camera pictures.
"""
import math
import numpy as np
import moderngl
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial import cKDTree

SIZE, DH, DD = 200.0, 0.5, 0.2             # world size, height grid and distance grid spacing

COMMON = """
float h1(vec2 p){p=fract(p*vec2(.1031,.1030));p+=dot(p,p.yx+33.33);return fract((p.x+p.y)*p.x*7.13+p.y);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h1(i),h1(i+vec2(1,0)),f.x),mix(h1(i+vec2(0,1)),h1(i+vec2(1,1)),f.x),f.y);}
float oct(vec2 p,float fq,float px){return (vn(p*fq+fq*.37)-.5)*clamp(1.2-px*fq*1.6,0.,1.);}   // fades before it gets finer than a pixel
uniform vec3 sun,sunCol,skyCol,fogCol,eye; uniform float fog; uniform mat4 shM; uniform sampler2DShadow shT; uniform int label;
float shade(vec3 w){vec4 q=shM*vec4(w,1);vec3 s=q.xyz*.5+.5;if(any(lessThan(s,vec3(0)))||any(greaterThan(s,vec3(1))))return 1.;float a=0.;
 for(int i=0;i<4;i++)a+=texture(shT,vec3(s.xy+(vec2(i&1,i>>1)-.5)/1500.,s.z-.0012));return a*.25;}
vec3 finish(vec3 c,vec3 n,vec3 w){float l=max(dot(n,sun),0.)*shade(w);c*=sunCol*l+skyCol*(.55+.45*n.z);float d=length(w-eye);return mix(fogCol,c,exp(-d*fog));}
"""
GROUND_V = "#version 330\nin vec3 p; in vec3 n; uniform mat4 vp; out vec3 w; out vec3 nn; void main(){w=p;nn=n;gl_Position=vp*vec4(p,1);}"
GROUND_F = "#version 330\n" + COMMON + """
in vec3 w; in vec3 nn; out vec4 o; uniform sampler2D dist; uniform float size,half_,edge,middle,ruts,wet,seed; uniform vec3 dirt,grass,grass2;
void main(){
 vec2 p=w.xy+seed; float px=length(fwidth(w.xy)); float d=texture(dist,w.xy/size+.5).r;
 float wob=(vn(p*.45)-.5)*edge*2.+(vn(p*1.9)-.5)*edge; float t=half_+wob-d;           // more than 0 is on the track
 if(label==1){o=vec4(t>0.?1./255.:0.,0,0,1);return;}
 float big=vn(p*.13)*.6+vn(p*.5)*.4, fine=oct(p,3.,px)+oct(p,8.,px)*.9+oct(p,21.,px)*.9+oct(p,55.,px)*.8+oct(p,120.,px)*.6;
 vec3 g=mix(grass,grass2,smoothstep(.3,.75,big+fine*.35))*(1.+fine*.75);
 float rut=exp(-pow((abs(d)-.62)/.24,2.)); vec3 s=dirt*(1.+fine*.55+(big-.5)*.35)*(1.-rut*ruts*.38);
 float stone=step(.93-.05*edge,vn(p*9.))*clamp(1.2-px*14.,0.,1.); s=mix(s,vec3(.42,.40,.37)*(1.+fine*.5),stone*.7);
 float strip=middle*smoothstep(.42,.12,abs(d)+fine*.12)*smoothstep(.25,.6,vn(p*.8)+fine*.2); s=mix(s,g,strip);
 vec3 c=mix(g,s,smoothstep(-.10,.12,t+fine*.16)); vec3 n=normalize(nn+vec3(fine*.35,oct(p+9.,8.,px)*.35,0));
 float pud=smoothstep(.02,.07,wet-vn(p*.33+5.)*.9-vn(p*1.3)*.1)*smoothstep(-.1,.3,t); vec3 r=finish(c*(1.-.35*pud),n,w);
 vec3 v=normalize(w-eye); float fr=.12+.88*pow(1.-max(-v.z,0.),4.); r=mix(r,mix(skyCol*1.5,r*.5,.35),pud*fr);
 o=vec4(r,1);}
"""
PROP_V = """#version 330
in vec3 p; in vec3 n; in vec4 at; in vec4 col; in vec4 ex; uniform mat4 vp; out vec3 w; out vec3 nn; out vec3 cc; out float kind; out vec3 lp;
void main(){float c=cos(at.w),s=sin(at.w); vec3 q=p*ex.xyz; vec3 r=vec3(c*q.x-s*q.y,s*q.x+c*q.y,q.z); w=r+at.xyz; vec3 m=n/ex.xyz; nn=normalize(vec3(c*m.x-s*m.y,s*m.x+c*m.y,m.z)); cc=col.rgb; kind=ex.w; lp=q; gl_Position=vp*vec4(w,1);}"""
PROP_F = "#version 330\n" + COMMON + """
in vec3 w; in vec3 nn; in vec3 cc; in float kind; in vec3 lp; out vec4 o;
void main(){ if(label==1){o=vec4(kind>1.5?4./255.:kind>.5?2./255.:0.,0,0,1);return;} float px=length(fwidth(lp)); vec2 q=lp.xy+lp.z*vec2(.73,1.31);
 float f=oct(q,6.,px)+oct(q+3.,17.,px)+oct(q+7.,43.,px); vec3 n=normalize(gl_FrontFacing?nn:-nn); if(kind<.5)n=normalize(n*.3+vec3(0,0,1)); o=vec4(finish(cc*(1.+f*.8),normalize(n+f*.35),w),1);}
"""
SKY_V = "#version 330\nin vec2 q; out vec2 uv; void main(){uv=q;gl_Position=vec4(q,.99999,1);}"
SKY_F = "#version 330\n" + COMMON + """
in vec2 uv; out vec4 o; uniform mat4 ivp; uniform float cloud,seed; uniform vec3 zen;
void main(){ if(label==1){o=vec4(3./255.,0,0,1);return;} vec4 a=ivp*vec4(uv,1,1); vec3 d=normalize(a.xyz/a.w-eye); float z=max(d.z,0.);
 vec3 c=mix(fogCol,zen,pow(z,.45)); vec2 k=d.xy/(z+.12)*1.4+seed; float n=vn(k)*.5+vn(k*2.1)*.3+vn(k*4.7)*.2; c=mix(c,vec3(1.02,1.,.97)*max(max(zen.r,zen.g),zen.b)*1.25,smoothstep(1.-cloud,1.25-cloud*.6,n)*smoothstep(0.,.15,z));
 c+=sunCol*.5*pow(max(dot(d,sun),0.),350.); o=vec4(c,1);}
"""


def ico(level=2):
    t = (1 + 5 ** .5) / 2
    v = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    f = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    T = np.array(v, float)[np.array(f)]
    for _ in range(level):
        a, b, c = T[:, 0], T[:, 1], T[:, 2]; ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2
        T = np.concatenate([np.stack(q, 1) for q in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))])
    return T / np.linalg.norm(T, axis=2, keepdims=True)


def flat(T):
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    return np.concatenate([T, np.repeat(n[:, None], 3, 1)], 2).reshape(-1, 6).astype('f4')


def lumpy(rng, amount, level=2):
    T = ico(level); d = rng.normal(size=(7, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True); ph = rng.uniform(0, 6.28, 7)
    return flat(T * (1 + amount * np.sin(T @ d.T * 3.1 + ph).sum(2, keepdims=True) / 2.6))


def tube(n=12):
    a = np.linspace(0, 2 * np.pi, n + 1); c = np.c_[np.cos(a), np.sin(a)]; T = []
    for i in range(n):
        p, q = c[i], c[i + 1]; A, B, C, D = [(*p, 0), (*q, 0), (*q, 1), (*p, 1)]
        T += [(A, B, C), (A, C, D), ((0, 0, 1), D, C), ((0, 0, 0), B, A)]
    return flat(np.array(T, float))


def tuft(rng):
    T = []
    for _ in range(9):
        a, r = rng.uniform(0, 6.28), rng.uniform(0, .5); x, y = r * math.cos(a), r * math.sin(a); b = rng.uniform(0, 3.14); w = .06; l = rng.normal(0, .3, 2)
        T.append(((x - w * math.cos(b), y - w * math.sin(b), 0), (x + w * math.cos(b), y + w * math.sin(b), 0), (x + l[0], y + l[1], rng.uniform(.6, 1))))
    return flat(np.array(T, float))


def person_parts(rng):
    """A standing person as simple solids: legs, body, arms, head. (shape, offset x y z, size, colour)"""
    skin = np.array([.55, .38, .28]) * rng.uniform(.4, 1.3); top, leg = rng.uniform(.05, .7, 3), rng.uniform(.04, .35, 3)
    return [('tube', (0, .10, 0), (.075, .075, .85), leg), ('tube', (0, -.10, 0), (.075, .075, .85), leg), ('tube', (0, 0, .82), (.13, .20, .62), top),
            ('tube', (0, .25, .85), (.05, .05, .55), top), ('tube', (0, -.25, .85), (.05, .05, .55), top), ('ball', (0, 0, 1.60), (.105, .10, .135), skin)]


class World:
    """One track. hard=None keeps to the kind of light and ground used for teaching; other values go outside it."""
    def __init__(self, seed, length=150, hard=None, event=None):
        r = self.rng = np.random.default_rng(seed); self.seed, self.hard, self.event = seed, hard, event
        self.L = length; self._line(r); self._ground(r); self._look(r); self._props(r)

    def _line(self, r):
        ds = .25; n = int(self.L / ds)
        for _ in range(4000):
            k = np.interp(np.arange(n) * ds, np.arange(0, self.L + 13, 13), r.uniform(-1, 1, int(self.L // 13) + 2) * r.uniform(.05, .125)); k[:int(12 / ds)] *= .0
            k = gaussian_filter(k, 3 / ds); a = r.uniform(0, 6.28) + np.cumsum(k) * ds; p = np.c_[np.cumsum(np.cos(a)), np.cumsum(np.sin(a))] * ds
            p -= (p.max(0) + p.min(0)) / 2
            if abs(p).max() > SIZE / 2 - 22:
                continue
            q = p[::8]; D = np.linalg.norm(q[:, None] - q[None], axis=2); i = np.arange(len(q)); far = abs(i[:, None] - i[None]) * 2 > 26
            if D[far].min() > 13:
                break
        else:
            raise RuntimeError('no track found')
        self.line, self.yaw, self.k = p, a, k; self.tree = cKDTree(p); self.half = r.uniform(1.5, 2.0); self.edge = r.uniform(.05, .22)
        m = int(SIZE / DD); g = (np.arange(m) + .5) * DD - SIZE / 2; X, Y = np.meshgrid(g, g)
        d, _ = self.tree.query(np.c_[X.ravel(), Y.ravel()], distance_upper_bound=14, workers=2); self.dist = np.minimum(d, 14).reshape(m, m).astype('f4')

    def _ground(self, r):
        n = int(SIZE / DH) + 1; h = np.zeros((n, n))
        for s, a in ((36, r.uniform(.5, 2.4)), (13, r.uniform(.1, .45)), (4, r.uniform(.03, .10))):   # hills, swells, bumps
            z = gaussian_filter(r.normal(size=(n, n)), s / DH / 2, mode='wrap'); h += a * z / z.std()
        rough = gaussian_filter(r.normal(size=(n, n)), 1.2); rough /= rough.std()
        g = np.arange(n) * DH - SIZE / 2; X, Y = np.meshgrid(g, g); d = map_coordinates(self.dist, [(Y.ravel() + SIZE / 2) / DD - .5, (X.ravel() + SIZE / 2) / DD - .5], order=1, mode='nearest').reshape(n, n)
        self.h = h + rough * np.where(d < self.half, r.uniform(.006, .022), .04) + .10 * np.clip((d - self.half) / 2, 0, 1)

    def height(self, x, y):
        if np.ndim(x) == 0:
            u, v = min(max((x + SIZE / 2) / DH, 0), SIZE / DH - 1.001), min(max((y + SIZE / 2) / DH, 0), SIZE / DH - 1.001); i, j = int(u), int(v); a, b = u - i, v - j; h = self.h
            return float((1 - b) * ((1 - a) * h[j, i] + a * h[j, i + 1]) + b * ((1 - a) * h[j + 1, i] + a * h[j + 1, i + 1]))
        return map_coordinates(self.h, [(np.asarray(y, float) + SIZE / 2) / DH, (np.asarray(x, float) + SIZE / 2) / DH], order=1, mode='nearest')

    def _look(self, r):
        u = r.uniform; c = lambda *v: np.array(v)
        self.dirt = [c(.50, .37, .24), c(.44, .27, .17), c(.30, .22, .15), c(.46, .42, .36), c(.58, .47, .33)][r.integers(5)] * u(.75, 1.15, 3) * u(.8, 1.1)
        gr = [c(.17, .27, .08), c(.26, .30, .11), c(.40, .35, .17), c(.13, .21, .07)]; i, j = r.integers(4, size=2); self.grass, self.grass2 = gr[i] * u(.75, 1.2, 3), gr[j] * u(.75, 1.2, 3)
        self.middle, self.ruts, self.wet = max(0, u(-.6, 1)), u(0, 1), max(0, u(-.7, .5)); el, az = math.radians(u(22, 70)), u(0, 6.28); self.cloud = u(.15, .75); dull = u(.25, 1)
        self.sunCol = c(1.5, 1.38, 1.2) * dull; self.skyCol = c(.42, .48, .56) * u(.8, 1.2); self.zen = c(.25, .42, .72) * u(.7, 1.1) + (1 - dull) * .25; self.fogCol = c(.72, .76, .80) * u(.85, 1.1); self.fog = u(.001, .012); self.gain = u(.8, 1.2); self.noise = u(1, 5)
        h = self.hard
        if h == 'low sun': el = math.radians(9); az = self.yaw[len(self.yaw) // 2]; self.sunCol = c(1.9, 1.25, .7); self.skyCol = c(.34, .36, .46); self.fogCol = c(.95, .76, .55)
        if h == 'dust': self.fog = .075; self.fogCol = c(.66, .55, .42); self.sunCol *= .6
        if h == 'dusk': self.sunCol = c(.10, .08, .09); self.skyCol = c(.13, .15, .21); self.zen = c(.10, .13, .22); self.fogCol = c(.20, .20, .25); self.noise = 9; self.gain = 1.6
        if h == 'faint track': self.dirt = self.grass * .8 + c(.06, .04, .02); self.middle = 1.
        self.sun = c(math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)); self.off = u(0, 60, 2)

    def _props(self, r):
        L = {k: [] for k in ('tuft', 'bush', 'rock', 'tube', 'ball')}
        def free(n, lo, hi=1e9):
            p = r.uniform(-SIZE / 2 + 3, SIZE / 2 - 3, (n, 2)); d, _ = self.tree.query(p); return p[(d > self.half + lo) & (d < self.half + hi)]
        def add(kind, p, z, yaw, col, size, solid=1): L[kind].append((p[0], p[1], z, yaw, *col, 0, *size, solid))
        for p in free(26000, .35, 16):
            s = r.uniform(.10, .30); add('tuft', p, self.height(*p) - .02, r.uniform(0, 6.28), (self.grass if r.random() < .6 else self.grass2) * r.uniform(.8, 1.7), (s * 1.5, s * 1.5, s), 0)
        for p in free(int(r.uniform(300, 1700)), 1.3, 30):
            s = r.uniform(.35, 1.3); add('bush', p, self.height(*p) + s * .35, r.uniform(0, 6.28), self.grass * r.uniform(.5, 1.1, 3), (s, s * r.uniform(.7, 1.2), s * r.uniform(.6, 1)))
        for p in free(int(r.uniform(60, 520)), 2.2):
            z, H, R = self.height(*p), r.uniform(1.8, 4), r.uniform(1, 2.2); add('tube', p, z - .2, 0, (.23, .17, .12), (.09 * R, .09 * R, H + .6)); g = self.grass * r.uniform(.45, 1.0, 3)
            for _ in range(4): add('bush', p + r.normal(0, .45 * R, 2), z + H + r.uniform(0, 1.2) * R, r.uniform(0, 6.28), g * r.uniform(.8, 1.2), np.full(3, R) * r.uniform(.6, 1))
        for p in free(int(r.uniform(50, 500)), .5, 25):
            s = r.uniform(.12, .5); add('rock', p, self.height(*p) + s * .2, r.uniform(0, 6.28), np.array([.42, .40, .37]) * r.uniform(.6, 1.2), (s, s * r.uniform(.6, 1), s * r.uniform(.5, .9)))
        self.crowd = []
        if self.event == 'any':                                     # people standing about, only in the worlds used for learning
            for _ in range(r.integers(0, 14)): i = r.integers(60, len(self.line) - 20); q = self.line[i] + r.normal(0, 2.2, 2); self.crowd.append((q[0], q[1], r.uniform(0, 6.28), person_parts(r)))
        self.solids = []; self.walker = None; e = self.event                    # things on the track: (x, y, radius)
        if e == 'any': e = [None, 'log', 'rock', 'person'][r.integers(4)]
        if e:
            i = int(r.uniform(.35, .7) * len(self.line)); p, a = self.line[i], self.yaw[i]; left = np.array([-math.sin(a), math.cos(a)]); z = self.height(*p); self.event_at = i * .25
            if e == 'log':
                R, w = r.uniform(.19, .30), self.half + r.uniform(.2, .9); T = tube(); P = T[:, :3].copy(); self.logmesh = np.c_[P[:, 2] * 2 - 1, P[:, 0], P[:, 1], T[:, 5], T[:, 3], T[:, 4]].astype('f4')
                b = a + math.pi / 2 + r.normal(0, .15); L['log'] = [(p[0], p[1], z + R * .85, b, .27, .20, .14, 0, w, R, R, 1)]
                self.solids += [(p[0] + t * math.cos(b), p[1] + t * math.sin(b), R) for t in np.arange(-w, w + .1, .2)]
            if e == 'rock':
                s = r.uniform(.35, .6); q = p + left * r.choice([-1, 1]) * (self.half - s * r.uniform(.2, .9)); add('rock', q, self.height(*q) + s * .3, r.uniform(0, 6.28), np.array([.42, .40, .37]) * r.uniform(.6, 1.2), (s, s * .9, s * .9)); self.solids.append((q[0], q[1], s * .95))
            if e == 'person':
                self.walker = dict(p=p, left=left * r.choice([-1, 1]), yaw=a, start=self.half + 1.6, speed=r.uniform(.7, 1.4), when=r.uniform(7.5, 11), parts=person_parts(r), stop=r.uniform(-.5, .5))
        self.inst = {k: np.array(v, 'f4') for k, v in L.items() if len(v)}
        self.meshes = dict(tuft=tuft(r), bush=lumpy(r, .22), rock=lumpy(r, .16), tube=tube(), ball=flat(ico(2)))
        if 'log' in self.inst: self.meshes['log'] = self.logmesh

    def person(self, gap):
        """Where the person is. They start to cross when the buggy is `when` metres away, and stop on the track."""
        w = self.walker
        if not w: return None
        w['t'] = w.get('t', 0.); off = max(w['start'] - w['speed'] * w['t'], w['stop']); return w['p'] + w['left'] * off

    def walk(self, gap, dt, halt=False):
        if halt: return                                             # people do not walk into a buggy that stands still
        if self.walker and gap < self.walker['when'] or self.walker and self.walker.get('t', 0) > 0: self.walker['t'] = self.walker.get('t', 0) + dt

    def progress(self, x, y):
        d, i = self.tree.query((x, y)); i = min(int(i), len(self.line) - 1); a = self.yaw[i]; q = np.array([x, y]) - self.line[i]
        return i * .25, float(-math.sin(a) * q[0] + math.cos(a) * q[1]), a


def look(pos, R):
    """R columns are forward, left, up."""
    f, l, u = R.T; M = np.eye(4); M[:3, :3] = np.stack([-l, u, -f]); M[:3, 3] = -M[:3, :3] @ pos; return M


def lens(f, w, h, n=.1, far=320.):
    return np.array([[2 * f / w, 0, 0, 0], [0, 2 * f / h, 0, 0], [0, 0, -(far + n) / (far - n), -2 * far * n / (far - n)], [0, 0, -1, 0]])


def rot(yaw, pitch, roll):
    """Pitch is nose down positive, roll is left side up positive."""
    cy, sy, cp, sp, cr, sr = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch), math.cos(roll), math.sin(roll)
    return np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]]) @ np.array([[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]]) @ np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]])


class Renderer:
    def __init__(self, w=640, h=384):
        c = self.c = moderngl.create_context(standalone=True); self.w, self.h = w, h
        self.ground, self.prop, self.sky = c.program(vertex_shader=GROUND_V, fragment_shader=GROUND_F), c.program(vertex_shader=PROP_V, fragment_shader=PROP_F), c.program(vertex_shader=SKY_V, fragment_shader=SKY_F)
        self.sg = c.program(vertex_shader="#version 330\nin vec3 p; uniform mat4 vp; void main(){gl_Position=vp*vec4(p,1);}", fragment_shader="#version 330\nvoid main(){}")
        self.sp = c.program(vertex_shader=PROP_V.replace('out vec3 w; out vec3 nn; out vec3 cc; out float kind; out vec3 lp;', '').replace('w=r+at.xyz;', 'vec3 w=r+at.xyz;').replace('vec3 m=n/ex.xyz; nn=normalize(vec3(c*m.x-s*m.y,s*m.x+c*m.y,m.z)); cc=col.rgb; kind=ex.w; lp=q;', ''), fragment_shader="#version 330\nvoid main(){}")
        self.shT = c.depth_texture((2048, 2048)); self.shT.compare_func = '<='; self.shF = c.framebuffer(depth_attachment=self.shT)
        self.targets = {}; self.qb = c.buffer(np.array([-1, -1, 3, -1, -1, 3], 'f4')); self.sv = c.vertex_array(self.sky, [(self.qb, '2f', 'q')]); self.held = []; self.more = []; self.more_shadow = []
        c.enable(moderngl.DEPTH_TEST)

    def target(self, w, h):
        if (w, h) not in self.targets:
            c = self.c; self.targets[w, h] = (c.framebuffer(c.renderbuffer((w, h), 3, samples=4), c.depth_renderbuffer((w, h), samples=4)), c.framebuffer(c.renderbuffer((w, h), 3), c.depth_renderbuffer((w, h))))
        return self.targets[w, h]

    def load(self, W):
        for o in self.held: o.release()
        self.W, c = W, self.c; n = W.h.shape[0]; g = np.arange(n) * DH - SIZE / 2; X, Y = np.meshgrid(g, g); gy, gx = np.gradient(W.h, DH); N = np.stack([-gx, -gy, np.ones_like(gx)], 2); N /= np.linalg.norm(N, axis=2, keepdims=True)
        vb = c.buffer(np.concatenate([np.stack([X, Y, W.h], 2), N], 2).astype('f4').tobytes()); i = (np.arange(n - 1)[:, None] * n + np.arange(n - 1)[None]).ravel(); ib = c.buffer(np.stack([i, i + 1, i + n + 1, i, i + n + 1, i + n], 1).astype('i4').tobytes())
        self.gv = c.vertex_array(self.ground, [(vb, '3f 3f', 'p', 'n')], ib); self.gs = c.vertex_array(self.sg, [(vb, '3f 12x', 'p')], ib); self.dt = c.texture(W.dist.shape[::-1], 1, W.dist.tobytes(), dtype='f4'); self.dt.repeat_x = self.dt.repeat_y = False
        self.held = [vb, ib, self.gv, self.gs, self.dt]; self.pv, self.ps, self.mesh = {}, {}, {}
        for k, m in W.meshes.items():
            self.mesh[k] = c.buffer(m.tobytes()); self.held.append(self.mesh[k])
            if k in W.inst: self.pv[k] = self._inst(self.mesh[k], W.inst[k])
        self.others = []
        for px, py, pa, parts in W.crowd:
            k, m = math.cos(pa), math.sin(pa); z = W.height(px, py); self.others += [self._inst(self.mesh[s], np.array([[px + k * o[0] - m * o[1], py + m * o[0] + k * o[1], z + o[2], pa, *col, 0, *q, 2]], 'f4')) for s, o, q, col in parts]
        self.person = [(self.mesh[s], o, z, col) for s, o, z, col in (W.walker['parts'] if W.walker else [])]
        for pr in (self.ground, self.prop, self.sky, *self.more):
            for k, v in dict(sun=W.sun, sunCol=W.sunCol, skyCol=W.skyCol, fogCol=W.fogCol, zen=W.zen, fog=W.fog, cloud=W.cloud, seed=float(W.off[0]), size=SIZE, half_=W.half, edge=W.edge, middle=W.middle, ruts=W.ruts, wet=W.wet, dirt=W.dirt, grass=W.grass, grass2=W.grass2).items():
                if k in pr: pr[k].value = tuple(map(float, v)) if np.ndim(v) else float(v)

    def _inst(self, mesh, a):
        b = self.c.buffer(a.astype('f4').tobytes()); f = [(mesh, '3f 3f', 'p', 'n'), (b, '4f 4f 4f/i', 'at', 'col', 'ex')]; v = self.c.vertex_array(self.prop, f)
        s = self.c.vertex_array(self.sp, [(mesh, '3f 12x', 'p'), (b, '4f 16x 4f/i', 'at', 'ex')]); self.held += [b, v, s]; return v, s, len(a)

    def _walker(self, gap):
        q = self.W.person(gap)
        if q is None: return self.others
        z = float(self.W.height(*q)); a = math.atan2(-self.W.walker['left'][1], -self.W.walker['left'][0]); out = []
        for m, o, s, col in self.person:
            c, k = math.cos(a), math.sin(a); out.append(self._inst(m, np.array([[q[0] + c * o[0] - k * o[1], q[1] + k * o[0] + c * o[1], z + o[2], a, *col, 0, *s, 2]], 'f4')))
        return out + self.others

    def shadows(self, centre, extra=()):
        s = self.W.sun; f = -s; l = np.cross([0, 0, 1.], f); l /= np.linalg.norm(l); u = np.cross(f, l); R = np.stack([f, l, u], 1); V = look(np.asarray(centre) + s * 80, R); r = 32.
        P = np.diag([1 / r, 1 / r, -2 / 160., 1.]); P[2, 3] = -1.; self.shM = P @ V; self.shF.use(); self.shF.clear(depth=1.); self.sg['vp'].write(self.shM.T.astype('f4').tobytes()); self.sp['vp'].write(self.shM.T.astype('f4').tobytes()); self.gs.render()
        for q in self.more_shadow: q['vp'].write(self.shM.T.astype('f4').tobytes())
        for k, (v, sh, n) in self.pv.items():
            if k != 'tuft': sh.render(instances=n)
        for v, sh, n in extra: sh.render(instances=n)

    def draw(self, pos, R, f, w=None, h=None, label=False, gap=1e9, new_shadow=True, extra=()):
        """Picture as h x w x 3 (blue, green, red), or class numbers: 0 ground, 1 track, 2 object, 3 sky, 4 person."""
        w, h = w or self.w, h or self.h; ms, one = self.target(w, h); extra = list(extra) + self._walker(gap)
        if new_shadow: self.shadows(pos + R[:, 0] * 14 * np.array([1, 1, 0]), extra)
        fb = one if label else ms; fb.use(); fb.clear(depth=1.); vp = lens(f, w, h) @ look(pos, R); b = vp.T.astype('f4').tobytes(); self.shT.use(1); self.dt.use(0)
        for p in (self.ground, self.prop, self.sky, *self.more):
            for k, v in (('shT', 1), ('dist', 0), ('label', int(label)), ('eye', tuple(map(float, pos)))):
                if k in p: p[k].value = v
            if 'vp' in p: p['vp'].write(b)
            if 'shM' in p: p['shM'].write(self.shM.T.astype('f4').tobytes())
        if 'ivp' in self.sky: self.sky['ivp'].write(np.linalg.inv(vp).T.astype('f4').tobytes())
        self.gv.render()
        for k, (v, s, n) in self.pv.items(): v.render(instances=n)
        for v, s, n in extra: v.render(instances=n)
        self.sv.render()
        if not label: self.c.copy_framebuffer(one, ms)
        a = np.frombuffer(one.read(components=3), np.uint8).reshape(h, w, 3)[::-1, :, ::-1]
        return a
