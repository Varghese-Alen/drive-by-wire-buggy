// The buggy for the off-road simulation: the real safety core plus a four-wheel model of the car, stepped every 1 ms.
// The four-wheel model is the one in 08-simulation/maneuvers.m, with speed, slope and low-speed driving added.
// Build a library for Python:  c++ -std=c++17 -O2 -shared plant.cpp -o plant.dll
#include "../controller/safety_core.h"
#include <algorithm>
#ifdef _WIN32
#define API extern "C" __declspec(dllexport)
#else
#define API extern "C"
#endif
using namespace buggy;
struct Params { double m, Iz, L, b, h, tf, tr, mu, Ca, lamf, roll, ratio, Rl; };
struct Plant {
  Params P; Core core; Inputs in; Outputs o; Command c; uint8_t ctr = 0; bool pc = true;
  double x = 0, y = 0, ps = 0, v = 0, vy = 0, r = 0, ay = 0, phi = 0, col = 0, rod = 0, bar = 0, T = 0, ax = 0, ms = 0, clutchT = 0;
  void tick(double gx, double gy) {                       // gx, gy: pull of the slope along and across the car, m/s2
    const double dt = .001, g = 9.81;
    in.newCommand = false;
    if (pc && std::fmod(ms, 20) == 0) { c.counter = ++ctr; uint8_t q[8]; packCommand(c, q); in.cmd = unpackCommand(q); in.newCommand = true; }
    clutchT = o.clutch ? 15 : clutchT > 0 ? clutchT - 1 : 0;
    if (clutchT > 0) col += (o.steerDeg - col) * dt / .010; else col += -col * dt / .4;     // free steering returns slowly to the middle
    rod += (o.rodMm - rod) * dt / .012;
    bar += (core.barAtRod(float(rod)) - bar) * dt / .03;
    in.angleA = in.angleB = float(col); in.rodMm = float(rod); in.frontBar = float(bar); in.rearBar = float(bar * .578);
    in.contactorClosed = o.contactor; in.speedKmh = float(v * 3.6); o = core.step(in);
    const double d = col / P.ratio * M_PI / 180, a = P.L - P.b, W = P.m * g;
    T += (o.throttle * std::min(45.0, 7480. / std::max(v / P.Rl * 10.24, 1.)) - T) * dt / .05;
    double FL = W * P.b / P.L / 2, RL = W * a / P.L / 2, dF = P.m * ay * g * P.h * P.lamf / P.tf, dR = P.m * ay * g * P.h * (1 - P.lamf) / P.tr;
    double Fz[4] = {FL - dF, FL + dF, RL - dR, RL + dR}; for (double& f : Fz) f = std::max(f, 0.);
    double drive = T * 9.42 / P.Rl, brakeF = 2 * 4.0 * bar / P.Rl, brakeR = 2 * 2.3 * bar / P.Rl;
    double capF = P.mu * (Fz[0] + Fz[1]), capR = P.mu * (Fz[2] + Fz[3]);
    double fxF = -std::min(brakeF, .98 * capF), fxR = std::max(-.98 * capR, std::min(.98 * capR, drive - brakeR));
    double leftF = std::sqrt(std::max(.04, 1 - std::pow(fxF / std::max(capF, 1.), 2))), leftR = std::sqrt(std::max(.04, 1 - std::pow(fxR / std::max(capR, 1.), 2)));
    double xw[4] = {a, a, -P.b, -P.b}, yw[4] = {P.tf / 2, -P.tf / 2, P.tr / 2, -P.tr / 2}, F[4];
    double u = std::max(v, 1.5);
    for (int w = 0; w < 4; w++) {
      double al = (w < 2 ? d : 0) - std::atan2(vy + xw[w] * r, u - yw[w] * r), mu = std::clamp(P.mu * (1 - .12 * (Fz[w] / 700 - 1)), .3, P.mu * 1.1);
      F[w] = mu * Fz[w] * std::tanh(P.Ca * al / mu) * (w < 2 ? leftF : leftR);
    }
    double Fy = (F[0] + F[1]) * std::cos(d) + F[2] + F[3], Mz = a * (F[0] + F[1]) * std::cos(d) + (F[0] - F[1]) * std::sin(d) * P.tf / 2 - P.b * (F[2] + F[3]);
    double push = fxF + std::max(fxR, 0.) + std::min(fxR, 0.) - (F[0] + F[1]) * std::sin(d), roll = .05 * W + .66 * v * v;
    double acc = push / P.m + gx;
    if (v > .02) acc -= roll / P.m; else if (std::fabs(drive / P.m + gx) < (brakeF + brakeR + roll) / P.m) { acc = 0; v = 0; }
    ax = acc; v = std::max(0., v + acc * dt);
    vy += (Fy / P.m - v * r + gy) * dt; r += Mz / P.Iz * dt;
    if (v < 1.5) { double k = std::min(1., dt / .03), rk = v * std::tan(d) / P.L; r += (rk - r) * k; vy += (rk * P.b - vy) * k; }   // rolls without slip when slow
    ay += (Fy / P.m / g - ay) * dt / .06; phi += (P.roll * ay - phi) * dt / .12;
    ps += r * dt; x += (v * std::cos(ps) - vy * std::sin(ps)) * dt; y += (v * std::sin(ps) + vy * std::cos(ps)) * dt; ms++;
  }
};
API void* car_new(const double* p, double x, double y, double yaw) {     // x, y is the centre of mass
  auto* q = new Plant; q->P = {p[0], p[1], p[2], p[3], p[4], p[5], p[6], p[7], p[8], p[9], p[10], p[11], p[12]}; q->x = x; q->y = y; q->ps = yaw; auto& i = q->in;
  auto run = [&](int n) { for (int k = 0; k < n; k++) q->tick(0, 0); };
  i.keyOn = i.footOnBrake = true; run(600); i.keyAuto = true; run(400); q->c.autoRequest = true; i.startButton = true; run(100); i.startButton = i.footOnBrake = false; q->ms = 0;
  return q;                                              // the same start-up steps a driver does
}
API void car_free(void* q) { delete static_cast<Plant*>(q); }
API void car_silent(void* q, int on) { static_cast<Plant*>(q)->pc = !on; }
API void car_step(void* h, int n, double columnDeg, double speedKmh, double brake, double gx, double gy, double* s) {
  auto* q = static_cast<Plant*>(h); q->c.columnDeg = float(columnDeg); q->c.speedKmh = float(speedKmh); q->c.brake = float(brake);
  for (int k = 0; k < n; k++) q->tick(gx, gy);
  double v[14] = {q->x, q->y, q->ps, q->v, q->vy, q->r, q->ay, q->phi, q->col, q->bar, double(int(q->o.mode)), double(q->o.faults), q->ax, q->o.throttle}; std::copy(v, v + 14, s);
}
