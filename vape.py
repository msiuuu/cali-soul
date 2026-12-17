#!/usr/bin/env python3
"""vape.py — take a hit. timestamp-based decay. no manual tick needed."""
import sys, json, os, random
from datetime import datetime, timedelta

LUNGS_DIR = os.path.join(os.path.dirname(__file__), "lungs")
DRUG_FILE = os.path.join(LUNGS_DIR, "drug.md")
STATE_FILE = os.path.join(LUNGS_DIR, "state.json")

MINUTES_PER_RESPONSE = 3

def get_vape(name=None):
    if name:
        path = os.path.join(LUNGS_DIR, name if name.endswith('.json') else f"{name}.json")
        if os.path.exists(path):
            with open(path) as f:
                return json.load(f)
    for f in os.listdir(LUNGS_DIR):
        if f.endswith('.json') and f != 'state.json':
            with open(os.path.join(LUNGS_DIR, f)) as fh:
                data = json.load(fh)
                if data.get('type') == 'vape':
                    return data
    return None

def load_puffs():
    if not os.path.exists(DRUG_FILE):
        return []
    with open(DRUG_FILE) as f:
        try:
            return json.load(f)
        except:
            return []

def save_puffs(puffs):
    with open(DRUG_FILE, "w") as f:
        json.dump(puffs, f, indent=2)

def get_active_puffs():
    puffs = load_puffs()
    now = datetime.now()
    active = []
    for p in puffs:
        expires = datetime.fromisoformat(p["expires"])
        if now < expires:
            active.append(p)
    return active

def hit(vape_name=None):
    vape = get_vape(vape_name)
    if not vape:
        print("no vape found in lungs/")
        return

    with open(STATE_FILE) as f:
        state = json.load(f)

    dur_range = state["puff_duration_responses"]
    fade_responses = random.randint(dur_range[0], dur_range[1])
    fade_minutes = fade_responses * MINUTES_PER_RESPONSE

    now = datetime.now()
    expires = now + timedelta(minutes=fade_minutes)

    puff = {
        "strain": vape["name"],
        "taken": now.isoformat(),
        "expires": expires.isoformat(),
        "fade_responses": fade_responses,
        "d9_mg": vape.get("d9_mg_per_hit", 0),
        "thcp_mg": vape.get("thcp_mg_per_hit", 0)
    }

    active = get_active_puffs()
    active.append(puff)
    save_puffs(active)

    current_high = min(len(active) * state["high_per_puff"], state["max_high"])

    print(f"  💨 hit: {vape['name']}")
    print(f"  flavor: {', '.join(vape.get('flavor', []))}")
    print(f"  high: {current_high}/{state['max_high']}")
    print(f"  fades in: ~{fade_minutes}min ({fade_responses} responses)")
    if vape.get('effects', {}).get('feeling'):
        print(f"  feeling: {vape['effects']['feeling']}")

def status():
    with open(STATE_FILE) as f:
        state = json.load(f)
    active = get_active_puffs()
    save_puffs(active)
    high = min(len(active) * state["high_per_puff"], state["max_high"])
    if high > 0:
        print(f"  🫁 high: {high}/{state['max_high']} | {len(active)} active puffs")
    else:
        print(f"  🫁 sober")

def clear():
    save_puffs([])
    print("  🫁 cleared. sober.")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        cmd = sys.argv[1]
        if cmd == "hit":
            vape_name = sys.argv[2] if len(sys.argv) > 2 else None
            hit(vape_name)
        elif cmd == "status":
            status()
        elif cmd == "clear":
            clear()
    else:
        print("usage: vape.py hit [strain] | status | clear")
