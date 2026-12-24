"""Draws what the software sees on dataset pictures. args: data folder, output folder"""
import sys, os, glob, json, cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from buggy_vision import *
D, O = sys.argv[1:3]; os.makedirs(O, exist_ok=True); PL, BL, BK = (80, 51, 143), (224, 125, 37), (17, 18, 16)
def tag(im, t, x, y, c=BK):
    (w, h), _ = cv2.getTextSize(t, 0, .55, 1); x = int(max(0, min(im.shape[1] - w - 10, x))); y = int(max(h + 10, y)); cv2.rectangle(im, (x, y - h - 9), (x + w + 9, y), c, -1); cv2.putText(im, t, (x + 4, y - 5), 0, .55, (234, 244, 249), 1, cv2.LINE_AA)
def lane(im, lf, r):
    if not r['ok']: return im
    q = []
    for k in ('left', 'right'):
        p = [(( lf.Y - (r[k] + r['yaw'] * x + .5 * r['curvature'] * x * x)) / lf.RES, (lf.X1 - x) / lf.RES) for x in np.arange(5.2, 24, .5)]; q.append(cv2.perspectiveTransform(np.float32([p]), np.linalg.inv(lf.H))[0])
    o = im.copy(); cv2.fillPoly(o, [np.int32(np.r_[q[0], q[1][::-1]])], BL); im = cv2.addWeighted(o, .28, im, .72, 0); [cv2.polylines(im, [np.int32(c)], False, BL, 3, cv2.LINE_AA) for c in q]; return im
C = Camera(721.5377, 609.5593, 172.854, .5327, 1.65); net = ObjectFinder(D + '/model/yolox.onnx'); st = Stereo(C); lf = LaneFinder(C); trk = Tracker()
for i in range(0, 37, 4):
    p = D + '/kitti/raw/2011_09_26/2011_09_26_drive_0052_sync/image_02/data/%010d.png' % i; im = cv2.imread(p); disp = st.disparity(im, cv2.imread(p.replace('image_02', 'image_03'))); M = []
    for n, s, *b in net.run(im):
        z = st.box_distance(disp, b)
        if z and z[0] < 60: M.append((n, z[0], z[1], tuple(b)))
    T = trk.step(M, .4)
near = brake_for(T)
for x0, y0, x1, y1 in ((128, 292, 208, 322), (608, 274, 696, 312), (420, 204, 462, 228)): im[y0:y1, x0:x1] = cv2.GaussianBlur(im[y0:y1, x0:x1], (0, 0), 9)     # number plates
for t in T:
    if t.miss: continue
    c = PL if t is near else BK; b = [int(v) for v in t.box]; cv2.rectangle(im, b[:2], b[2:], c, 2); tag(im, '%s %.1f m' % (t.name, t.s[0]), b[0], b[1], c)
tag(im, 'BRAKE, %s %.1f m, closing %.1f m/s' % (near.name, near.s[0], near.s[1]) if near else 'clear', 8, 34, PL if near else BK); cv2.imwrite(O + '/objects_kitti.webp', im, [cv2.IMWRITE_WEBP_QUALITY, 88])
for n, out in (('000037', 'lane_kitti'), ('000010', 'lane_wrong_kitti')):
    im = cv2.imread(D + '/kitti/road/data_road/training/image_2/um_%s.png' % n); r = lf.find(im); im = lane(im, lf, r); tag(im, 'lane %.2f m wide, camera %.2f m from the middle' % (r['width'], abs(r['offset'])), 8, 34); cv2.imwrite(O + '/%s.webp' % out, im, [cv2.IMWRITE_WEBP_QUALITY, 88])
q = sorted(glob.glob(D + '/rellis/ex/*/pylon_camera_node/*750.jpg'))[0]; im = cv2.resize(cv2.imread(q), (1200, 750)); r = LaneFinder(Camera(875, 600, 375, .5, 1.6)).find(im); tag(im, 'no painted lane: ' + r.get('why', 'LANE') , 8, 34); [tag(im, '%s %.0f%%' % (n, 100 * s), b[0], b[1]) or cv2.rectangle(im, (int(b[0]), int(b[1])), (int(b[2]), int(b[3])), BK, 2) for n, s, *b in net.run(im)]; cv2.imwrite(O + '/offroad_rellis.webp', im, [cv2.IMWRITE_WEBP_QUALITY, 85])
