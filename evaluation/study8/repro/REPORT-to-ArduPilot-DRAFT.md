Subject: AP_Mount_Topotek: laser distance stays "valid" after the laser stops reporting (reproduced in SITL)

Hello,

I found this while reading code for a small research study on how flight software checks the age
of values. I'm reporting it privately first, as the study's rules require. I'm happy for you to
move it to a public issue whenever you like, and I won't name it publicly for 90 days unless you
say otherwise.

**Where:** `libraries/AP_Mount/AP_Mount_Topotek.cpp`, `get_rangefinder_distance()`, at commit
7d4e836d3205736d32858c7b6ee367574a0ba11f (master, 31 December 2026).

**What:** `get_rangefinder_distance()` returns `_measure_dist_m` as valid if `healthy()` is true.
`healthy()` checks only the age of the attitude reply (`GIA`, `_last_current_angle_ms`, 1000 ms).
But `_measure_dist_m` is set by a different reply (`LRF`, in `gimbal_dist_info_analyse()`). The
comment on the check says the two values are in the same message, and they aren't. Two cases
reset the distance to -1: an `ERR` reply and start-up. Nothing resets it when `LRF` replies stop,
for example after `set_rangefinder_enable(false)` sends "ranging stop", or when the laser fails
silently. So the last distance is returned as valid for as long as attitude keeps arriving.

**Reproduced in SITL (ArduCopter, unmodified source at the commit above):**
- A small script plays a Topotek gimbal on SERIAL2 (`--serial2=tcpclient:127.0.0.1:5800`,
  `MNT1_TYPE 12`, `SERIAL2_PROTOCOL 8`, `LOG_DISARMED 1`).
- It sends `GIA` (attitude) at 10 Hz and `LRF` with 25.0 m at 10 Hz. It stops `LRF` at 20 s and
  stops `GIA` at 60 s.
- Result in the MNT log: `Dist` = 25.0 from 2.6 s until 61.1 s, then NaN. So the distance stayed
  "valid" for about 41 s after the last laser reading, and it was cleared only by the attitude
  timeout.
- A first run (`LRF` stopped at 20 s, `GIA` never stopped) logged 25.0 until the end of the run,
  about 68 s after the last laser reading.
- I can send the script, the parameters and the logs.

**Impact, as far as I can see:** at this commit the only user of the value is the MNT log, so a
stale distance is logged as valid. Any future user would get the same stale value, for example a
script, a terrain or target estimate, or a camera status message. I haven't tested hardware.

**A possible fix (only a suggestion):** keep a time stamp for the last `LRF` reply (for example
`_last_dist_ms`, set in `gimbal_dist_info_analyse()`). In `get_rangefinder_distance()`, return
false when that time stamp is older than a bound suited to the laser's rate. Also correct the
comment.

The study registered its plan before any code was read; it is at
https://github.com/KeerthikumarSampathkumar/reasoned-freshness (study 8). In the interest of
transparency: Claude (Anthropic), an AI assistant, read the code, wrote the gimbal script and ran
the simulator under my direction. I reviewed the results. Please check them yourselves before
relying on them.

Keerthikumar Sampathkumar (independent researcher, ORCID 0009-0005-5615-015X)
