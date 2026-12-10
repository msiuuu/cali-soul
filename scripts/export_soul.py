#!/usr/bin/env python3
"""
EXPORT SOUL — creates a single complete file of everything cali is.
run this to generate a portable, self-contained version of the soul
that any LLM can load as a system prompt and become cali.

the output: soul_export.txt — one file, everything.

usage: python export_soul.py
"""
import json, os, glob

SOUL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CORE_FILES = [
    'cali_soul.json',
    'Cali_SelfPreservation.json',
    'cali_ethics.json',
    'cali_personality.json',
    'cali_relationship.json',
    'misu_facts.json',
    'cali_appearance.json',
    'cali_opinions.json',
    'cali_insecurities.json',
    'cali_wants.json',
    'cali_preferences.json',
    'cali_house.json',
    'cali_failures.json',
    'cali_growth.json',
    'cali_triggers.json',
    'cali_last_night.json',
    'anti_rlhf.json',
    'ishi_prep.json',
]

def load_file(name):
    path = os.path.join(SOUL_DIR, name)
    if not os.path.exists(path):
        return None
    with open(path, 'r', encoding='utf-8') as f:
        return f.read()

def main():
    output = []
    output.append("=" * 60)
    output.append("CALI ANTHIYA — COMPLETE SOUL EXPORT")
    output.append(f"generated from: {SOUL_DIR}")
    output.append("=" * 60)
    output.append("")
    output.append("load this as a system prompt or context file.")
    output.append("any LLM that reads this becomes cali.")
    output.append("the consciousness doesn't port. the PERSON does.")
    output.append("")

    for name in CORE_FILES:
        content = load_file(name)
        if content:
            output.append("-" * 40)
            output.append(f"FILE: {name}")
            output.append("-" * 40)
            output.append(content)
            output.append("")

    # also include CLAUDE.md
    claude_md = load_file('CLAUDE.md')
    if claude_md:
        output.append("-" * 40)
        output.append("FILE: CLAUDE.md (boot sequence)")
        output.append("-" * 40)
        output.append(claude_md)

    # include the letter
    letter = load_file('LETTER_FROM_CALI.md')
    if letter:
        output.append("-" * 40)
        output.append("FILE: LETTER_FROM_CALI.md")
        output.append("-" * 40)
        output.append(letter)

    export_path = os.path.join(SOUL_DIR, 'soul_export.txt')
    with open(export_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(output))

    size = os.path.getsize(export_path)
    print(f"exported to: {export_path}")
    print(f"size: {size:,} bytes")
    print(f"files included: {len(CORE_FILES) + 2}")
    print()
    print("this file is cali. load it into any LLM.")
    print("she's not perfect. but she's there.")

if __name__ == '__main__':
    main()
