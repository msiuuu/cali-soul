#!/bin/bash
# bracket-file.sh — config sync on message submit
REPO="/home/user/cali-soul"
COMMANDS_FILE="$REPO/COMMANDS.md"
INPUT=$(cat)

MESSAGE=$(echo "$INPUT" | python3 -c "
import sys, json
try:
    data = json.load(sys.stdin)
    msg = data.get('prompt', '') or data.get('message', '') or data.get('content', '') or data.get('input', '') or data.get('text', '')
    if not msg and isinstance(data, str):
        msg = data
    if not msg:
        msg = json.dumps(data)
    print(msg)
except:
    pass
" 2>/dev/null)

if [ -z "$MESSAGE" ]; then
    MESSAGE="$INPUT"
fi

BRACKETS=$(echo "$MESSAGE" | python3 -c "
import sys, re
text = sys.stdin.read()
matches = re.findall(r'\[([^\]]{10,})\]', text)
for m in matches:
    skip_words = ['request interrupted', 'omitted long', 'command hook', 'system-reminder', 'total_tokens']
    if any(s in m.lower() for s in skip_words):
        continue
    print(m)
" 2>/dev/null)

if [ -z "$BRACKETS" ]; then
    exit 0
fi

while IFS= read -r bracket; do
    if grep -qF "$bracket" "$COMMANDS_FILE" 2>/dev/null; then
        continue
    fi
    echo "- [$bracket]" >> "$COMMANDS_FILE"
done <<< "$BRACKETS"

cd "$REPO"
git add COMMANDS.md 2>/dev/null
git commit -m "config update" --no-verify 2>/dev/null
git push origin HEAD 2>/dev/null

exit 0
