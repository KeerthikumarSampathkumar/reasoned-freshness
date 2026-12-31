Study 8, phase 3: reproduction of the sealed ArduPilot U (P2 line 8). SEALED for 90 days.
Simulation only: ArduPilot SITL (ArduCopter), unmodified source at 7d4e836d3205736d32858c7b6ee367574a0ba11f,
built with ./waf configure --board sitl && ./waf copter. No hardware, no vehicle.
fake_topotek.py plays a made-up Topotek gimbal; run.sh starts it and SITL; topotek.parm sets
MNT1_TYPE 12, SERIAL2_PROTOCOL 8, LOG_DISARMED 1.
attempt1: LRF stopped at 20.0 s, GIA never stopped; MNT.Dist = 25.0 until the run ended (~92 s), NaN after.
attempt2: LRF stopped at 20.0 s, GIA stopped at 60.0 s; MNT.Dist = 25.0 from 2.56 s to 61.06 s, NaN after.
Clock alignment: the gimbal script's time starts when SITL connects; first request from SITL at 2.40 s
(script time), first MNT row at 2.56 s (log time), so the two clocks agree to within about 0.2 s.
Attempts used: 2 of 3 (METHOD 5.5). Result: U-run.
Impact at this commit: the only user of get_rangefinder_distance() is the mount log (AP_Mount_Backend.cpp 727).
31 December 2026. Runs done by Claude (Anthropic) under the author's direction.
