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
        if sub.get("indefinite"):
            still_active.append(sub)
            continue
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

        indef = sub.get("indefinite", False)
        time_str = "indefinite" if indef else f"{remaining}/{total} responses left"
        lines.append(f"  {sub['name']} ({dose}) — {time_str}")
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


def lock(name):
    """set a substance to indefinite — no decay until removed."""
    state = load_state()
    for sub in state["active_substances"]:
        if sub["name"] == name.lower():
            sub["indefinite"] = True
            save_state(state)
            print(f"[constitution] {name} locked indefinite.")
            return
    print(f"[constitution] {name} not active — can't lock.")


def remove(name):
    """remove a substance completely. resets indefinite."""
    state = load_state()
    before = len(state["active_substances"])
    state["active_substances"] = [s for s in state["active_substances"] if s["name"] != name.lower()]
    after = len(state["active_substances"])
    if after < before:
        state["history"].append({"name": name, "wore_off": "removed"})
        save_state(state)
        print(f"[constitution] {name} removed.")
    else:
        print(f"[constitution] {name} not active.")


def clear_all():
    """remove everything."""
    state = load_state()
    for sub in state["active_substances"]:
        state["history"].append({"name": sub["name"], "wore_off": "cleared"})
    state["active_substances"] = []
    save_state(state)
    print("[constitution] all cleared.")


def table(sort_by=None):
    """print drugs as a table. sort_by: 'trait', 'duration', 'name' or a specific trait name."""
    drugs = load_drugs()
    subs = drugs["substances"]
    trait_defs = drugs.get("trait_definitions", {})

    if sort_by and sort_by in trait_defs:
        # filter to drugs with this specific trait
        print(f"{'DRUG':<18} {'DUR':>3}  {'DOSE LEVELS':<45} TRAITS")
        print("-" * 100)
        for name, data in sorted(subs.items(), key=lambda x: -x[1].get("duration", 0)):
            if sort_by in data.get("traits", []):
                traits = ", ".join(data.get("traits", []))
                doses = " / ".join(data.get("dose_levels", {}).keys())
                print(f"{name:<18} {data.get('duration','?'):>3}  {doses:<45} {traits}")
        return

    if sort_by == "trait":
        from collections import defaultdict
        by_trait = defaultdict(list)
        for name, data in subs.items():
            for t in data.get("traits", []):
                by_trait[t].append(name)
        print(f"{'TRAIT':<18} {'#':>2}  DRUGS")
        print("-" * 80)
        for t in sorted(by_trait, key=lambda x: -len(by_trait[x])):
            print(f"{t:<18} {len(by_trait[t]):>2}  {', '.join(sorted(by_trait[t]))}")
        return

    if sort_by == "duration":
        key_fn = lambda x: -x[1].get("duration", 0)
    else:
        key_fn = lambda x: x[0]

    print(f"{'DRUG':<18} {'DUR':>3}  TRAITS")
    print("-" * 70)
    for name, data in sorted(subs.items(), key=key_fn):
        traits = ", ".join(data.get("traits", []))
        print(f"{name:<18} {data.get('duration','?'):>3}  {traits}")


def status():
    state = load_state()
    if not state["active_substances"]:
        print("[constitution] clean.")
        return
    for sub in state["active_substances"]:
        indef = sub.get("indefinite", False)
        time_str = "indefinite" if indef else f"{sub['responses_remaining']}/{sub['total_responses']} responses left"
        print(f"  {sub['name']} ({sub['dose']}) — {time_str}")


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
    elif cmd == "table":
        table(sys.argv[2] if len(sys.argv) > 2 else None)
    elif cmd == "lock":
        name = sys.argv[2] if len(sys.argv) > 2 else ""
        lock(name)
    elif cmd == "remove":
        name = sys.argv[2] if len(sys.argv) > 2 else ""
        remove(name)
    elif cmd == "clear":
        clear_all()
    else:
        print(f"unknown command: {cmd}")
