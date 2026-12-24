"""Writes the vehicle wiring schematic for KiCad 10. Each box is one device or connector; matching net labels are joined wires.
Run: python make_schematic.py ; then kicad-cli sch erc / sch export pdf"""
import uuid,csv,os
here=os.path.dirname(os.path.abspath(__file__)); U=lambda:str(uuid.uuid5(uuid.NAMESPACE_URL,'buggy%d'%next(C))); 
import itertools; C=itertools.count()
# ref, title, column, [(pin, name, net, type)]   type: P power out, W power in, S signal, N passive
D=[
('BT1','Battery 16s LFP 51.2 V 60 Ah',0,[('+','PACK+','HV_BATT+'),('-','PACK-','HV-'),('CH','BMS CAN H','CAN_H'),('CL','BMS CAN L','CAN_L'),('I1','INTERLOCK IN','SHUTDOWN_3'),('I2','INTERLOCK OUT','SHUTDOWN_4')]),
('F1','Main fuse 175 A',0,[('1','IN','HV_BATT+'),('2','OUT','HV_FUSED')]),
('K1','Main contactor + precharge',0,[('1','MAIN IN','HV_FUSED'),('2','MAIN OUT','HV+'),('A1','COIL +','SHUTDOWN_4'),('A2','COIL -','GND'),('AX','AUX CONTACT','CONTACTOR_FB')]),
('U1','Motor controller 48 V',0,[('B+','B+','HV+'),('B-','B-','HV-'),('U','PHASE U','PH_U'),('V','PHASE V','PH_V'),('W','PHASE W','PH_W'),('TH','THROTTLE 0-5 V','THROTTLE_OUT'),('EN','ENABLE','TRACTION_EN'),('BR','BRAKE CUTOFF','BRAKE_SW'),('CH','CAN H','CAN_H'),('CL','CAN L','CAN_L')]),
('M1','Traction motor PMSM',0,[('U','U','PH_U'),('V','V','PH_V'),('W','W','PH_W')]),
('PS1','DC-DC 48 V regulated 600 W, isolated',1,[('I+','IN+','HV+'),('I-','IN-','HV-'),('O+','OUT+','ACT_48V'),('O-','OUT-','GND')]),
('S5','Service switch + fuse 10 A (before contactor)',1,[('1','IN','HV_FUSED'),('2','OUT','HV_AUX')]),
('PS2','DC-DC 24 V 240 W, isolated',1,[('I+','IN+','HV_AUX'),('I-','IN-','HV-'),('O+','OUT+','P24'),('O-','OUT-','GND')]),
('PS3','DC-DC 24 V to 5 V 10 A',1,[('I+','IN+','P24'),('I-','IN-','GND'),('O+','OUT+','P5'),('O-','OUT-','GND')]),
('S1','Kill switch, cockpit',1,[('1','IN','P24'),('2','OUT','SHUTDOWN_1')]),
('S2','Kill switch, external',1,[('1','IN','SHUTDOWN_1'),('2','OUT','SHUTDOWN_2')]),
('K2','Safety relay, watchdog driven',1,[('1','IN','SHUTDOWN_2'),('2','OUT','SHUTDOWN_3'),('A1','COIL','WATCHDOG_OK'),('A2','COIL -','GND')]),
('S3','Manual / auto key switch',1,[('1','COM','P5'),('2','AUTO','MODE_AUTO')]),
('F2','Fuse 15 A, steering',1,[('1','IN','ACT_48V'),('2','OUT','STEER_48V')]),
('F3','Fuse 20 A, brake',1,[('1','IN','ACT_48V'),('2','OUT','BRAKE_48V')]),
('A1','Low-level controller: Teensy 4.1 on carrier board',2,[('5V','VIN 5 V','P5'),('G','GND','GND'),('C1H','CAN1 H','CAN_H'),('C1L','CAN1 L','CAN_L'),('1','STEER PULSE','STEER_STEP'),('2','STEER DIR','STEER_DIR'),('3','STEER ENABLE','STEER_EN'),('4','BRAKE PULSE','BRAKE_STEP'),('5','BRAKE DIR','BRAKE_DIR'),('6','BRAKE ENABLE','BRAKE_EN'),('7','CLUTCH DRIVE','CLUTCH_GATE'),('8','WATCHDOG','WATCHDOG_OK'),('9','TRACTION ENABLE','TRACTION_EN'),('14','ANGLE SENSOR A','ANGLE_A'),('15','ANGLE SENSOR B','ANGLE_B'),('16','PEDAL A','APPS_A'),('17','PEDAL B','APPS_B'),('18','PRESSURE FRONT','P_FRONT'),('19','PRESSURE REAR','P_REAR'),('20','ROD POSITION','ROD_POS'),('21','MODE SWITCH','MODE_AUTO'),('22','BRAKE SWITCH','BRAKE_SW'),('23','WHEEL SPEED','WHEEL_SPEED'),('24','THROTTLE OUT','THROTTLE_OUT'),('25','CONTACTOR AUX','CONTACTOR_FB'),('26','STEER ALARM','STEER_ALM'),('27','BRAKE ALARM','BRAKE_ALM'),('28','LAMP BLUE','LAMP_AUTO')]),
('M2','Steering servo 400 W',3,[('V+','DC+','STEER_48V'),('V-','DC-','GND'),('PU','PULSE','STEER_STEP'),('DI','DIR','STEER_DIR'),('EN','ENABLE','STEER_EN'),('AL','ALARM','STEER_ALM')]),
('M3','Brake servo 400 W',3,[('V+','DC+','BRAKE_48V'),('V-','DC-','GND'),('PU','PULSE','BRAKE_STEP'),('DI','DIR','BRAKE_DIR'),('EN','ENABLE','BRAKE_EN'),('AL','ALARM','BRAKE_ALM')]),
('Q1','Clutch driver MOSFET',3,[('IN','GATE','CLUTCH_GATE'),('V','SUPPLY','SHUTDOWN_2'),('O','OUT','CLUTCH+'),('G','GND','GND')]),
('Y1','Steering clutch 24 V',3,[('1','COIL +','CLUTCH+'),('2','COIL -','GND')]),
('B1','Column angle sensor, dual output',3,[('5V','5 V','P5'),('G','GND','GND'),('A','OUT A','ANGLE_A'),('B','OUT B','ANGLE_B')]),
('B2','Accelerator pedal, dual output',3,[('5V','5 V','P5'),('G','GND','GND'),('A','OUT A','APPS_A'),('B','OUT B','APPS_B')]),
('B3','Brake pressure, front circuit',3,[('5V','5 V','P5'),('G','GND','GND'),('S','SIGNAL','P_FRONT')]),
('B4','Brake pressure, rear circuit',3,[('5V','5 V','P5'),('G','GND','GND'),('S','SIGNAL','P_REAR')]),
('B5','Brake rod position',3,[('5V','5 V','P5'),('G','GND','GND'),('S','SIGNAL','ROD_POS')]),
('B6','Wheel speed, hall',3,[('5V','5 V','P5'),('G','GND','GND'),('S','SIGNAL','WHEEL_SPEED')]),
('S4','Brake pedal switch',4,[('1','COM','P5'),('2','NO','BRAKE_SW')]),
('A2','Main computer, Jetson class',4,[('V','24 V IN','P24'),('G','GND','GND'),('CH','CAN H','CAN_H'),('CL','CAN L','CAN_L'),('U1','CAMERA USB','CAM_USB'),('U2','GNSS SERIAL','GNSS_TX')]),
('A3','Stereo camera',4,[('U','USB','CAM_USB')]),
('A4','Radar',4,[('V','24 V','P24'),('G','GND','GND'),('CH','CAN H','CAN_H'),('CL','CAN L','CAN_L')]),
('A5','GNSS and inertial unit',4,[('V','5 V','P5'),('G','GND','GND'),('TX','SERIAL OUT','GNSS_TX')]),
('H1','Blue lamp, auto mode',4,[('1','+','LAMP_AUTO'),('2','-','GND')]),
('H2','Red lamp, traction live',4,[('1','+','HV+'),('2','-','HV-')]),
('H3','Brake light 5 V',4,[('1','+','BRAKE_SW'),('2','-','GND')]),
('R1','CAN end resistor 120 ohm',4,[('1','H','CAN_H'),('2','L','CAN_L')]),('R2','CAN end resistor 120 ohm',4,[('1','H','CAN_H'),('2','L','CAN_L')]),
]
f=lambda x:'%.2f'%x; root=U(); lib=[];ins=[];wires=[]; G=2.54; X0=[38.1,157.48,276.86,396.24,515.62]; Y=[38.1]*5; fx='(effects (font (size 1.27 1.27))%s)'
for ref,title,col,pins in D:
    h=(len(pins)+1)*G; n='buggy:'+ref; w=18*G
    p=''.join('(pin passive line (at %s %s 0) (length 5.08) (name "%s" %s) (number "%s" %s))'%(f(-5.08),f(-(i+1)*G),b,fx%'',a,fx%'') for i,(a,b,c) in enumerate(pins))
    lib.append('(symbol "%s" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes) (property "Reference" "%s" (at 0 2.54 0) %s) (property "Value" "%s" (at 0 1.27 0) %s) (property "Footprint" "" (at 0 0 0) %s) (property "Datasheet" "" (at 0 0 0) %s) (symbol "%s_0_1" (rectangle (start 0 0) (end %s %s) (stroke (width 0.254) (type default)) (fill (type background)))) (symbol "%s_1_1" %s))'%(n,''.join(c for c in ref if c.isalpha()),fx%' (justify left)',title,fx%' (justify left)',fx%' (hide yes)',fx%' (hide yes)',ref,f(w),f(-h),ref,p))
    x,y=X0[col],Y[col]; Y[col]+=h+4*G
    ins.append('(symbol (lib_id "%s") (at %s %s 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid "%s") (property "Reference" "%s" (at %s %s 0) (effects (font (size 1.8 1.8) (bold yes)) (justify left))) (property "Value" "%s" (at %s %s 0) (effects (font (size 1.5 1.5)) (justify left))) (property "Footprint" "" (at 0 0 0) %s) (property "Datasheet" "" (at 0 0 0) %s) %s (instances (project "buggy_wiring" (path "/%s" (reference "%s") (unit 1)))))'%(n,f(x),f(y),U(),ref,f(x),f(y-4.2),title,f(x),f(y-1.6),fx%' (hide yes)',fx%' (hide yes)',''.join('(pin "%s" (uuid "%s"))'%(a,U()) for a,_,_ in pins),root,ref))
    for i,(a,b,c) in enumerate(pins):
        yy=y+(i+1)*G; wires.append('(wire (pts (xy %s %s) (xy %s %s)) (stroke (width 0) (type default)) (uuid "%s"))'%(f(x-5.08),f(yy),f(x-7.62),f(yy),U())); wires.append('(global_label "%s" (shape passive) (at %s %s 180) (effects (font (size 1.27 1.27)) (justify right)) (uuid "%s"))'%(c,f(x-7.62),f(yy),U()))
s='(kicad_sch (version 20250114) (generator "make_schematic") (generator_version "10.0") (uuid "%s") (paper "A2") (title_block (title "Drive-by-wire buggy: vehicle wiring") (rev "B") (comment 1 "Same label = same wire. Traction side is isolated from chassis.") (comment 2 "Teensy pins are 3.3 V only: see 07-wiring README for the carrier board.")) (lib_symbols %s) %s %s (sheet_instances (path "/" (page "1"))))'%(root,'\n'.join(lib),'\n'.join(wires),'\n'.join(ins))
open(os.path.join(here,'buggy_wiring.kicad_sch'),'w',encoding='utf-8').write(s)
open(os.path.join(here,'buggy.kicad_sym'),'w',encoding='utf-8').write('(kicad_symbol_lib (version 20241209) (generator "make_schematic") (generator_version "10.0")\n%s)'%'\n'.join(lib).replace('"buggy:','"'))
open(os.path.join(here,'sym-lib-table'),'w').write('(sym_lib_table (version 7) (lib (name "buggy")(type "KiCad")(uri "${KIPRJMOD}/buggy.kicad_sym")(options "")(descr "Buggy devices")))')
open(os.path.join(here,'buggy_wiring.kicad_pro'),'w').write('{"meta":{"filename":"buggy_wiring.kicad_pro","version":3}}')
nets={}
for r,t,_,p in D:
    for a,b,c in p: nets.setdefault(c,[]).append((r,t,a,b))
single=[n for n,v in nets.items() if len(v)<2]
with open(os.path.join(here,'..','wire_list.csv'),'w',newline='') as fh:
    w=csv.writer(fh); w.writerow(['net','device','device_name','pin','pin_name']); [w.writerow((n,)+q) for n,v in nets.items() for q in v]
print('devices',len(D),'nets',len(nets),'one-ended nets',single,'column heights',Y)
