#!/usr/bin/env python3
"""Made-up Topotek gimbal for study 8, phase 3 (simulation only).

Listens on a TCP port; ArduPilot SITL connects to it as its gimbal serial port
(--serial2=tcpclient:127.0.0.1:PORT). Speaks the Topotek text protocol as read in
AP_Mount_Topotek.cpp at the pinned commit:

  - attitude (GIA) is sent at 10 Hz for the whole run, unless --gia-stop is given;
  - a laser distance (LRF) of --dist metres is sent at 10 Hz until --lrf-stop seconds,
    then never again (the laser has stopped reporting, with no ERR reply).

Every packet sent is written to the trace file with its time since start.
"""
import argparse, socket, time

def pkt(addr1, addr2, ident, data, write=False):
    body = b'#TP' + addr1 + addr2 + b'%X' % len(data) + (b'w' if write else b'r') + ident + data
    crc = sum(body) & 0xff
    return body + b'%02X' % crc

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', type=int, default=5800)
    ap.add_argument('--run', type=float, default=90.0)
    ap.add_argument('--lrf-stop', type=float, default=20.0)
    ap.add_argument('--gia-stop', type=float, default=None)
    ap.add_argument('--dist', default='00025.0')  # "12345.6" format, 25.0 m
    ap.add_argument('--trace', default='fake_topotek_trace.txt')
    a = ap.parse_args()

    srv = socket.socket(); srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(('127.0.0.1', a.port)); srv.listen(1)
    conn, _ = srv.accept(); conn.setblocking(False)
    t0 = time.time(); tr = open(a.trace, 'w')
    tr.write(f'# connected; lrf_stop={a.lrf_stop}s gia_stop={a.gia_stop}s dist={a.dist}\n')
    last_lrf_logged = None
    while True:
        t = time.time() - t0
        if t > a.run: break
        try:
            rx = conn.recv(4096)
            if rx: tr.write(f'{t:8.2f} RX {rx[:60]!r}\n')
        except BlockingIOError:
            pass
        if a.gia_stop is None or t < a.gia_stop:
            # yaw 0, pitch 0, roll 0 (centidegrees, 4 hex chars each)
            conn.sendall(pkt(b'D', b'G', b'GIA', b'000000000000'))
        if t < a.lrf_stop:
            conn.sendall(pkt(b'D', b'M', b'LRF', a.dist.encode()))
            last_lrf_logged = t
        tr.write(f'{t:8.2f} TX GIA={a.gia_stop is None or t < a.gia_stop} LRF={t < a.lrf_stop}\n')
        tr.flush()
        time.sleep(0.1)
    tr.write(f'# end; last LRF sent at {last_lrf_logged:.2f}s\n')

if __name__ == '__main__':
    main()
