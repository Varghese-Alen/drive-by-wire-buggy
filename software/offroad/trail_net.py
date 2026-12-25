"""A small network that marks the track and solid objects in one picture. It learns only from the simulated worlds.

trail_net.py make <folder> <first seed> <how many worlds>     pictures and answers
trail_net.py train <folder> <trail.onnx> <minutes>            learn, then save for OpenCV
"""
import glob, math, os, sys, time
import cv2
import numpy as np

W, H = 320, 192


def camera_noise(img, rng, gain=1., noise=3., blur=0.):
    """What a real camera adds: exposure error, motion blur and grain."""
    a = img.astype(np.float32) * gain
    if blur > .3: a = cv2.GaussianBlur(a, (0, 0), blur)
    return np.clip(a + rng.normal(0, noise, a.shape[:2] + (1,)) + rng.normal(0, noise * .4, a.shape), 0, 255).astype(np.uint8)


def make(folder, first, n):
    from world import World, Renderer, rot
    os.makedirs(folder, exist_ok=True); R = Renderer()
    for seed in range(first, first + n):
        w = World(seed, event='any'); R.load(w); r = np.random.default_rng(seed + 10 ** 6); X, Y = [], []
        for _ in range(16):
            near = w.event and hasattr(w, 'event_at') and r.random() < .5
            i = int(np.clip((w.event_at - r.uniform(2, 14)) * 4 if near else r.uniform(4, w.L - 14) * 4, 8, len(w.line) - 9)); a = w.yaw[i]; off = r.normal(0, .7)
            if w.walker: w.walker['t'] = r.uniform(0, 3)
            p = w.line[i] + off * np.array([-math.sin(a), math.cos(a)]); pos = np.array([*p, w.height(*p) + 1.42 + r.uniform(-.1, .1)]); M = rot(a + r.normal(0, .22), math.radians(10 + r.normal(0, 3)), r.normal(0, .06))
            im = R.draw(pos, M, 380); lb = R.draw(pos, M, 380, label=True, new_shadow=False)[..., 2]
            X.append(cv2.resize(camera_noise(im, r, w.gain * r.uniform(.8, 1.2), w.noise, r.uniform(0, 1)), (W, H), interpolation=cv2.INTER_AREA)); Y.append(cv2.resize(lb, (W, H), interpolation=cv2.INTER_NEAREST))
        np.savez_compressed(f'{folder}/{seed}.npz', x=np.array(X), y=np.minimum(np.array(Y), 4))


def network():
    import torch.nn as nn, torch
    def cb(a, b, s=1, d=1): return nn.Sequential(nn.Conv2d(a, b, 3, s, d, dilation=d, bias=False), nn.BatchNorm2d(b), nn.ReLU(inplace=True))
    class Trail(nn.Module):
        def __init__(s):
            super().__init__(); s.a = cb(3, 16, 2); s.b = nn.Sequential(cb(16, 32, 2), cb(32, 32)); s.c = nn.Sequential(cb(32, 64, 2), cb(64, 64)); s.d = nn.Sequential(cb(64, 96, 2), cb(96, 96, d=2), cb(96, 96, d=4), cb(96, 96, d=2))
            s.up = nn.Upsample(scale_factor=2, mode='bilinear', align_corners=False); s.c2 = cb(160, 64); s.b2 = cb(96, 32); s.a2 = cb(48, 24); s.o = nn.Conv2d(24, 5, 1)
        def forward(s, x):
            a = s.a(x); b = s.b(a); c = s.c(b); d = s.d(c); c = s.c2(torch.cat([s.up(d), c], 1)); b = s.b2(torch.cat([s.up(c), b], 1)); return s.o(s.a2(torch.cat([s.up(b), a], 1)))
    return Trail()


def score(pred, y):
    return [float(((pred == k) & (y == k)).sum() / max(1, ((pred == k) | (y == k)).sum())) for k in range(5)]


def train(folder, out, minutes):
    import torch, torch.nn.functional as F
    torch.set_num_threads(8); torch.manual_seed(1); f = sorted(glob.glob(folder + '/*.npz')); val, tr = f[::9], [q for i, q in enumerate(f) if i % 9]     # whole worlds are held back
    def load(q): z = [np.load(p) for p in q]; return torch.from_numpy(np.concatenate([a['x'] for a in z])).permute(0, 3, 1, 2), torch.from_numpy(np.concatenate([a['y'] for a in z])[:, ::2, ::2].astype(np.int64))
    (x, y), (vx, vy) = load(tr), load(val); print(len(x), 'pictures to learn from,', len(vx), 'held back', flush=True)
    m = network().to(memory_format=torch.channels_last); print(sum(p.numel() for p in m.parameters()), 'weights'); opt = torch.optim.AdamW(m.parameters(), 2e-3, weight_decay=1e-3); t0 = time.time(); T = minutes * 60; wt = torch.tensor([1., 1.3, 1.5, .5, 5.]); k = 0; tot = 0
    while time.time() - t0 < T:
        i = torch.randint(len(x), (16,)); a, b = x[i].float(), y[i]
        g = (torch.rand(16, 3, 1, 1) * .5 + .75) * (torch.rand(16, 1, 1, 1) * .8 + .6); a = ((a / 255) ** (torch.rand(16, 1, 1, 1) * .6 + .7) * 255 * g).clamp(0, 255)       # other light and colours
        q = torch.rand(16) < .5; a[q] = a[q].flip(3); b = b.clone(); b[q] = b[q].flip(2)
        for o in opt.param_groups: o['lr'] = 2e-3 * .5 * (1 + math.cos(math.pi * min(1, (time.time() - t0) / T))) + 1e-5
        l = F.cross_entropy(m((a / 255).to(memory_format=torch.channels_last)), b, wt); opt.zero_grad(); l.backward(); opt.step(); k += 1; tot += l.item()
        if k % 200 == 0: print(k, 'steps, loss %.3f, %.0f s' % (tot / 200, time.time() - t0), flush=True); tot = 0
    m.eval()
    with torch.no_grad(): p = torch.cat([m(vx[i:i + 32].float() / 255).argmax(1) for i in range(0, len(vx), 32)])
    print('held-back worlds, overlap with the right answer: ground %.3f track %.3f object %.3f sky %.3f person %.3f' % tuple(score(p, vy)), flush=True)
    torch.save(m.state_dict(), out.replace('.onnx', '.pt')); torch.onnx.export(m, torch.zeros(1, 3, H, W), out, input_names=['x'], output_names=['y'], opset_version=13, dynamo=False)
    n = cv2.dnn.readNet(out); v = vx[:1].float().numpy() / 255; n.setInput(v); print('OpenCV gives the same answer:', bool(np.abs(n.forward() - m(torch.from_numpy(v)).detach().numpy()).max() < 1e-2))


if __name__ == '__main__':
    if sys.argv[1] == 'make': make(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
    if sys.argv[1] == 'train': train(sys.argv[2], sys.argv[3], float(sys.argv[4]))
