#!/bin/bash
set -euo pipefail
# PID files belong to this container, never to HDFS or PostgreSQL storage.
export HIVESERVER2_PID_DIR=/tmp/prime-hive-pids
mkdir -p "$HIVESERVER2_PID_DIR"
rm -f "$HIVESERVER2_PID_DIR/hiveserver2.pid"
exec /entrypoint.sh "$@"

