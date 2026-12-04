"""Which way do the hip pitch servos face NOW? Read-only: no torque, nothing moves.

Two poses, held by hand:
  1. both thighs hanging STRAIGHT DOWN (in line with the torso)
  2. both thighs swung FORWARD ~30 deg (knees toward his face)

The CHANGE between the two tells the direction, so it works even if the zero
moved. Design (MuJoCo, robot faces +x): a FORWARD thigh is POSITIVE on the left
hip and NEGATIVE on the right. The init crouch swings both thighs BACK 36 deg
(left -0.63 rad, right +0.635 rad) - knees behind the hips, bird-style.
"""
import json, math, os, sys
from pypot.feetech import FeetechSTS3215IO
io = FeetechSTS3215IO("/dev/ttyACM0", baudrate=1000000, use_sync_read=True)
HIPS = {"left_hip_pitch": (22, +1.0), "right_hip_pitch": (12, -1.0)}  # id, design sign of FORWARD
ids = [v[0] for v in HIPS.values()]
if any(io.is_torque_enabled(ids)):
    sys.exit("torque is ON on a hip -- release first. Nothing was read.")
cfg = json.load(open(os.path.expanduser("~/duck_config.json")))
cur = cfg.get("joints_directions", {})

def grab(prompt):
    input(prompt)
    return dict(zip(HIPS, io.get_present_position(ids)))

a = grab("\n1) Hold BOTH thighs hanging STRAIGHT DOWN, then press Enter... ")
print("   " + "   ".join("%s %+.1f" % (k, v) for k, v in a.items()))
b = grab("2) Now swing BOTH thighs FORWARD ~30 deg (knees toward his face), Enter... ")
print("   " + "   ".join("%s %+.1f" % (k, v) for k, v in b.items()))

print("\n%-16s %9s %9s %8s %8s %8s" % ("hip", "straight", "forward", "change", "config", "NEEDS"))
verdict = {}
for k, (_, fwd) in HIPS.items():
    d = b[k] - a[k]
    if abs(d) < 10:
        print("%-16s %9.1f %9.1f %8.1f   moved <10 deg -- redo pose 2 bigger" % (k, a[k], b[k], d)); continue
    need = math.copysign(1.0, d) * fwd
    verdict[k] = need
    print("%-16s %9.1f %9.1f %8.1f %8.0f %8.0f%s" % (k, a[k], b[k], d, cur.get(k, 1.0), need,
          "" if need == cur.get(k, 1.0) else "   <-- CONFIG IS NOW WRONG"))
print()
if len(verdict) < 2:
    print("INCONCLUSIVE - run again with a bigger forward swing.")
elif all(verdict[k] == cur.get(k, 1.0) for k in verdict):
    print("CONFIG MATCHES THE HARDWARE. Safe to stand as-is.")
else:
    print("CONFIG DOES NOT MATCH THE HARDWARE. Do NOT stand until joints_directions is updated.")
print("straight-down readings are the hip zeros: within ~5 deg of 0 = offsets survived the swap.")
