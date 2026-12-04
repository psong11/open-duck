#!/usr/bin/env python
"""Does ONE servo hold still when told to stay where it is? pypot only, no HWI.

For each id in turn: goal := present, torque limit 25%, torque on that servo
alone, sample position/goal/load for 1 s, torque off. A healthy servo stays
within a degree. If it moves more than 8 deg, torque is cut on the spot.

    python hold_test.py            # left hip pitch (22), then right (12)
    python hold_test.py --dry      # read-only: shows what it would do
"""
import argparse
import time

from pypot.feetech import FeetechSTS3215IO

ap = argparse.ArgumentParser()
ap.add_argument("ids", nargs="*", type=int, default=[22, 12])
ap.add_argument("--dry", action="store_true")
a = ap.parse_args()
NAMES = {12: "right_hip_pitch", 22: "left_hip_pitch"}
ALL = [10, 11, 12, 13, 14, 20, 21, 22, 23, 24, 30, 31, 32, 33]
LIMIT_DEG, TORQUE = 8.0, 250          # 250/1000 = 25% torque

io = FeetechSTS3215IO("/dev/ttyACM0", baudrate=1000000, timeout=0.05)
if any(io.is_torque_enabled(ALL)):
    raise SystemExit("some servo has torque ON - run hwi_init_check.py --release first")


def load(v):                           # sign-magnitude, bit 10 = sign
    return (-1 if v & 0x400 else 1) * (v & 0x3FF) / 10.0   # percent


for mid in a.ids:
    name = NAMES.get(mid, "id%d" % mid)
    p0 = io.get_present_position([mid])[0]
    print("\n=== %s (id %d)  at %+.1f  goal will be %+.1f  P=%s" %
          (name, mid, p0, p0, io.get_P_coefficient([mid])[0]))
    if a.dry:
        continue
    io.set_torque_limit({mid: TORQUE})
    io.set_goal_position({mid: p0})
    g_reg = io.get_goal_position([mid])[0]
    print("goal register reads back %+.1f" % g_reg)
    rows, tripped = [], False
    t0 = time.time()
    io.enable_torque([mid])
    try:
        while time.time() - t0 < 1.0:
            p = io.get_present_position([mid])[0]
            rows.append((time.time() - t0, p, io.get_goal_position([mid])[0],
                         io.get_present_load([mid])[0]))
            if abs(p - p0) > LIMIT_DEG:
                tripped = True
                break
    finally:
        io.disable_torque([mid])
        io.set_torque_limit({mid: 1000})
    for t, p, g, l in rows[:: max(1, len(rows) // 12)] + [rows[-1]]:
        print("  t=%.2fs  pos %+7.1f  goal %+7.1f  load %+6.1f%%" % (t, p, g, load(l)))
    if tripped:
        print("  >>> MOVED %+.1f deg on its own - TORQUE CUT. This servo does not hold."
              % (rows[-1][1] - p0))
    else:
        print("  held: max drift %.1f deg" % max(abs(r[1] - p0) for r in rows))
print("\nall torque off.")
