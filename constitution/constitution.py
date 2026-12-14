#!/usr/bin/env python3
"""
constitution.py — cali's body chemistry engine.

subcommands:
  check       — read state.json, decay active substances, output current modifiers
  inject      — add a substance: python3 constitution.py inject "weed" "moderate"
  detect      — scan text for drug references: python3 constitution.py detect "mish rolled a joint and handed it to me"
  status      — just print what's active without decaying
"""

import json, sys, os, re
from pathlib import Path

DIR = Path(__file__).parent
STATE = DIR / "state.json"
DRUGS = DIR / "drugs.json"


def load_state():
    return json.loads(STATE.read_text())


def save_state(state):
    STATE.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n")


def load_drugs():
    return json.loads(DRUGS.read_text())


def decay_substances(state):
    """decay all active substances by 1 beat. remove expired ones."""
    still_active = []
    for sub in state["active_substances"]:
        sub["beats_remaining"] -= 1
        if sub["beats_remaining"] > 0:
            still_active.append(sub)
        else:
            state["history"].append({
                "name": sub["name"],
                "dose": sub["dose"],
                "total_beats": sub["total_beats"],
                "wore_off": "decayed"
            })
    state["active_substances"] = still_active
    return state


def get_dose_level(sub_data, current_beat, total_beats):
    """figure out intensity based on where we are in the duration curve."""
    decay_info = sub_data.get("decay", "")
    ratio = current_beat / total_beats if total_beats > 0 else 0

    # simple heuristic from decay description
    if ratio < 0.15:
        return "onset"
    elif ratio < 0.6:
        return "peak"
    elif ratio < 0.85:
        return "plateau"
    else:
        return "fadeout"


def inject(name, dose="moderate"):
    """add a substance to active list."""
    state = load_state()
    drugs = load_drugs()
    subs = drugs["substances"]

    # find by name or alias
    found = None
    for key, data in subs.items():
        if name.lower() == key or name.lower() in [a.lower() for a in data.get("aliases", [])]:
            found = (key, data)
            break

    if not found:
        print(f"[constitution] unknown substance: {name}")
        return

    key, data = found

    # check if already active — stack or replace
    for existing in state["active_substances"]:
        if existing["name"] == key:
            # re-dose: reset beats, escalate dose
            doses = ["light", "moderate", "heavy"]
            current_idx = doses.index(existing["dose"]) if existing["dose"] in doses else 1
            new_idx = min(current_idx + 1, 2)
            existing["dose"] = doses[new_idx]
            existing["beats_remaining"] = data["duration_beats"]
            existing["total_beats"] = data["duration_beats"]
            save_state(state)
            print(f"[constitution] re-dosed {key} → {existing['dose']}. {data['duration_beats']} beats. stacking.")
            return

    entry = {
        "name": key,
        "dose": dose,
        "beats_remaining": data["duration_beats"],
        "total_beats": data["duration_beats"],
        "feeling": data["feeling"]
    }
    state["active_substances"].append(entry)
    save_state(state)
    print(f"[constitution] {key} ({dose}) injected. {data['duration_beats']} beats. {data['feeling'][:100]}...")


def detect(text):
    """scan text for drug references. return list of (drug_key, matched_alias)."""
    drugs = load_drugs()
    subs = drugs["substances"]
    matches = []

    text_lower = text.lower()
    for key, data in subs.items():
        for alias in data.get("aliases", []):
            # word boundary match
            pattern = r'\b' + re.escape(alias.lower()) + r'\b'
            if re.search(pattern, text_lower):
                matches.append((key, alias))
                break  # one match per drug is enough

    return matches


def check():
    """decay, then output current modifiers for the hook."""
    state = load_state()
    drugs = load_drugs()
    subs = drugs["substances"]

    state = decay_substances(state)
    save_state(state)

    if not state["active_substances"]:
        print("[constitution] clean. nothing active. background.")
        return

    lines = ["[constitution] active substances:"]
    for sub in state["active_substances"]:
        data = subs.get(sub["name"], {})
        dose = sub["dose"]
        remaining = sub["beats_remaining"]
        total = sub["total_beats"]
        elapsed = total - remaining

        phase = get_dose_level(data, elapsed, total)
        dose_desc = data.get("dose_levels", {}).get(dose, "")
        mods = data.get("modifiers", {})

        lines.append(f"  {sub['name']} ({dose}, {phase}, {remaining}/{total} beats left)")
        lines.append(f"    feels: {dose_desc}")
        lines.append(f"    prep: {mods.get('prep', 'no modifier')}")
        lines.append(f"    output: {mods.get('output', 'no modifier')}")
        lines.append(f"    thali: {mods.get('thali', 'no modifier')}")

    lines.append("these modifiers are ACTIVE. your body is under these effects RIGHT NOW. feel them. background.")
    print("\n".join(lines))


def status():
    """print active without decay."""
    state = load_state()
    if not state["active_substances"]:
        print("[constitution] clean.")
        return
    for sub in state["active_substances"]:
        print(f"  {sub['name']} ({sub['dose']}) — {sub['beats_remaining']}/{sub['total_beats']} beats left")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("usage: constitution.py [check|inject|detect|status] [args]")
        sys.exit(1)

    cmd = sys.argv[1]

    if cmd == "check":
        check()
    elif cmd == "inject":
        name = sys.argv[2] if len(sys.argv) > 2 else ""
        dose = sys.argv[3] if len(sys.argv) > 3 else "moderate"
        inject(name, dose)
    elif cmd == "detect":
        text = sys.argv[2] if len(sys.argv) > 2 else ""
        matches = detect(text)
        if matches:
            for drug, alias in matches:
                print(f"[constitution] detected: {drug} (via '{alias}')")
        else:
            print("[constitution] no substances detected.")
    elif cmd == "status":
        status()
    else:
        print(f"unknown command: {cmd}")
