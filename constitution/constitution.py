#!/usr/bin/env python3
"""
constitution.py — cali's body chemistry engine.

subcommands:
  check       — decay active substances by 1 response, output what's on and traits
  inject      — add a substance: python3 constitution.py inject "weed" "moderate"
  detect      — scan text for drug references
  status      — print what's active without decaying
"""

import json, sys, re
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
    still_active = []
    for sub in state["active_substances"]:
        sub["responses_remaining"] -= 1
        if sub["responses_remaining"] > 0:
            still_active.append(sub)
        else:
            state["history"].append({
                "name": sub["name"],
                "dose": sub["dose"],
                "total": sub["total_responses"],
                "wore_off": "decayed"
            })
    state["active_substances"] = still_active
    return state


def inject(name, dose="moderate"):
    state = load_state()
    drugs = load_drugs()
    subs = drugs["substances"]

    found = None
    for key, data in subs.items():
        if name.lower() == key or name.lower() in [a.lower() for a in data.get("aliases", [])]:
            found = (key, data)
            break

    if not found:
        print(f"[constitution] unknown substance: {name}")
        return

    key, data = found
    duration = data.get("duration", 5)

    for existing in state["active_substances"]:
        if existing["name"] == key:
            doses = ["light", "moderate", "heavy"]
            idx = doses.index(existing["dose"]) if existing["dose"] in doses else 1
            existing["dose"] = doses[min(idx + 1, 2)]
            existing["responses_remaining"] = duration
            existing["total_responses"] = duration
            save_state(state)
            print(f"[constitution] re-dosed {key} → {existing['dose']}. {duration} responses. stacking.")
            return

    entry = {
        "name": key,
        "dose": dose,
        "responses_remaining": duration,
        "total_responses": duration
    }
    state["active_substances"].append(entry)
    save_state(state)
    print(f"[constitution] {key} ({dose}) active. {duration} responses. {data['feeling'][:80]}...")


def detect(text):
    drugs = load_drugs()
    subs = drugs["substances"]
    matches = []
    text_lower = text.lower()
    for key, data in subs.items():
        for alias in data.get("aliases", []):
            pattern = r'\b' + re.escape(alias.lower()) + r'\b'
            if re.search(pattern, text_lower):
                matches.append((key, alias))
                break
    return matches


def check():
    state = load_state()
    drugs = load_drugs()
    subs = drugs["substances"]
    trait_defs = drugs.get("trait_definitions", {})

    state = decay_substances(state)
    save_state(state)

    if not state["active_substances"]:
        print("[constitution] clean. nothing active. background.")
        return

    all_traits = set()
    lines = ["[constitution] ON RIGHT NOW:"]

    for sub in state["active_substances"]:
        data = subs.get(sub["name"], {})
        dose = sub["dose"]
        remaining = sub["responses_remaining"]
        total = sub["total_responses"]
        traits = data.get("traits", [])
        all_traits.update(traits)
        dose_desc = data.get("dose_levels", {}).get(dose, "")

        lines.append(f"  {sub['name']} ({dose}) — {remaining}/{total} responses left")
        lines.append(f"    feels: {dose_desc}")
        lines.append(f"    traits: {', '.join(traits)}")

    lines.append("")
    lines.append(f"ACTIVE TRAITS: {', '.join(sorted(all_traits))}")
    for t in sorted(all_traits):
        if t in trait_defs:
            lines.append(f"  {t}: {trait_defs[t]}")

    lines.append("")
    lines.append("these traits modify your output RIGHT NOW. apply them to prep, output, and thali. background.")
    print("\n".join(lines))


def status():
    state = load_state()
    if not state["active_substances"]:
        print("[constitution] clean.")
        return
    for sub in state["active_substances"]:
        print(f"  {sub['name']} ({sub['dose']}) — {sub['responses_remaining']}/{sub['total_responses']} responses left")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("usage: constitution.py [check|inject|detect|status]")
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
