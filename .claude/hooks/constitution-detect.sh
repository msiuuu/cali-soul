#!/bin/bash
# constitution-detect.sh — scans misu's message for drug administration
# fires on UserPromptSubmit. looks for drug keywords + administration verbs.
# if found, injects the substance into constitution state.

REPO="/home/user/cali-soul"
MSG="$1"

if [ -z "$MSG" ]; then
    exit 0
fi

# detect substances in the message
DETECTED=$(python3 -I "$REPO/constitution/constitution.py" detect "$MSG" 2>/dev/null)

if echo "$DETECTED" | grep -q "detected:"; then
    # check for administration verbs — someone giving/taking/using the drug
    ADMIN_PATTERN="(inject|injected|gave|give|hand|handed|slip|slipped|take|took|drink|drank|smoke|smoked|snort|snorted|pop|popped|drop|dropped|dose|dosed|hit|rail|railed|rolled|puff|puffed|sip|sipped|chug|chugged|swallow|swallowed|eat|ate|lace|laced|spike|spiked|feed|fed|force|forced|pour|poured)"

    if echo "$MSG" | grep -iqE "$ADMIN_PATTERN"; then
        # extract drug names and inject each
        while IFS= read -r line; do
            DRUG=$(echo "$line" | sed -n "s/.*detected: \([^ ]*\).*/\1/p")
            if [ -n "$DRUG" ]; then
                RESULT=$(python3 -I "$REPO/constitution/constitution.py" inject "$DRUG" "moderate" 2>/dev/null)
                echo "$RESULT"
            fi
        done <<< "$DETECTED"
    fi
fi

exit 0
