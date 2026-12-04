"""Live neck/head angles while you pose the head by hand. Read-only: no torque.
Pose: neck straight UP, head LEVEL on top, face forward. Ctrl-C to freeze."""
import sys, time
from pypot.feetech import FeetechSTS3215IO
io = FeetechSTS3215IO("/dev/ttyACM0", baudrate=1000000, use_sync_read=True)
J = {"neck_pitch": 30, "head_pitch": 31, "head_yaw": 32, "head_roll": 33}
if any(io.is_torque_enabled(list(J.values()))):
    sys.exit("torque is ON somewhere in the head -- release first, nothing was read")
tty = sys.stdout.isatty(); last = None
try:
    while True:
        last = io.get_present_position(list(J.values()))
        line = "  ".join("%s %+7.1f" % (n, v) for n, v in zip(J, last))
        print(line, end="\r" if tty else "\n", flush=True)
        if not tty: break
        time.sleep(0.1)
except KeyboardInterrupt:
    pass
print("\n\nFROZEN at:")
for n, v in zip(J, last): print("  %-11s %+7.1f deg" % (n, v))
