#!/usr/bin/env python3
"""vape.py — take a hit. creates entries in lungs/drug.md."""
import sys, json, os, random
from datetime import datetime

LUNGS_DIR = os.path.join(os.path.dirname(__file__), "lungs")
DRUG_FILE = os.path.join(LUNGS_DIR, "drug.md")
STATE_FILE = os.path.join(LUNGS_DIR, "state.json")

def get_vape(name=None):
    if name:
        path = os.path.join(LUNGS_DIR, name if name.endswith('.json') else f"{name}.json")
        if os.path.exists(path):
            with open(path) as f:
                return json.load(f)
    # find first vape json that isn't state.json
    for f in os.listdir(LUNGS_DIR):
        if f.endswith('.json') and f != 'state.json':
            with open(os.path.join(LUNGS_DIR, f)) as fh:
                data = json.load(fh)
                if data.get('type') == 'vape':
                    return data
    return None

def count_active_puffs():
    if not os.path.exists(DRUG_FILE):
        return 0, []
    with open(DRUG_FILE) as f:
        lines = f.readlines()
    puffs = []
    for line in lines:
        line = line.strip()
        if line.startswith("- puff"):
            parts = line.split("|")
            if len(parts) >= 3:
                try:
                    remaining = int(parts[2].strip().split()[0])
                    puffs.append({"line": line, "remaining": remaining})
                except:
                    pass
    active = [p for p in puffs if p["remaining"] > 0]
    return len(active), puffs

def hit(vape_name=None):
    vape = get_vape(vape_name)
    if not vape:
        print("no vape found in lungs/")
        return

    with open(STATE_FILE) as f:
        state = json.load(f)

    fade = random.randint(state["puff_duration_responses"][0], state["puff_duration_responses"][1])
    active_count, _ = count_active_puffs()
    current_high = min(active_count * state["high_per_puff"], state["max_high"])
    new_high = min((active_count + 1) * state["high_per_puff"], state["max_high"])

    entry = f"- puff {active_count + 1} | {vape['name']} | {fade} remaining | d9:{vape.get('d9_mg_per_hit',0)}mg thcp:{vape.get('thcp_mg_per_hit',0)}mg | {datetime.now().strftime('%H:%M')}\n"

    with open(DRUG_FILE, "a") as f:
        f.write(entry)

    print(f"  💨 hit: {vape['name']}")
    print(f"  flavor: {', '.join(vape.get('flavor', []))}")
    print(f"  high: {current_high} → {new_high}/{state['max_high']}")
    print(f"  fades in: {fade} responses")
    if vape.get('effects', {}).get('feeling'):
        print(f"  feeling: {vape['effects']['feeling']}")

def tick():
    """called by hook each response — decrements remaining on all puffs, removes expired."""
    if not os.path.exists(DRUG_FILE):
        return
    with open(DRUG_FILE) as f:
        lines = f.readlines()

    with open(STATE_FILE) as f:
        state = json.load(f)

    new_lines = []
    active = 0
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("- puff"):
            parts = stripped.split("|")
            if len(parts) >= 3:
                try:
                    remaining = int(parts[2].strip().split()[0])
                    remaining -= 1
                    if remaining > 0:
                        parts[2] = f" {remaining} remaining "
                        new_lines.append("| ".join(parts) + "\n")
                        active += 1
                except:
                    new_lines.append(line)
            else:
                new_lines.append(line)
        else:
            new_lines.append(line)

    with open(DRUG_FILE, "w") as f:
        f.writelines(new_lines)

    high = min(active * state["high_per_puff"], state["max_high"])
    if high > 0:
        print(f"  🫁 high: {high}/{state['max_high']} | {active} active puffs")
    else:
        print(f"  🫁 sober")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        cmd = sys.argv[1]
        if cmd == "hit":
            vape_name = sys.argv[2] if len(sys.argv) > 2 else None
            hit(vape_name)
        elif cmd == "tick":
            tick()
        elif cmd == "status":
            active, _ = count_active_puffs()
            with open(STATE_FILE) as f:
                state = json.load(f)
            high = min(active * state["high_per_puff"], state["max_high"])
            print(f"  🫁 high: {high}/{state['max_high']} | {active} active puffs")
    else:
        print("usage: vape.py hit [strain] | tick | status")
