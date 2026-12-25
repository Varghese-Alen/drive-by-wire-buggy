# Software

## `perception/`: what the camera sees

| File | Does |
|---|---|
| `buggy_vision.py` | lane, objects, stereo distance, tracker and brake rule |
| `evaluate.py` | runs it on KITTI recordings and compares with the labels |
| `brake_check.py` | scores every brake decision |
| `draw_example.py` | draws the example pictures |
| `results/` | the scores |

You need Python, NumPy and OpenCV 5. The object model is YOLOX-S, a ready-trained network from [OpenCV Zoo](https://github.com/opencv/opencv_zoo) under Apache 2.0. The model and the recordings are not copied here. Download them from their owners.

## `offroad/`: driving itself on dirt, in simulation

| File | Does |
|---|---|
| `drive.py` | the driving software: sees the track, plans a path, picks a speed |
| `trail_net.py`, `trail.onnx` | the small network, and how it learns |
| `world.py` | makes the tracks and draws the camera pictures |
| `plant.cpp` | the car model around the real safety core |
| `simulate.py` | runs the tests and scores them |
| `film.py`, `real_photos.py` | makes the film, tries real photos |
| `results.csv` | all 98 final runs |

You need Python with NumPy, SciPy, OpenCV and ModernGL, plus a C++ compiler. PyTorch is only for teaching the network again.

## `controller/`: what keeps it safe

| File | Does |
|---|---|
| `safety_core.h` | modes, limits and fault checks, with no hardware calls |
| `test_core.cpp` | runs the core with a model of the car and switches in faults |
| `controller.ino`, `pins.h` | the program around it for a Teensy 4.1. **Not compiled for or run on a board yet** |

Test it on a PC: `c++ -std=c++17 test_core.cpp -o test_core`, then run `test_core`.

Do not connect this to a car before bench tests with the wheels off the ground.
