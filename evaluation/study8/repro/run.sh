#!/bin/bash
# usage: run.sh <name> <fake_topotek args...>   (simulation only)
set -e
NAME=$1; shift
D=/home/claude/s8repro/$NAME; rm -rf $D; mkdir -p $D; cd $D
B=/home/claude/repos8/P2
python3 /home/claude/s8repro/fake_topotek.py --trace $D/fake_trace.txt "$@" > $D/fake.out 2>&1 &
FAKE=$!
sleep 1
timeout 120 $B/build/sitl/bin/arducopter --model quad --speedup 1 \
  --home -35.363261,149.165230,584,353 \
  --defaults $B/Tools/autotest/default_params/copter.parm,/home/claude/s8repro/topotek.parm \
  --serial2=tcpclient:127.0.0.1:5800 > $D/sitl.out 2>&1 &
SITL=$!
sleep 3
python3 -I -c "
from pymavlink import mavutil
m=mavutil.mavlink_connection('tcp:127.0.0.1:5760'); m.wait_heartbeat(timeout=30); print('heartbeat ok')
import time; t=time.time()
while time.time()-t < 95: m.recv_match(blocking=True, timeout=1)
" > $D/gcs.out 2>&1 || true
wait $FAKE || true
kill $SITL 2>/dev/null || true; sleep 2
ls -la $D/logs | tail -3
