// Pin map and simple drivers. Pin numbers follow 07-wiring/wire_list.csv.
#pragma once
#include <Arduino.h>
#include "safety_core.h"
enum { P_STEER_STEP = 1, P_STEER_DIR, P_STEER_EN, P_BRAKE_STEP, P_BRAKE_DIR, P_BRAKE_EN, P_CLUTCH, P_WATCHDOG, P_TRACTION_EN,
       P_ANGLE_A = 14, P_ANGLE_B, P_PEDAL_A, P_PEDAL_B, P_BAR_F, P_BAR_R, P_ROD, P_MODE_AUTO, P_BRAKE_SW, P_WHEEL, P_THROTTLE, P_CONTACTOR_FB, P_STEER_ALM, P_BRAKE_ALM, P_LAMP };
constexpr float DIVIDER = 1.5f, ANGLE_SPAN = 360.f, BAR_SPAN = 100.f, ROD_SPAN = 50.f;
constexpr float STEER_PULSES = 4000.f * 30.f / 360.f;   // pulses per column degree: 4000 per motor turn, 30:1
constexpr float BRAKE_PULSES = 4000.f / 10.f;           // pulses per mm: 10 mm screw lead, 1:1 belt
constexpr int WHEEL_TEETH = 24; constexpr float WHEEL_ROUND = 1.79f;

struct Stepper {                                       // sends the pulses needed to reach the target, 25 kHz tick
  int step, dir, en; volatile long at = 0, want = 0; volatile bool hi = false;
  void tick() { if (hi) { digitalWriteFast(step, LOW); hi = false; return; } long e = want - at; if (!e) return; digitalWriteFast(dir, e > 0); digitalWriteFast(step, HIGH); hi = true; at += e > 0 ? 1 : -1; }
};
static Stepper steerS{P_STEER_STEP, P_STEER_DIR, P_STEER_EN}, brakeS{P_BRAKE_STEP, P_BRAKE_DIR, P_BRAKE_EN}; static IntervalTimer pulses;
static volatile uint32_t lastTooth = 0, tooth = 0;
inline void steerServo(float deg, bool on) { digitalWrite(P_STEER_EN, on); long w = lroundf(deg * STEER_PULSES); if (!on) { noInterrupts(); steerS.at = w; interrupts(); } steerS.want = w; }
inline void brakeServo(float mm, bool on) { digitalWrite(P_BRAKE_EN, on); brakeS.want = lroundf(mm * BRAKE_PULSES); }
inline void throttle(float v) { analogWrite(P_THROTTLE, int(constrain(v, 0.f, 1.f) * 4095)); digitalWrite(P_TRACTION_EN, v > 0); }
inline float wheelSpeed() { noInterrupts(); uint32_t t = tooth, l = lastTooth; interrupts(); return t == 0 || micros() - l > 300000 ? 0 : WHEEL_ROUND / WHEEL_TEETH / (t * 1e-6f) * 3.6f; }
inline void readSwitches(buggy::Inputs& in) {
  in.keyOn = true; in.keyAuto = !digitalRead(P_MODE_AUTO); in.footOnBrake = !digitalRead(P_BRAKE_SW); in.contactorClosed = !digitalRead(P_CONTACTOR_FB);
  in.steerAlarm = digitalRead(P_STEER_ALM); in.brakeAlarm = digitalRead(P_BRAKE_ALM); 
  static bool was = false; static uint32_t startAt = 0; if (in.footOnBrake && !was) startAt = millis(); was = in.footOnBrake;
  in.startButton = in.footOnBrake && millis() - startAt < 300;                       // a fresh press of the brake pedal is the start signal
  in.killOk = true;                                    // the kill switches cut the coil in hardware; the contactor check sees it
}
inline void pinsBegin() {
  for (int p : {P_STEER_STEP, P_STEER_DIR, P_STEER_EN, P_BRAKE_STEP, P_BRAKE_DIR, P_BRAKE_EN, P_CLUTCH, P_WATCHDOG, P_TRACTION_EN, P_THROTTLE, P_LAMP}) { pinMode(p, OUTPUT); digitalWrite(p, LOW); }
  for (int p : {P_MODE_AUTO, P_BRAKE_SW, P_WHEEL, P_CONTACTOR_FB, P_STEER_ALM, P_BRAKE_ALM}) pinMode(p, INPUT_PULLUP);
  analogWriteResolution(12); attachInterrupt(P_WHEEL, [] { uint32_t n = micros(); tooth = n - lastTooth; lastTooth = n; }, FALLING);
  pulses.begin([] { steerS.tick(); brakeS.tick(); }, 2);   // 2 us tick, up to 250 000 pulses/s: 3500 rpm needs 233 000
}
