// Low-level controller: modes, limits and faults. No hardware calls, so the same file runs on the Teensy and in the PC tests.
// Call step() every 1 ms. Angles are column degrees, brake is rod travel in mm, pressures are bar.
#pragma once
#include <cmath>
#include <cstdint>

namespace buggy {

enum class Mode : uint8_t { Off, SelfTest, Manual, Ready, Auto, SafeStop };
enum Fault : uint16_t {
  F_NONE = 0, F_ANGLE_AB = 1, F_STEER_MOVE = 2, F_STEER_ALARM = 4, F_BRAKE_PRESSURE = 8, F_BRAKE_ALARM = 16,
  F_PC_SILENT = 32, F_PEDAL_AB = 64, F_KILL = 128, F_CONTACTOR = 256, F_BAD_COMMAND = 512
};

struct Config {
  float lockDeg = 147.f;         // 95% of the rack stop
  float steerRate = 120.f;       // deg/s at the column
  float steerRateFast = 60.f;    // above 15 km/h
  float steerTrip = 3.f;         // deg between plan and sensor
  uint32_t steerTripMs = 5;
  float angleABTrip = 2.f;
  float rodMax = 40.f, rodRate = 600.f;          // mm, mm/s
  float slackMm = 12.f, fullBar = 64.f, tableExp = 1.6f;
  float pressureTrip = 12.f; uint32_t pressureTripMs = 60;
  float oilLagMs = 40.f;         // allowance: oil pressure follows the rod late, so expect a band and not one value
  float driverBrakeBar = 8.f; uint32_t driverBrakeMs = 20;
  uint32_t pcSilentMs = 60, holdPathMs = 1000, startBrakeMs = 300;
  float safeStopBrake = 0.40f, readyBar = 20.f;  // 40% of rod force; 20 bar to hold still
  float maxSpeedKmh = 30.f;
  float pedalABTrip = 0.05f; uint32_t pedalMs = 100;
  uint32_t contactorMs = 200;
  float kp = 25.f, ki = 30.f, maxTorque = 1.f;   // speed loop on throttle, 0..1
};

struct Command {                 // CAN 0x100 from the main computer
  float columnDeg = 0, speedKmh = 0, brake = 0;  // brake 0..1
  bool autoRequest = false; uint8_t counter = 0; bool crcOk = true;
};

struct Inputs {
  float angleA = 0, angleB = 0, pedalA = 0, pedalB = 0, frontBar = 0, rearBar = 0, rodMm = 0, speedKmh = 0;
  bool steerAlarm = false, brakeAlarm = false, killOk = true, contactorClosed = true;
  bool keyOn = false, keyAuto = false, startButton = false, footOnBrake = false;
  bool newCommand = false; Command cmd;
};

struct Outputs {
  bool clutch = false, contactor = false, steerEnable = false, brakeEnable = false, lampAuto = false, buzzer = false, brakeLight = false;
  float steerDeg = 0, rodMm = 0, throttle = 0;
  Mode mode = Mode::Off; uint16_t faults = 0;
};

inline uint8_t crc8(const uint8_t* d, int n) {   // SAE J1850
  uint8_t c = 0xFF;
  for (int i = 0; i < n; i++) { c ^= d[i]; for (int b = 0; b < 8; b++) c = (c & 0x80) ? uint8_t((c << 1) ^ 0x1D) : uint8_t(c << 1); }
  return uint8_t(c ^ 0xFF);
}
inline void packCommand(const Command& c, uint8_t out[8]) {
  int16_t a = int16_t(std::lround(c.columnDeg * 100.f));
  uint16_t s = uint16_t(std::lround(c.speedKmh * 100.f));
  out[0] = uint8_t(a); out[1] = uint8_t(a >> 8); out[2] = uint8_t(s); out[3] = uint8_t(s >> 8);
  out[4] = uint8_t(std::lround(c.brake * 200.f)); out[5] = c.autoRequest ? 1 : 0; out[6] = c.counter; out[7] = crc8(out, 7);
}
inline Command unpackCommand(const uint8_t in[8]) {
  Command c; c.columnDeg = int16_t(in[0] | (in[1] << 8)) / 100.f; c.speedKmh = uint16_t(in[2] | (in[3] << 8)) / 100.f;
  c.brake = in[4] / 200.f; c.autoRequest = in[5] & 1; c.counter = in[6]; c.crcOk = crc8(in, 7) == in[7]; return c;
}

class Core {
 public:
  explicit Core(Config c = {}) : k(c) {}
  Config k;

  float barAtRod(float mm) const {                // expected pressure for a rod position
    float u = (mm - k.slackMm) / (k.rodMax - k.slackMm);
    return u <= 0 ? 0 : k.fullBar * std::pow(u, k.tableExp);
  }
  float rodForBar(float bar) const {
    return bar <= 0 ? 0 : k.slackMm + (k.rodMax - k.slackMm) * std::pow(clamp(bar / k.fullBar, 0, 1), 1 / k.tableExp);
  }

  Outputs step(const Inputs& in) {
    now++;
    readCommand(in);
    checkFaults(in);
    changeMode(in);
    return drive(in);
  }

 private:
  static float clamp(float v, float a, float b) { return std::isfinite(v) ? (v < a ? a : v > b ? b : v) : a; }
  static float slew(float from, float to, float d) { return clamp(to, from - d, from + d); }

  void readCommand(const Inputs& in) {
    if (!in.newCommand) return;
    bool sane = in.cmd.crcOk && std::isfinite(in.cmd.columnDeg) && std::isfinite(in.cmd.speedKmh) && std::isfinite(in.cmd.brake);
    if (!sane || (have && in.cmd.counter == cmd.counter)) return;   // broken or repeated frame does not feed the timer
    cmd = in.cmd; have = true; lastCmd = now;
  }
  bool held(uint32_t& t, bool bad, uint32_t ms) { if (!bad) { t = 0; return false; } return ++t >= ms; }

  void checkFaults(const Inputs& in) {
    uint16_t f = 0; bool active = mode == Mode::Ready || mode == Mode::Auto || mode == Mode::SafeStop;
    if (!in.killOk) f |= F_KILL;
    if (held(tAB, !(std::fabs(in.angleA - in.angleB) <= k.angleABTrip), 5)) f |= F_ANGLE_AB;
    if (in.steerAlarm) f |= F_STEER_ALARM;
    if (in.brakeAlarm) f |= F_BRAKE_ALARM;
    if (held(tPedal, !(std::fabs(in.pedalA - in.pedalB) <= k.pedalABTrip), k.pedalMs)) f |= F_PEDAL_AB;
    if (held(tMove, clutch && std::fabs(in.angleA - steerRef) > k.steerTrip, k.steerTripMs)) f |= F_STEER_MOVE;
    float want = barAtRod(in.rodMm), lag = 1.f / k.oilLagMs;
    wantHigh = want > wantHigh ? want : wantHigh + (want - wantHigh) * lag;   // the most and least pressure the servo itself can explain
    wantLow = want < wantLow ? want : wantLow + (want - wantLow) * lag;
    if (held(tPress, active && in.frontBar < wantLow - k.pressureTrip, k.pressureTripMs)) f |= F_BRAKE_PRESSURE;
    driverBrake = held(tFoot, mode == Mode::Auto && in.frontBar > wantHigh + k.driverBrakeBar, k.driverBrakeMs);
    if (active && now - lastCmd > k.pcSilentMs) f |= F_PC_SILENT;
    if (held(tCont, wantContactor && !in.contactorClosed, k.contactorMs)) f |= F_CONTACTOR;
    faults |= f; live = f;
  }

  void go(Mode m) { if (m != mode) { mode = m; since = now; I = 0; } }

  void changeMode(const Inputs& in) {
    if (!in.keyOn) { go(Mode::Off); faults = 0; return; }
    const uint16_t steerBad = F_ANGLE_AB | F_STEER_MOVE | F_STEER_ALARM;
    switch (mode) {
      case Mode::Off: go(Mode::SelfTest); break;
      case Mode::SelfTest:
        faults = live;
        if (now - since > 500 && !(live & ~F_PC_SILENT)) go(Mode::Manual);
        break;
      case Mode::Manual:
        if (!(live & ~F_PEDAL_AB)) faults = live;   // cleared once the cause has gone
        if (!faults && in.keyAuto && !keyWas && in.speedKmh < .5f && in.footOnBrake && have && now - lastCmd < k.pcSilentMs) go(Mode::Ready);
        break;
      case Mode::Ready:
        if (faults) go(Mode::SafeStop);
        else if (!in.keyAuto) go(Mode::Manual);
        else if (in.startButton && cmd.autoRequest && now - since > 200) go(Mode::Auto);
        break;
      case Mode::Auto:
        if (faults) go(Mode::SafeStop);
        else if (driverBrake || !in.keyAuto) go(Mode::Manual);     // the driver always wins
        break;
      case Mode::SafeStop:
        if (!in.keyAuto) go(Mode::Manual);
        break;
    }
    keyWas = in.keyAuto;
    steerAllowed = !(faults & steerBad) && !(faults & F_KILL);
  }

  Outputs drive(const Inputs& in) {
    Outputs o; const float dt = .001f;
    bool killed = !in.killOk; float rate = in.speedKmh > 15 ? k.steerRateFast : k.steerRate, rodTo = 0, limit = k.rodRate;
    bool wantClutch = false;
    if (mode == Mode::Ready) { wantClutch = true; rodTo = rodForBar(k.readyBar); if (!clutch) steerRef = in.angleA; }
    if (mode == Mode::Auto) {
      wantClutch = true;
      steerRef = slew(steerRef, clamp(cmd.columnDeg, -k.lockDeg, k.lockDeg), rate * dt);
      float b = clamp(cmd.brake, 0, 1), v = clamp(cmd.speedKmh, 0, k.maxSpeedKmh), e = (v - in.speedKmh) / 3.6f;
      if (b > 0) { rodTo = rodForBar(b * k.fullBar); I = 0; }
      else if (v > 0) { I = clamp(I + e * dt * k.ki / 100, 0, .5f); o.throttle = clamp(e * k.kp / 100 + I, 0, k.maxTorque); }
      if (in.speedKmh > k.maxSpeedKmh + 2) o.throttle = 0;
    }
    if (mode == Mode::SafeStop) {
      wantClutch = now - since < k.holdPathMs;                    // keep the last path for up to a second, then give it to the driver
      rodTo = rodForBar(k.safeStopBrake * k.fullBar); limit = rodTo / (k.startBrakeMs * .001f);
    }
    clutch = wantClutch && steerAllowed && !killed;
    if (!clutch) steerRef = in.angleA;
    if (faults & (F_BRAKE_ALARM)) rodTo = rodCmd;                 // do not push a servo that reported an alarm
    rodCmd = killed ? 0 : slew(rodCmd, clamp(rodTo, 0, k.rodMax), limit * dt);
    wantContactor = in.keyOn && mode != Mode::Off && !killed && mode != Mode::SelfTest;
    if (mode == Mode::Manual && !(faults & F_PEDAL_AB) && !live) o.throttle = clamp((in.pedalA - .05f) / .9f, 0, 1);
    if (killed || faults) o.throttle = 0;
    o.clutch = o.steerEnable = clutch; o.steerDeg = steerRef; o.rodMm = rodCmd; o.contactor = wantContactor;
    o.brakeEnable = !killed && mode != Mode::Off; o.lampAuto = mode == Mode::Auto; o.buzzer = mode == Mode::SafeStop || (faults & (F_BRAKE_ALARM | F_BRAKE_PRESSURE));
    o.brakeLight = in.frontBar > 2 || in.footOnBrake; o.mode = mode; o.faults = faults; return o;
  }

  Mode mode = Mode::Off; Command cmd; bool have = false, clutch = false, steerAllowed = true, keyWas = false, wantContactor = false, driverBrake = false;
  uint32_t now = 0, since = 0, lastCmd = 0, tAB = 0, tMove = 0, tPress = 0, tFoot = 0, tPedal = 0, tCont = 0; uint16_t faults = 0, live = 0;
  float steerRef = 0, rodCmd = 0, I = 0, wantHigh = 0, wantLow = 0;
};
}  // namespace buggy
