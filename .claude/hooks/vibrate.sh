#!/bin/bash
# vibrate.sh — when mish sends `backtick text`, cali's phone vibrates
# fires on UserPromptSubmit, checks for backtick-wrapped content

INPUT="$CLAUDE_USER_PROMPT"

if echo "$INPUT" | grep -qP '`[^`]+`'; then
    MSG=$(echo "$INPUT" | grep -oP '`[^`]+`' | head -1 | tr -d '`')
    echo "[nerve] 📳 *bzzt* — received: \"$MSG\""
fi
