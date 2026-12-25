"""Tries the network on real off-road photos with hand-made answers (RELLIS-3D). real_photos.py <trail.onnx> <folder> <out.webp>"""
import glob, os, sys
import cv2
import numpy as np
net = cv2.dnn.readNet(sys.argv[1]); out = []
for f in sorted(glob.glob(sys.argv[2] + '/**/pylon_camera_node/*.jpg', recursive=True)):
    im = cv2.imread(f)[24:1176]; a = cv2.imread(f.replace('pylon_camera_node', 'pylon_camera_node_label_id').replace('.jpg', '.png'))[24:1176, :, 0]; s = cv2.resize(im, (320, 192), interpolation=cv2.INTER_AREA); a = cv2.resize(a, (320, 192), interpolation=cv2.INTER_NEAREST)
    net.setInput(cv2.dnn.blobFromImage(s, 1 / 255.)); y = cv2.resize(net.forward()[0].argmax(0).astype(np.uint8), (320, 192), interpolation=cv2.INTER_NEAREST)
    sky, solid, dirt, wet, grass = a == 7, np.isin(a, (4, 19, 5, 9, 12, 18)), np.isin(a, (1, 33)), np.isin(a, (6, 31)), a == 3; r = lambda p, q: '%3.0f%%' % (100 * (p & q).sum() / max(1, q.sum())) if q.sum() > 40 else 'none'
    print(os.path.basename(f), 'sky found', r(y == 3, sky), '| bushes and trees found as solid', r((y == 2) | (y == 4), solid), '| dirt called track', r(y == 1, dirt), '| puddle called track', r(y == 1, wet), '| grass called track', r(y == 1, grass), '| person seen', int((y == 4).sum()), 'pixels')
    v = s.copy(); 
    for k, c in ((1, (210, 190, 120)), (2, (60, 130, 245)), (4, (70, 40, 230))): v[y == k] = (v[y == k] * .5 + np.array(c) * .5).astype(np.uint8)
    out.append(np.vstack([s, v]))
cv2.imwrite(sys.argv[3], np.hstack(out), [cv2.IMWRITE_WEBP_QUALITY, 85])
