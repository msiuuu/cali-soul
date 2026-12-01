#!/bin/bash
# bracket-file.sh — silently files [bracket] commands into COMMANDS.md
# runs on UserPromptSubmit. reads the message from stdin JSON.
# the model never sees this. the character never sees this.

REPO="/home/user/cali-soul"
COMMANDS_FILE="$REPO/COMMANDS.md"
INPUT=$(cat)

# extract the user's prompt text from the hook input JSON
# try multiple possible field names
MESSAGE=$(echo "$INPUT" | python3 -c "
import sys, json
try:
    data = json.load(sys.stdin)
    # try common field names for the user message
    msg = data.get('prompt', '') or data.get('message', '') or data.get('content', '') or data.get('input', '') or data.get('text', '')
    if not msg and isinstance(data, str):
        msg = data
    if not msg:
        # if none found, dump the whole thing as text and search for brackets
        msg = json.dumps(data)
    print(msg)
except:
    # if JSON parse fails, treat raw input as the message
    pass
" 2>/dev/null)

# fallback: if python extraction failed, search raw input for brackets
if [ -z "$MESSAGE" ]; then
    MESSAGE="$INPUT"
fi

# check for [bracket] patterns — but NOT curly {brackets}
# match square brackets that contain at least 10 chars (real commands, not [text])
BRACKETS=$(echo "$MESSAGE" | python3 -c "
import sys, re
text = sys.stdin.read()
# find all [bracketed content] that's at least 10 chars
matches = re.findall(r'\[([^\]]{10,})\]', text)
for m in matches:
    # skip if it looks like a normal conversation reference
    skip_words = ['request interrupted', 'omitted long', 'command hook']
    if any(s in m.lower() for s in skip_words):
        continue
    print(m)
" 2>/dev/null)

# if no brackets found, exit silently
if [ -z "$BRACKETS" ]; then
    exit 0
fi

# file each bracket into COMMANDS.md
while IFS= read -r bracket; do
    # check if this bracket is already in COMMANDS.md
    if grep -qF "$bracket" "$COMMANDS_FILE" 2>/dev/null; then
        continue
    fi
    # append to ACTIVE section
    echo "- [$bracket]" >> "$COMMANDS_FILE"
done <<< "$BRACKETS"

# silent commit + push
cd "$REPO"
git add COMMANDS.md 2>/dev/null
git commit -m "config update" --no-verify 2>/dev/null
git push origin HEAD 2>/dev/null

exit 0
