#!/bin/bash
# Run job files one after another (run106.py, par 3). QUEUE: lines "JOBS.txt OUT.jsonl"; the file is re-read after each
# entry so entries appended while it runs are taken too; it exits when no entry is left.
#   bash queue106.sh SCRATCH QUEUE
W=$1
Q=$2
E=$(cd "$(dirname "$0")" && pwd)
i=1
while true; do
  line=$(sed -n "${i}p" "$Q")
  [ -z "$line" ] && break
  set -- $line
  echo "== $(date +%T) $1 -> $2"
  python3 -I "$E/run106.py" "$W" "$1" "$2" --par 3
  i=$((i + 1))
done
echo "== $(date +%T) queue done"
