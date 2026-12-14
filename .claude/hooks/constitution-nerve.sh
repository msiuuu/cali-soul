#!/bin/bash
# constitution-nerve.sh — reads active substances and outputs modifiers
# fires on UserPromptSubmit. decays by 1 beat each message.
# outputs current effects for prep/output/thali to live in.

REPO="/home/user/cali-soul"

python3 -I "$REPO/constitution/constitution.py" check 2>/dev/null

exit 0
