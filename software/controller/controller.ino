// Teensy 4.1 wrapper around safety_core.h. Pins follow 07-wiring/wire_list.csv.
// NOT compiled or run on a board yet. Only safety_core.h has been tested, on a PC.
#include <FlexCAN_T4.h>
#include "safety_core.h"
#include "pins.h"
FlexCAN_T4<CAN1, RX_SIZE_256, TX_SIZE_16> can;
buggy::Core core; buggy::Inputs in; buggy::Outputs out; IntervalTimer tick; volatile bool due = false; bool dog = false; uint8_t cnt = 0;
static float volts(int pin) { return analogRead(pin) * (3.3f / 4095.f) * DIVIDER; }          // back to sensor volts
static float ratio(int pin) { return constrain((volts(pin) - .5f) / 4.f, 0.f, 1.f); }        // 0.5 to 4.5 V sensors
static void sendState() {
  CAN_message_t m; m.id = 0x110; m.len = 8; m.buf[0] = uint8_t(out.mode); int16_t v = in.speedKmh * 100; memcpy(m.buf + 1, &v, 2); memcpy(m.buf + 3, &out.faults, 2); m.buf[5] = 0; m.buf[6] = cnt++; m.buf[7] = buggy::crc8(m.buf, 7); can.write(m);
}
void setup() { pinsBegin(); analogReadResolution(12); can.begin(); can.setBaudRate(500000); tick.begin([] { due = true; }, 1000); }
void loop() {
  CAN_message_t m; while (can.read(m)) if (m.id == 0x100 && m.len == 8) { in.cmd = buggy::unpackCommand(m.buf); in.newCommand = true; }
  if (!due) return; due = false;
  in.angleA = (ratio(P_ANGLE_A) - .5f) * ANGLE_SPAN; in.angleB = (.5f - ratio(P_ANGLE_B)) * ANGLE_SPAN;   // B is wired reversed
  in.pedalA = ratio(P_PEDAL_A); in.pedalB = ratio(P_PEDAL_B); in.frontBar = ratio(P_BAR_F) * BAR_SPAN; in.rearBar = ratio(P_BAR_R) * BAR_SPAN; in.rodMm = ratio(P_ROD) * ROD_SPAN;
  readSwitches(in); in.speedKmh = wheelSpeed(); out = core.step(in); in.newCommand = false;
  digitalWrite(P_CLUTCH, out.clutch); digitalWrite(P_LAMP, out.lampAuto);
  steerServo(out.steerDeg, out.steerEnable); brakeServo(out.rodMm, out.brakeEnable); throttle(out.contactor ? out.throttle : 0);
  dog = !dog; digitalWrite(P_WATCHDOG, out.contactor ? dog : LOW);                             // the relay needs this pulse every 20 ms
  static uint8_t k = 0; if (++k >= 10) { k = 0; sendState(); }
}
