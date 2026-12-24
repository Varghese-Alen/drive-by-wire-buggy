# 5. Electric drive and throttle-by-wire

![Drive parts](../media/drive.webp)

Battery → fuse → contactor → motor controller → motor → 10.24:1 gearbox → half shafts → rear wheels

| Design value | Result |
|---|---|
| Battery | 51.2 V, 60 Ah, 3.07 kWh |
| Motor | 48 V, 45 Nm peak, 7.5 kW |
| Motor space available | 164 mm diameter, 121 mm long including the flange |
| Top speed | 57.6 km/h |
| Range at a steady 30 km/h | about 40 km (1.35 h), level ground |
| Motor speed at 30 km/h | 2860 rpm |

Motor, controller and battery are blocks with assumed masses. Choose real ones, then replace the blocks before welding the mounts.

## Throttle-by-wire

The pedal has two sensors and no cable. The low-level controller reads both, applies the limits and sends 0-5 V to the motor controller.

- The two sensors must agree within 10% of travel. If they differ for 100 ms, torque goes to zero.
- Brake switch on: torque goes to zero.
- Auto mode: speed capped at 30 km/h, reverse at 10 km/h.
- Controller stops: the watchdog relay opens the main contactor.

## Build steps

1. Mount the gearbox first and align the output with the half shafts at ride height.
2. Check that each half shaft can slide through the full 175 mm of wheel travel without bottoming.
3. Dry-fit the motor with the shaft coupling. Check it turns by hand.
4. Bolt the battery tray to the frame rails. It carries 30 kg, so use four M10 bolts and two straps.
5. Wire the traction side last, with the battery disconnected.

## Before it moves

Plan your own checks around two questions. Does every stop switch really cut the drive? Does the motor stay still when a pedal sensor fails? [Planning your own checks](../BUILD.md) gives you a direction.
