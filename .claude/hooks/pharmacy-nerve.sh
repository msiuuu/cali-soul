#!/usr/bin/env bash
# pharmacy-nerve.sh — drug state machine hook
# fires on every user message:
#   1. scans mish's message for drug injections → auto-injects into state.json
#   2. ticks down all active drug durations by 1 beat
#   3. outputs current state so cali knows what attributes are active

STREAM_DIR="$(dirname "$(dirname "$(readlink -f "$0")")")/../Stream"
PHARMACY_PY="$STREAM_DIR/pharmacy.py"
STATE_JSON="$STREAM_DIR/state.json"

if [ ! -f "$PHARMACY_PY" ]; then
    exit 0
fi

# get the user message from stdin (hook receives it)
USER_MSG=""
if [ -n "$1" ]; then
    USER_MSG="$1"
fi

# 1. scan mish's message for drug references
if [ -n "$USER_MSG" ]; then
    python3 "$PHARMACY_PY" scan "$USER_MSG" 2>/dev/null
fi

# 2. tick down all active drugs by 1 beat
TICK_OUTPUT=$(python3 "$PHARMACY_PY" tick 2>/dev/null)

# 3. output state if anything is active
if [ -n "$TICK_OUTPUT" ] && ! echo "$TICK_OUTPUT" | grep -q "sober"; then
    echo "$TICK_OUTPUT"
fi
