// PC tests for safety_core.h: a small model of the servos and brakes, then every fault in the wiring fault table.
#include "safety_core.h"
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <functional>
#include <string>
using namespace buggy;
static int bad = 0, n = 0;
#define CHECK(c) do { n++; if (!(c)) { bad++; printf("FAIL line %d: %s\n", __LINE__, #c); } } while (0)
static const char* NM[] = {"off", "self test", "manual", "ready", "auto", "safe stop"};

struct Rig {
  Core core; Inputs in; Outputs o; uint8_t ctr = 0; bool pc = true; Command c; int ms = 0;
  float col = 0, rod = 0, stuckBar = -1, runaway = 0, footBar = 0, clutchT = 0; bool clutchReal = false, freezeCounter = false; float bias = 0, bar = 0, lagMs = 0;
  std::function<void(Rig&)> hook;
  void run(int k) {
    for (int i = 0; i < k; i++, ms++) {
      in.newCommand = false;
      if (pc && ms % 20 == 0) { if (!freezeCounter) ctr++; c.counter = ctr; uint8_t b[8]; packCommand(c, b); in.cmd = unpackCommand(b); in.newCommand = true; }
      if (hook) hook(*this);
      clutchT = o.clutch ? 15 : clutchT > 0 ? clutchT - 1 : 0; clutchReal = clutchT > 0;    // clutch lets go 15 ms after the signal
      if (clutchReal) col += runaway != 0 ? runaway * .001f : (o.steerDeg - col) * .001f / .010f;
      rod += (o.rodMm - rod) * .001f / .012f;
      bar = lagMs > 0 ? bar + (core.barAtRod(rod) - bar) / lagMs : core.barAtRod(rod);
      in.angleA = col; in.angleB = col + bias; in.rodMm = rod; in.frontBar = stuckBar >= 0 ? stuckBar : bar + footBar; in.rearBar = in.frontBar * .578f;
      in.contactorClosed = o.contactor; o = core.step(in);
      if (o.mode == Mode::Auto || o.mode == Mode::Manual) in.speedKmh += (o.throttle * 9.f - .3f) * .001f;
      in.speedKmh -= in.frontBar / 64 * 28.f * .001f; if (in.speedKmh < 0) in.speedKmh = 0;
    }
  }
  void toAuto(float v = 20) {
    in.keyOn = true; in.footOnBrake = true; run(600); in.keyAuto = true; run(400); c.autoRequest = true; in.startButton = true; run(100); in.startButton = false; in.footOnBrake = false; c.speedKmh = v; run(9000);
  }
};
static FILE* csv;
static void fault(const char* name, std::function<void(Rig&)> inject, uint16_t want, bool clutchOpens, int limitMs) {
  Rig r; r.toAuto(); CHECK(r.o.mode == Mode::Auto); float v0 = r.in.speedKmh, c0 = r.col; inject(r); int t = 0, tc = -1; float mv = 0;
  for (; t < 3000; t++) { r.run(1); mv = std::fmax(mv, std::fabs(r.col - c0)); if (!r.clutchReal && tc < 0) tc = t; if (r.o.mode != Mode::Auto) break; }
  int td = t; r.run(1); for (int i = 0; i < 6000 && r.in.speedKmh > 0; i++) { r.run(1); t++; mv = std::fmax(mv, std::fabs(r.col - c0)); if (!r.clutchReal && tc < 0) tc = t; }
  bool ok = (r.o.faults & want) == want && td <= limitMs && r.o.throttle == 0 && (!clutchOpens || (tc >= 0 && tc <= td + 20)); CHECK(ok);
  printf("%-34s found in %4d ms, now %-9s steering free after %4d ms, column moved %.1f deg, stopped from %.0f km/h in %.1f s %s\n", name, td, NM[int(r.o.mode)], tc, mv, v0, t / 1000., ok ? "ok" : "FAIL");
  fprintf(csv, "%s,%d,%s,%d,%.1f,%.1f,%.2f,%s\n", name, td, NM[int(r.o.mode)], tc, mv, v0, t / 1000., ok ? "pass" : "fail");
}
int main(int argc, char** argv) {
  int worst = 0;
  csv = fopen(argc > 1 ? argv[1] : "fault_tests.csv", "w"); fprintf(csv, "fault,found_ms,mode_after,steering_free_ms,column_moved_deg,speed_kmh,time_to_stop_s,result\n");
  { Rig r; r.run(50); CHECK(r.o.mode == Mode::Off && !r.o.contactor && !r.o.clutch); r.in.keyOn = true; r.run(600); CHECK(r.o.mode == Mode::Manual && r.o.contactor && !r.o.clutch); }
  { Rig r; r.in.keyOn = true; r.run(600); r.in.keyAuto = true; r.run(300); CHECK(r.o.mode == Mode::Manual); }                                     // foot not on brake
  { Rig r; r.in.keyOn = r.in.footOnBrake = true; r.pc = false; r.run(600); r.in.keyAuto = true; r.run(300); CHECK(r.o.mode == Mode::Manual); }     // no computer
  { Rig r; r.in.keyOn = r.in.footOnBrake = true; r.run(600); r.in.keyAuto = true; r.run(500); CHECK(r.o.mode == Mode::Ready && r.o.clutch && std::fabs(r.in.frontBar - 20) < 2 && r.o.throttle == 0); }
  { Rig r; r.toAuto(20); CHECK(std::fabs(r.in.speedKmh - 20) < 2); r.c.columnDeg = 400; r.run(3000); CHECK(r.o.steerDeg <= 147.01f && r.o.mode == Mode::Auto); r.c.speedKmh = 90; r.run(9000); CHECK(r.in.speedKmh < 32.5f); }
  { Rig r; r.toAuto(20); r.c.columnDeg = 60; float p = r.o.steerDeg; for (int i = 0; i < 600; i++) { r.run(1); CHECK(std::fabs(r.o.steerDeg - p) <= .0605f); p = r.o.steerDeg; } }
  { Rig r; r.toAuto(20); r.c.brake = 1; int t = 0; while (r.in.frontBar < 57.6f && t < 500) { r.run(1); t++; } CHECK(t < 160); printf("full brake pressure 90%% after %d ms\n", t); }
  { Rig r; r.toAuto(20); r.footBar = 15; int t = 0; while (r.o.mode == Mode::Auto && t < 500) { r.run(1); t++; } CHECK(t <= 25 && r.o.mode == Mode::Manual && !r.o.clutch); printf("driver brakes: hand control after %d ms\n", t); }
  { Rig r; r.toAuto(20); r.in.keyAuto = false; r.run(2); CHECK(r.o.mode == Mode::Manual && !r.o.clutch); }
  { Rig r; r.toAuto(20); uint8_t b[8]; Command c = r.c; packCommand(c, b); int caught = 0; for (int k = 0; k < 64; k++) { uint8_t q[8]; for (int i = 0; i < 8; i++) q[i] = b[i]; q[k / 8] ^= 1 << (k % 8); caught += !unpackCommand(q).crcOk; } CHECK(caught == 64); }
  { Rig r; r.toAuto(20); r.c.columnDeg = NAN; r.hook = [](Rig& q) { q.in.cmd.columnDeg = NAN; }; r.run(200); CHECK(r.o.mode == Mode::SafeStop && std::isfinite(r.o.steerDeg)); }
  { Rig r; r.toAuto(20); r.pc = false; r.run(4000); CHECK(r.o.mode == Mode::SafeStop); r.pc = true; r.run(500); CHECK(r.o.mode == Mode::SafeStop); r.in.keyAuto = false; r.run(100); CHECK(r.o.mode == Mode::Manual && r.o.faults == 0); }  // needs the key
  for (float lag : {10.f, 20.f, 30.f, 40.f}) for (float b : {.3f, .6f, 1.f}) {   // found by the off-road simulation: slow oil pressure looked like a driver braking
    Rig r; r.lagMs = lag; r.toAuto(20); for (int i = 0; i < 4; i++) { r.c.brake = b; r.run(150); r.c.brake = 0; r.run(400); } CHECK(r.o.mode == Mode::Auto && r.o.faults == 0);
    r.c.brake = b; r.run(200); r.c.brake = 0; r.run(20); r.footBar = 15; int t = 0; while (r.o.mode == Mode::Auto && t < 500) { r.run(1); t++; } CHECK(t <= 200 && r.o.mode == Mode::Manual); worst = std::max(worst, t); }
  printf("driver brakes while the servo lets go, slow oil: hand control after %d ms at most\n", worst);
  fault("Angle sensors differ", [](Rig& r) { r.bias = 2.5f; }, F_ANGLE_AB, true, 10);
  fault("Steering servo runs away", [](Rig& r) { r.runaway = 180; }, F_STEER_MOVE, true, 30);
  fault("Steering servo alarm", [](Rig& r) { r.in.steerAlarm = true; }, F_STEER_ALARM, true, 2);
  fault("Brake pressure lost", [](Rig& r) { r.c.brake = .6f; r.stuckBar = 2; }, F_BRAKE_PRESSURE, false, 150);
  fault("Brake servo alarm", [](Rig& r) { r.in.brakeAlarm = true; }, F_BRAKE_ALARM, false, 2);
  fault("Computer silent", [](Rig& r) { r.pc = false; }, F_PC_SILENT, false, 82);
  fault("Computer frozen (same counter)", [](Rig& r) { r.freezeCounter = true; }, F_PC_SILENT, false, 82);
  fault("Damaged CAN frames", [](Rig& r) { r.hook = [](Rig& q) { q.in.cmd.crcOk = false; }; }, F_PC_SILENT, false, 82);
  fault("Pedal sensors disagree", [](Rig& r) { r.in.pedalB = .3f; }, F_PEDAL_AB, false, 101);
  fault("Kill switch", [](Rig& r) { r.in.killOk = false; }, F_KILL, true, 2);
  { srand(7); Rig r; r.toAuto(20); for (int i = 0; i < 200000; i++) { auto u = [] { return rand() / float(RAND_MAX); }; Inputs q; q.angleA = u() * 400 - 200; q.angleB = q.angleA + (u() < .1 ? 5 : 0); q.pedalA = u(); q.pedalB = u(); q.frontBar = u() * 90; q.rodMm = u() * 40; q.speedKmh = u() * 40;
      q.steerAlarm = u() < .01; q.killOk = u() > .01; q.keyOn = u() > .01; q.keyAuto = u() > .3; q.startButton = u() > .5; q.footOnBrake = u() > .5; q.newCommand = u() < .1; q.cmd.columnDeg = u() * 1000 - 500; q.cmd.brake = u() * 3 - 1; q.cmd.speedKmh = u() * 200; q.cmd.autoRequest = true; q.cmd.counter = uint8_t(rand());
      Outputs o = r.core.step(q); bool ok = o.rodMm >= 0 && o.rodMm <= 40 && o.throttle >= 0 && o.throttle <= 1 && !(o.clutch && (!q.killOk || !q.keyOn)) && !(o.throttle > 0 && o.faults) && !(o.contactor && !q.killOk) && std::isfinite(o.steerDeg); if (!ok) { CHECK(ok); break; } } n++; }
  fclose(csv); printf("%d checks, %d failed\n", n, bad); return bad != 0;
}
