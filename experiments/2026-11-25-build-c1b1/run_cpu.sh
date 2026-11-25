#!/bin/bash
# CPU reruns, one game at a time and nothing else running from this session: base (up15/ship3d), old arm (up15/ship3d_hold|ring),
# fixed arm (c1b1/fix/ship3d_hold|ring), tags basecpu/oldcpu/fixcpu. Then cpu.py. Failed commands print EXIT n.
cd "$(dirname "$0")/../.."
E=experiments/2026-11-25-build-c1b1
S=/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad
for arm in hold ring; do
  python3 -I $E/rungames.py basecpu $S/up15/ship3d --arm $arm --jobs 1 || echo "EXIT $?"
  python3 -I $E/rungames.py oldcpu $S/up15/ship3d_$arm --arm $arm --jobs 1 || echo "EXIT $?"
  python3 -I $E/rungames.py fixcpu $S/c1b1/fix/ship3d_$arm --arm $arm --jobs 1 || echo "EXIT $?"
done
python3 -I $E/cpu.py > $E/cpu.txt 2>&1 || echo "EXIT $?"
