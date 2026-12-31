# Study 8: reproductions (phase 3)

31 December 2026, after the full read was committed (`FULLREAD.md`, `sites.csv`, commit `f3235a8`).

| U sites | Attempts used (limit 3 each) | Reproduced (U-run) | Not reproduced (stays U) |
|---|---|---|---|
| 1 (ArduPilot, sealed) | 2 | **1** | 0 |

**How (METHOD 5.5):** ArduPilot's own simulator (SITL, ArduCopter), built in the author's workspace
from the **unmodified source at the pinned commit**, connected to a small made-up device script that
creates the two-time situation. Simulation only: no hardware, no vehicle. The second attempt was a
control run, made to check that the stale value ends exactly when the sealed scenario says it should.

**Sealed:** the scenario, the script, the parameters, the logs and the draft report are in a sealed
package (METHOD 5.6). Until the seal ends, only this note and the hash of the package's file list
are public:

`FILES.sha256` of the sealed package: `c1f67d2581d6518ee0e4da9d8e8cdfd6a32ed57b7e361f887ed29d24425e0a96`

**Report:** private first. ArduPilot's published security page sends reports to public GitHub
issues and has no private channel, so METHOD 5.6's fallback applies: a private maintainer contact.
The date it is sent, and any reply, will be recorded in `RESULTS.md`. The 90 days run from the
date it is sent.

**Severity, stated now so it is not overclaimed later:** the reproduction shows a stale value
reported as valid. As far as the code read shows, at the pinned commit nothing that steers the
vehicle uses it. The details are sealed with the record.

Written with the help of Claude (Anthropic), an AI assistant, under the author's direction: the
AI wrote the device script and ran the simulator; the author reviewed the results.

## Update (31 December 2026): reported publicly, seal ended (Amendment 3)

ArduPilot's published security policy (`.github/SECURITY.md`) has no private channel and asks for
public issues; by its definition this issue is a correctness bug, not a vulnerability. Under
Amendment 3 the issue was reported on ArduPilot's public issue tracker (link and date in
`RESULTS.md`). The sealed files are now published unchanged: `sealed_feasibility_P2.csv`,
`sealed_sites_P2.csv` and `repro/`. The site is ArduPilot `libraries/AP_Mount/AP_Mount_Topotek.cpp`,
`get_rangefinder_distance()`. At the pinned commit the only user of the value is the mount log.
