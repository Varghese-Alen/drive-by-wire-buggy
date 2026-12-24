"""Two separate lists: parts to make (by process) and parts to buy (by type). No prices: they change with the shop and the seller.
Writes fabrication-list.csv, buy-list.csv and PARTS.md. Run cad/source/export_parts.py first: it writes part_files.csv."""
import csv, os, re
h = os.path.dirname(os.path.abspath(__file__))
FILES = list(csv.DictReader(open(os.path.join(h, 'part_files.csv'))))
MASS = {r['part']: float(r['mass_kg']) for r in csv.DictReader(open(os.path.join(h, 'mass_table.csv'), encoding='utf-8-sig'))}
PROC = [('cnc', 'CNC milling'), ('lathe', 'Lathe'), ('gear', 'Gear cutting'), ('laser', 'Laser or waterjet'), ('sheet', 'Sheet work'), ('tube', 'Tube cutting and coping'), ('weld', 'Welding'), ('other', 'Other')]
# cad name (left hand if a pair), name, qty, material, stock, what matters, finish
M = [
 ('cnc', 'Knuckle_7075_L', 'Front knuckle', 2, '7075-T6', 'block 150 x 90 x 155 mm', 'Bearing pockets and stub axle bore H7. Ball joint seats 22 mm H7, distance between them ±0.05. Steering arm hole ±0.1', 'Deburr, anodise'),
 ('cnc', 'RearUpright_7075_L', 'Rear upright', 2, '7075-T6', 'block 95 x 50 x 200 mm', 'Bearing bore H7. Lower pivot bore square to the bearing bore within 0.05', 'Deburr, anodise'),
 ('cnc', 'GearboxHousing', 'Gearbox housing', 1, '6061-T6', 'block 310 x 100 x 350 mm', 'Shaft centres ±0.02, bearing bores H7, motor face flat within 0.05', 'Drill, tap M6, seal face'),
 ('cnc', 'GearboxCover', 'Gearbox cover', 1, '6061-T6', 'block 310 x 85 x 310 mm', 'Dowel to the housing, then bore both together', 'Seal face'),
 ('cnc', 'RackHousing', 'Rack housing', 1, '6061-T6', 'block 75 x 370 x 85 mm', 'Rack bore 26 H8. Pinion axis to rack axis 26.0 ±0.05: this sets the gear play', 'Shim faces under both feet'),
 ('cnc', 'BBW_ScrewHousing', 'Ball screw housing', 1, '6061-T6', 'bar 45 x 45 x 165 mm', 'Bearing bore 28 H7 and rod bore in one setting', 'Deburr'),
 ('cnc', 'BBW_BeltCover', 'Belt cover', 1, '6061-T6', 'plate 120 x 70 x 25 mm', 'Clearance to the belt 2 mm all round', 'Deburr'),
 ('cnc', 'BrakePedal_Al', 'Brake pedal', 1, '6061-T6', 'plate 255 x 70 x 22 mm', 'Pivot to push rod 45 mm, pivot to pad 217 mm, ±0.1', 'No sharp edge near the foot'),
 ('cnc', 'AccelPedal_Al', 'Accelerator pedal', 1, '6061-T6', 'plate 255 x 70 x 22 mm', 'As the brake pedal, with two sensors', 'Return spring, two of them'),
 ('lathe', 'StubAxle_L', 'Front stub axle', 2, 'EN24 or 4340, quenched and tempered', '35 mm bar, 140 mm', 'Bearing seats 20 k6, runout 0.02, radius at the shoulder at least 1 mm', 'Check for cracks after heat treatment'),
 ('lathe', 'FrontHub_L', 'Front hub', 2, '7075-T6', '140 mm bar, 55 mm', 'Two bearing bores 42 N7, bored in one setting. 4 studs on 110 mm', 'Then drill on the mill'),
 ('lathe', 'RearHub_L', 'Rear hub', 2, 'EN24 or 4340', '140 mm bar, 75 mm', 'Bearing seat k6, spline to suit the half shaft bought', 'Spline broached or shaped'),
 ('lathe', 'LowerColumn', 'Lower steering shaft', 1, 'EN8, 19 mm bar', '19 mm bar, 480 mm', 'Pinion seat 16 h6 with key', 'Deburr'),
 ('lathe', 'UpperColumn', 'Upper steering tube', 1, 'Steel tube 22 x 3 mm', '290 mm', 'Clutch seat 22 h6 with 4 mm keyway', 'Deburr'),
 ('lathe', 'TieRod_L', 'Tie rod', 2, 'AISI 4130 tube 16 x 2.5 mm', '330 mm', 'Left thread one end, right thread the other', 'Zinc plate'),
 ('lathe', 'BBW_PushTube', 'Push tube', 1, 'Steel tube 24 x 3 mm', '105 mm', 'Outside h8 and smooth where the seal runs', 'Hard chrome or polish'),
 ('lathe', 'BBW_PushLink', 'Push link', 1, 'EN8, 12 mm bar', '110 mm', 'Ball end 18 mm', 'Deburr'),
 ('lathe', 'SBW_PulleySleeve', 'Pulley bearing sleeve', 1, 'EN8', '28 mm bar, 25 mm', 'Outside 25 k6, bore 22 H7', 'Deburr'),
 ('gear', 'Gear_Input_20T', 'Input gear, 20 teeth', 1, '20MnCr5', '60 mm bar, 30 mm', 'Module 2.5, 20 deg, 24 wide. DIN 7 or better', 'Case harden 58-62 HRC, grind the bore'),
 ('gear', 'Gear_Middle_64T', 'Middle gear, 64 teeth', 1, '20MnCr5', '170 mm disc, 25 mm', 'Module 2.5, 22 wide, keyed to the middle shaft', 'Case harden'),
 ('gear', 'GearShaft_Middle_20T', 'Middle shaft with 20 teeth', 1, '20MnCr5', '60 mm bar, 95 mm', 'Teeth cut in one piece with the shaft. Bearing seats k6', 'Case harden, grind seats'),
 ('gear', 'Gear_Output_64T', 'Output gear, 64 teeth', 1, '20MnCr5', '170 mm disc, 35 mm', 'Module 2.5, 30 wide, carries 460 Nm', 'Case harden'),
 ('gear', 'GearShaft_Output', 'Output shaft', 1, 'EN24', '45 mm bar, 205 mm', 'Hollow, splined ends for the half shafts, 40 mm seat for the brake disc hub', 'Temper'),
 ('gear', 'GearShaft_Input', 'Input shaft', 1, 'EN24', '25 mm bar, 70 mm', 'Spline or key to suit the motor bought', 'Temper'),
 ('gear', 'Pinion_20T', 'Steering pinion', 1, 'EN24', '50 mm bar, 30 mm', 'Module 2, 20 teeth, 20 deg', 'Nitride'),
 ('gear', 'Rack', 'Steering rack', 1, 'EN24, 25 mm bar', '420 mm', 'Module 2, 128 mm of teeth, straight within 0.1', 'Nitride, polish, thread both ends'),
 ('gear', 'SBW_Pulley_60T', 'Steering pulley, 60 teeth', 1, '6061-T6', '105 mm bar, 25 mm', 'HTD 5M, for 15 mm belt. Two 37 mm bearing seats', 'Can be bought blank and bored'),
 ('gear', 'SBW_Pulley_20T', 'Steering pulley, 20 teeth', 1, 'Steel', 'pilot-bored pulley', 'HTD 5M, bore 14 H7 with key', 'Can be bought'),
 ('gear', 'BBW_Pulley_24T_Screw', 'Brake pulley, screw side, 24 teeth', 1, '6061-T6', 'pilot-bored pulley', 'HTD 5M, bore to suit the screw end', 'Can be bought'),
 ('gear', 'BBW_Pulley_24T_Servo', 'Brake pulley, servo side, 24 teeth', 1, '6061-T6', 'pilot-bored pulley', 'HTD 5M, bore 14 H7 with key', 'Can be bought'),
 ('laser', 'Bracket', 'Pivot and shock brackets', 36, 'AISI 4130 or S355 sheet, 4 mm', '0.4 m2', 'Bolt holes 10 mm: the file has 9.8, so ream after welding. Grind the tube notch to fit', 'Deburr before welding'),
 ('laser', 'FrontDisc_160x4_L', 'Front brake disc', 2, '1.4021 stainless or cast iron, 4 mm', 'sheet', 'Runout 0.1, faces parallel 0.02', 'Surface grind both faces'),
 ('laser', 'RearInboardDisc_180x4', 'Rear brake disc', 1, '1.4021 stainless or cast iron, 4 mm', 'sheet', 'Runout 0.1, faces parallel 0.02', 'Surface grind both faces'),
 ('laser', 'BBW_LostMotionLink', 'Slotted brake link', 1, 'S355, 5.5 mm', 'sheet', 'Slot lets the foot move ahead of the servo', 'Smooth the slot'),
 ('laser', 'RearTowTab_8mm', 'Rear tow tab', 1, 'S355, 8 mm', 'plate', '25.6 mm hole, weld all round', 'Weld to the frame'),
 ('sheet', 'Firewall_Al_2mm', 'Firewall', 1, 'Aluminium 5052, 2 mm', '1200 x 860 mm', 'Seal every edge and cable hole', 'Rivet to tabs'),
 ('sheet', 'SkidPlate_Al_3mm', 'Skid plate', 1, 'Aluminium 5052, 3 mm', '750 x 530 mm', 'Countersunk bolts, heads flush', 'Bolt on'),
 ('sheet', 'BatteryTray_Al', 'Battery tray', 1, 'Aluminium 5052, 4 mm', '430 x 245 mm', 'Four M8 fixings to the frame, not to the panel', 'Fold up a 20 mm lip'),
 ('sheet', 'Dashboard', 'Dashboard', 1, 'Aluminium 5052, 2 mm', '380 x 120 mm', 'Cut-out clears the steering clutch', 'Bend the lower edge'),
 ('sheet', 'SidePanel_PP_2mm_L', 'Side panels', 2, 'Polypropylene, 2 mm', '810 x 450 mm', 'Cut by hand from the DXF', 'P-clips to the tubes'),
 ('sheet', 'RoofPanel_PP_5mm', 'Roof panel', 1, 'Polypropylene, 5 mm', '640 x 500 mm', '', 'P-clips to the tubes'),
 ('weld', 'LowerArm_L', 'Front lower arm', 2, 'AISI 4130 tube 22 x 1.65 mm', '', 'Weld in a jig. Pivot bores in line within 0.2. Ream after welding', 'Stress relieve, paint'),
 ('weld', 'UpperArm_L', 'Front upper arm', 2, 'AISI 4130 tube 22 x 1.65 mm', '', 'As the lower arm, with the shock clevis square to the pivots', 'Stress relieve, paint'),
 ('weld', 'H_Arm_L', 'Rear H-arm', 2, 'AISI 4130 tube 25.4 x 3.05 and 22 x 1.65 mm', '', 'Brace both bays: leave none out', 'Stress relieve, paint'),
 ('weld', 'UpperLink_L', 'Rear upper link', 2, 'AISI 4130 tube 22 x 1.65 mm', '', 'Left and right threaded ends for camber', 'Paint'),
 ('weld', 'FrontTowBar', 'Front tow bar', 1, 'AISI 4130 tube 25.4 mm', '', 'Full weld to the frame', 'Paint'),
 ('weld', 'ASAL_TSAL_Cage', 'Lamp guard', 1, 'Steel rod 10 mm', '', '', 'Paint'),
 ('other', None, 'Carrier board for the controller', 1, 'Two-layer circuit board', '', 'Circuit blocks in chapter 7. Layout is not done yet', 'Coat against damp'),
 ('other', None, 'Sealed computer box', 1, 'Cast aluminium box', '', 'Glands for each cable, heat sink on one wall', 'Water test before fitting')]
B = [
 ('Bearings and joints', 'Deep groove bearing 6004-2RS', '20 x 42 x 12 mm', 4, 'Front hubs, two per wheel'),
 ('Bearings and joints', 'Sealed ball bearing, 6006 class', '30 x 55 x 13 mm', 4, 'Rear uprights. Confirm against the hub you turn'),
 ('Bearings and joints', 'Deep groove bearing 6805-2RS', '25 x 37 x 7 mm', 2, 'Steering belt pulley'),
 ('Bearings and joints', 'Angular contact bearing 7001', '12 x 28 x 8 mm', 2, 'Ball screw, fitted back to back'),
 ('Bearings and joints', 'Gearbox bearings', '25 x 47 mm (2 off) and 35 x 62 mm (2 off)', 4, 'Two shafts. Pick the exact series with the shaft drawing'),
 ('Bearings and joints', 'Spherical plain bearing GE12', '12 mm bore, 22 mm outside', 4, 'Front ball joints. Highest load 4.3 kN'),
 ('Bearings and joints', 'Flanged plain bush, 10 x 12 mm', 'Nylon-based or bronze, two per pivot', 32, 'Arm pivots. Not polyurethane: it doubles compliance steer'),
 ('Bearings and joints', 'Rod end, M12 male, high strength', '4 left thread, 4 right thread', 8, 'Rear links and tie rods. Ask for the static load rating in writing'),
 ('Suspension and wheels', 'Air shock, 420 mm eye to eye, 119 mm travel', 'Adjustable air pressure and damping', 4, 'Same on all corners. A used pair must be rebuilt'),
 ('Suspension and wheels', 'ATV tyre', '23 x 7-10', 4, 'Check the load index: at least 200 kg'),
 ('Suspension and wheels', 'ATV rim, 10 inch aluminium', '4 studs, 110 mm circle', 4, 'Measure the offset before machining the hubs'),
 ('Suspension and wheels', 'Half shaft with constant velocity joints', 'From an ATV or a small car, 440 mm between joints', 2, 'Must allow 175 mm of wheel travel'),
 ('By-wire actuators', 'Integrated servo motor, 60 mm frame', '400 W, 48 V, 1.27 Nm rated, 3.8 Nm peak, step and direction input, alarm output', 2, 'One for steering, one for the brake. The drive must allow a torque and speed limit'),
 ('By-wire actuators', 'Planetary gearbox, 60 mm frame', '10:1, 14 mm shaft, play under 15 arcmin', 1, 'Steering'),
 ('By-wire actuators', 'Electromagnetic clutch', '24 V, 45 Nm, 22 mm bore, open with no power', 1, 'Must release within 15 ms. Measure it'),
 ('By-wire actuators', 'Timing belt HTD 375-5M-15', '75 teeth, 15 mm wide', 1, 'Steering, 3:1'),
 ('By-wire actuators', 'Timing belt HTD 240-5M-15', '48 teeth, 15 mm wide', 1, 'Brake, 1:1'),
 ('By-wire actuators', 'Ball screw and nut SFU1610', '16 mm, 10 mm lead, 175 mm long', 1, 'The 10 mm lead is needed for speed'),
 ('By-wire actuators', 'Universal joint, 19 mm bore', '', 2, 'Steering column. Set them in phase'),
 ('Brakes', 'Two-piston motorcycle caliper', '4.0 Nm per bar per wheel at the front', 3, 'Two front, one inboard rear. Check the piston area'),
 ('Brakes', 'Tandem master cylinder', '20.6 mm bore, two circuits, with reservoir', 1, ''),
 ('Brakes', 'Adjustable rear pressure valve', 'Cuts pressure to 58% or lower', 1, 'Do not leave it out: the rear wheels lock first without it'),
 ('Brakes', 'Pressure sensor', '0-100 bar, 0.5-4.5 V, M10 x 1', 2, 'One per circuit'),
 ('Brakes', 'Steel brake line, hoses, fittings, DOT 4 fluid', '4.75 mm line, 3 flexible hoses', 1, 'Set'),
 ('Electric drive', 'Traction motor', '48 V permanent magnet, 45 Nm peak, 7.5 kW peak', 1, 'Must fit 164 mm diameter by 121 mm long'),
 ('Electric drive', 'Motor controller', '48 V, 200 A, field oriented, 0-5 V throttle, CAN', 1, ''),
 ('Electric drive', 'Battery pack with management system', '16 cells LFP, 51.2 V, 60 Ah, 180 A continuous', 1, 'Get the discharge rating in writing'),
 ('Electric drive', 'Contactor, precharge resistor, main fuse', '200 A at 60 V DC, 175 A fuse', 1, 'Set. Contactor needs a feedback contact'),
 ('Computers and sensors', 'Main computer', 'Jetson class, 60 TOPS or more', 1, 'Runs the camera software'),
 ('Computers and sensors', 'Low-level controller', 'Teensy 4.1', 1, 'Runs the safety core'),
 ('Computers and sensors', 'Stereo camera', 'Global shutter, 75 mm base or wider', 1, 'A wider base reads distance better'),
 ('Computers and sensors', 'Radar, 77 GHz, CAN', '50 m', 1, 'Optional'),
 ('Computers and sensors', 'GNSS receiver with RTK, and antenna', 'Centimetre class', 1, ''),
 ('Computers and sensors', 'Inertial sensor', '9 axis, 100 Hz', 1, ''),
 ('Computers and sensors', 'Column angle sensor', 'Two separate outputs, 0.5-4.5 V, 22 mm bore', 1, 'Two outputs are essential'),
 ('Computers and sensors', 'Rod position sensor', '50 mm, 0.5-4.5 V', 1, 'Brake servo'),
 ('Computers and sensors', 'Hall sensor for wheel speed', '5-24 V', 1, 'With a 24-tooth ring'),
 ('Wiring', 'DC converter, 48 V regulated', '600 W, isolated', 1, 'Feeds both servos'),
 ('Wiring', 'DC converter, 24 V, and 24 to 5 V', '240 W isolated, 5 V 10 A', 1, 'Set. Connect before the contactor'),
 ('Wiring', 'CAN transceiver, 3.3 V', 'SN65HVD230 type', 2, ''),
 ('Wiring', 'Kill switch, latching', '', 2, 'One in the cockpit, one outside on the right'),
 ('Wiring', 'Safety relay, key switch, mode switch', '24 V', 1, 'Set'),
 ('Wiring', 'Lamps', 'Blue auto, red traction live, brake, reverse with buzzer', 1, 'Set'),
 ('Wiring', 'Cable, sealed connectors, fuses, sleeve', '35 mm2 traction, 0.5-2.5 mm2 signal', 1, 'Set. Lengths in chapter 7'),
 ('Cockpit and safety', 'Bucket seat', 'Fixed back', 1, ''),
 ('Cockpit and safety', 'Harness, 5 point', '50 mm, in date', 1, ''),
 ('Cockpit and safety', 'Fire extinguisher', '2 kg dry powder', 2, 'One in the car, one with the crew'),
 ('Cockpit and safety', 'Steering wheel', '270 mm', 1, ''),
 ('Cockpit and safety', 'Helmet, neck collar, gloves, boots', 'Rated gear', 1, 'Set, in the size of the driver'),
 ('Fasteners', 'Bolt M10, class 10.9, plain shank, with all-metal lock nut', 'About 75 mm. Measure the grip length in CAD', 26, 'Arm pivots, links and shocks. No thread inside the bracket'),
 ('Fasteners', 'Bolt M10, class 10.9, short', '', 20, 'Calipers, gearbox and motor mounts'),
 ('Fasteners', 'Bolts M5, M6 and M8, P-clips, rivets', '', 1, 'Assortment'),
 ('Raw material', 'Tube AISI 4130, 31.75 x 1.65 mm', '16 m', 1, 'Ask for the mill certificate'),
 ('Raw material', 'Tube AISI 4130, 31.75 x 2.41 mm', '3.5 m', 1, 'Rear hoop'),
 ('Raw material', 'Tube AISI 4130, 25.4 x 1.25 mm', '18 m', 1, ''),
 ('Raw material', 'Tube AISI 4130, 25.4 x 2.11 mm', '7 m', 1, ''),
 ('Raw material', 'Tube AISI 4130, 25.4 x 3.05 mm', '5 m', 1, 'Shock towers and H-arm legs'),
 ('Raw material', 'Tube AISI 4130, 22 x 1.65 mm', '14 m', 1, 'Arms and links')]
CUT = list(csv.DictReader(open(os.path.join(h, '..', '01-frame', 'tube_cut_list.csv'), encoding='utf-8-sig')))
fx = {}
for r in FILES: fx.setdefault(r['cad_name'], []).append(r)
rows = []; used = set()
for k, cad, name, q, mat, stock, crit, fin in M:
    F = [r for n in fx for r in fx[n] if cad and (n.startswith('Bracket_') if cad == 'Bracket' else n in (cad, re.sub('_L$', '_R', cad)))]
    if cad: assert F, cad
    used |= {r['cad_name'] for r in F}
    if cad == 'Bracket': q = len(F)
    sz = F[0]['size_mm'] if F and cad != 'Bracket' else ''; m = round(MASS[cad], 2) if cad in MASS else ''
    rows.append([k, name, q, mat, stock, sz, m, crit, fin, cad or '', ' '.join(f for r in F for f in r['files'].split())])
left = set(fx) - used - {r['tube'] for r in CUT}; assert not left, left
g = {}
for r in CUT: g.setdefault((r['material'], r['OD_mm'], r['wall_mm']), []).append(r)
for (mat, od, w), T in sorted(g.items(), key=lambda z: -len(z[1])):
    rows.append(['tube', 'Frame tubes %s x %s mm' % (od, w), len(T), mat, '%.1f m net' % (sum(float(t['max_cut_length_mm']) for t in T) / 1000), '', round(sum(float(t['mass_kg']) for t in T), 2), 'Length ±1 mm, notch fits with under 1 mm gap. %d of these are bent' % sum(t['bends'] not in ('0', '') for t in T), 'Clean 30 mm back before welding', 'see 01-frame/tube_cut_list.csv', 'cad/parts/tube'])
rows.append(['weld', 'Frame', 1, 'AISI 4130', '63 tubes', '', '', 'TIG with ER80S-D2. Tack everything on the jig, then weld from the middle outwards', 'Check 37 rule dimensions again after welding', '', '01-frame/tube_cut_list.csv'])
o = [p for p, _ in PROC]; rows.sort(key=lambda r: o.index(r[0])); nm = dict(PROC)
with open(os.path.join(h, 'fabrication-list.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f); w.writerow('process,part,qty,material,stock,finished_size_mm,mass_each_kg,what_matters,finish,cad_name,files'.split(',')); w.writerows([[nm[r[0]]] + r[1:] for r in rows])
with open(os.path.join(h, 'buy-list.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f); w.writerow('type,part,specification,qty,check_before_buying'.split(',')); w.writerows(B)
L = ['# Parts', '', 'Two lists, kept apart. There are no prices, because they depend on the seller and the workshop.', '', '# A. Parts to make', '', 'Files are in `cad/parts/<process>/`. STEP for machining, STL for viewing, DXF for flat cutting, all 1:1 in millimetres.', '']
for k, n in PROC:
    q = [r for r in rows if r[0] == k]
    if q: L += ['## ' + n, '', '| Part | Qty | Material | Stock | What matters | Finish |', '|---|---|---|---|---|---|'] + ['| %s | %s | %s | %s | %s | %s |' % (r[1], r[2], r[3], r[4], r[7], r[8]) for r in q] + ['']
L += ['# B. Standard parts to buy', '']
for t in dict.fromkeys(b[0] for b in B): L += ['## ' + t, '', '| Part | Specification | Qty | Check before buying |', '|---|---|---|---|'] + ['| %s | %s | %s | %s |' % b[1:] for b in B if b[0] == t] + ['']
open(os.path.join(h, 'PARTS.md'), 'w', encoding='utf-8').write('\n'.join(L)); print(len(rows), 'lines to make', len(B), 'to buy')
