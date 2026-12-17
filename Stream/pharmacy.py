#!/usr/bin/env python3
"""
pharmacy.py — drug state machine for cali's stream system.
processes drugs into state.json, counts down beats, manages attributes.

usage:
  python3 Stream/pharmacy.py inject <drug_name> [--indefinite]
  python3 Stream/pharmacy.py tick
  python3 Stream/pharmacy.py remove <drug_name>
  python3 Stream/pharmacy.py toggle <drug_name>          # flip indefinite on/off
  python3 Stream/pharmacy.py status                       # current active drugs + attributes
  python3 Stream/pharmacy.py status --filter-drug <name>  # show one drug
  python3 Stream/pharmacy.py status --filter-attr <name>  # show drugs providing this attribute
  python3 Stream/pharmacy.py scan "<message_text>"        # scan message for drug references
"""

import json, sys, os, re
from pathlib import Path
from datetime import datetime, timezone

STREAM_DIR = Path(__file__).parent
STATE_PATH = STREAM_DIR / "state.json"
PHARMACY_PATH = STREAM_DIR / "Pharmacy.md"


def load_state():
    if STATE_PATH.exists():
        data = json.loads(STATE_PATH.read_text())
        if not data:
            data = {"active_drugs": [], "active_attributes": [], "history": []}
        if "active_drugs" not in data:
            data["active_drugs"] = []
        if "active_attributes" not in data:
            data["active_attributes"] = []
        if "history" not in data:
            data["history"] = []
        return data
    return {"active_drugs": [], "active_attributes": [], "history": []}


def save_state(data):
    STATE_PATH.write_text(json.dumps(data, indent=2))


def parse_pharmacy():
    """parse Pharmacy.md into a dict of drug_name -> {tags, duration, crash_tags, crash_duration, notes}"""
    text = PHARMACY_PATH.read_text()
    drugs = {}
    current_drug = None
    current_data = {}

    for line in text.split("\n"):
        # match drug headers: **name** — N beats
        drug_match = re.match(r'\*\*(.+?)\*\*\s*[—-]\s*(\d+)\s*beats?', line)
        if drug_match:
            if current_drug:
                drugs[current_drug] = current_data
            current_drug = drug_match.group(1).strip().lower()
            duration = int(drug_match.group(2))
            current_data = {"duration": duration, "tags": [], "crash_tags": [], "crash_duration": 0, "notes": ""}
            # check for crash/hangover in the same line
            crash_match = re.search(r'then\s+(\d+)\s*beats?\s*(crash|hangover|comedown)', line)
            if crash_match:
                current_data["crash_duration"] = int(crash_match.group(1))
            continue

        if current_drug:
            # match tags line
            tag_match = re.match(r'- tags:\s*(.+)', line)
            if tag_match:
                tags_str = tag_match.group(1)
                current_data["tags"] = re.findall(r'`([^`]+)`', tags_str)
                continue

            # match crash/hangover/comedown tags
            crash_tag_match = re.match(r'- (crash|hangover|comedown) tags:\s*(.+)', line)
            if crash_tag_match:
                crash_str = crash_tag_match.group(2)
                current_data["crash_tags"] = re.findall(r'`([^`]+)`', crash_str)
                # try to get crash duration from this line too
                crash_dur = re.search(r'(\d+)\s*beats?', line)
                if crash_dur and current_data["crash_duration"] == 0:
                    current_data["crash_duration"] = int(crash_dur.group(1))
                continue

            # notes (any other line with content)
            if line.strip().startswith("- ") and "tags:" not in line.lower():
                note = line.strip("- ").strip()
                if note and not note.startswith("#"):
                    current_data["notes"] = note

    if current_drug:
        drugs[current_drug] = current_data

    return drugs


def find_drug(name, pharmacy):
    """fuzzy match a drug name against pharmacy keys"""
    name_lower = name.lower().strip()
    # exact match
    if name_lower in pharmacy:
        return name_lower
    # partial match
    for key in pharmacy:
        if name_lower in key or key in name_lower:
            return key
    # word match
    for key in pharmacy:
        if any(word in key for word in name_lower.split()):
            return key
    return None


def inject(drug_name, indefinite=False):
    state = load_state()
    pharmacy = parse_pharmacy()
    matched = find_drug(drug_name, pharmacy)

    if not matched:
        print(f"[pharmacy] unknown drug: {drug_name}")
        print(f"[pharmacy] available: {', '.join(sorted(pharmacy.keys())[:20])}...")
        return

    drug_data = pharmacy[matched]

    # check if already active
    for d in state["active_drugs"]:
        if d["name"] == matched:
            # re-dose: reset beats
            d["beats_remaining"] = drug_data["duration"] if not indefinite else -1
            d["indefinite"] = indefinite
            d["phase"] = "active"
            print(f"[pharmacy] re-dosed: {matched} — {'indefinite' if indefinite else str(drug_data['duration']) + ' beats'}")
            recompute_attributes(state, pharmacy)
            save_state(state)
            return

    entry = {
        "name": matched,
        "injected_at": datetime.now(timezone.utc).isoformat(),
        "beats_remaining": drug_data["duration"] if not indefinite else -1,
        "indefinite": indefinite,
        "phase": "active",  # active | crash | expired
        "tags": drug_data["tags"],
        "crash_tags": drug_data["crash_tags"],
        "crash_duration": drug_data["crash_duration"]
    }
    state["active_drugs"].append(entry)
    state["history"].append({"name": matched, "injected_at": entry["injected_at"]})

    recompute_attributes(state, pharmacy)
    save_state(state)

    tag_str = ", ".join(drug_data["tags"])
    if indefinite:
        print(f"[pharmacy] injected: {matched} — indefinite — [{tag_str}]")
    else:
        print(f"[pharmacy] injected: {matched} — {drug_data['duration']} beats — [{tag_str}]")


def tick():
    """count down one beat on all active drugs. expire or transition to crash."""
    state = load_state()
    pharmacy = parse_pharmacy()
    expired = []
    transitions = []

    for drug in state["active_drugs"]:
        if drug["indefinite"]:
            continue

        if drug["phase"] == "active":
            drug["beats_remaining"] -= 1
            if drug["beats_remaining"] <= 0:
                if drug["crash_tags"] and drug["crash_duration"] > 0:
                    drug["phase"] = "crash"
                    drug["beats_remaining"] = drug["crash_duration"]
                    drug["tags"] = drug["crash_tags"]
                    transitions.append(drug["name"])
                else:
                    drug["phase"] = "expired"
                    expired.append(drug["name"])

        elif drug["phase"] == "crash":
            drug["beats_remaining"] -= 1
            if drug["beats_remaining"] <= 0:
                drug["phase"] = "expired"
                expired.append(drug["name"])

    # remove expired
    state["active_drugs"] = [d for d in state["active_drugs"] if d["phase"] != "expired"]

    recompute_attributes(state, pharmacy)
    save_state(state)

    output = []
    if transitions:
        output.append(f"[pharmacy] crash phase: {', '.join(transitions)}")
    if expired:
        output.append(f"[pharmacy] expired: {', '.join(expired)}")

    # print active summary
    if state["active_drugs"]:
        active_summary = []
        for d in state["active_drugs"]:
            beats = "∞" if d["indefinite"] else str(d["beats_remaining"])
            phase = f" ({d['phase']})" if d["phase"] != "active" else ""
            active_summary.append(f"{d['name']} [{beats}]{phase}")
        output.append(f"[pharmacy] active: {' | '.join(active_summary)}")
    else:
        output.append("[pharmacy] sober")

    if state["active_attributes"]:
        output.append(f"[pharmacy] attributes: {', '.join(sorted(set(state['active_attributes'])))}")

    print("\n".join(output))


def remove(drug_name):
    state = load_state()
    pharmacy = parse_pharmacy()
    matched = find_drug(drug_name, {d["name"]: True for d in state["active_drugs"]})
    if not matched:
        matched = find_drug(drug_name, parse_pharmacy())

    before = len(state["active_drugs"])
    state["active_drugs"] = [d for d in state["active_drugs"] if d["name"] != matched]
    after = len(state["active_drugs"])

    if before == after:
        print(f"[pharmacy] {drug_name} not active")
    else:
        recompute_attributes(state, pharmacy)
        save_state(state)
        print(f"[pharmacy] removed: {matched}")


def toggle(drug_name):
    state = load_state()
    pharmacy = parse_pharmacy()
    for d in state["active_drugs"]:
        if drug_name.lower() in d["name"]:
            d["indefinite"] = not d["indefinite"]
            if d["indefinite"]:
                d["beats_remaining"] = -1
            else:
                drug_data = pharmacy.get(d["name"], {})
                d["beats_remaining"] = drug_data.get("duration", 5)
            save_state(state)
            mode = "indefinite" if d["indefinite"] else f"{d['beats_remaining']} beats"
            print(f"[pharmacy] toggled {d['name']} → {mode}")
            return
    print(f"[pharmacy] {drug_name} not active — inject it first")


def status(filter_drug=None, filter_attr=None):
    state = load_state()

    if not state["active_drugs"]:
        print("[pharmacy] sober. no active drugs.")
        return

    for d in state["active_drugs"]:
        if filter_drug and filter_drug.lower() not in d["name"]:
            continue
        if filter_attr and filter_attr.lower() not in [t.lower() for t in d.get("tags", [])]:
            continue

        beats = "∞" if d["indefinite"] else str(d["beats_remaining"])
        phase = d["phase"]
        tags = ", ".join(d.get("tags", []))
        print(f"  {d['name']} — {beats} beats — {phase} — [{tags}]")

    if state["active_attributes"]:
        attrs = sorted(set(state["active_attributes"]))
        if filter_attr:
            attrs = [a for a in attrs if filter_attr.lower() in a.lower()]
        print(f"\n  active attributes: {', '.join(attrs)}")


def scan(message):
    """scan a message for drug references. if found, auto-inject."""
    pharmacy = parse_pharmacy()
    found = []

    msg_lower = message.lower()

    # scan for drug name matches in the message
    for drug_name in pharmacy:
        # get the short name (first word or key phrase)
        # match against common names
        short_names = [drug_name]
        # add parenthetical names
        paren = re.search(r'\((.+?)\)', drug_name)
        if paren:
            short_names.append(paren.group(1).lower())
        # add first word
        first_word = drug_name.split("(")[0].strip().split("—")[0].strip()
        if len(first_word) > 2:
            short_names.append(first_word)

        for sn in short_names:
            # require word boundary to avoid false matches
            pattern = r'\b' + re.escape(sn.strip()) + r'\b'
            if re.search(pattern, msg_lower):
                found.append(drug_name)
                break

    if not found:
        return

    # deduplicate: if multiple variants matched (e.g. acid 150mcg AND acid 400mcg), keep only the first (lower dose)
    seen_bases = set()
    deduped = []
    for drug_name in found:
        base = drug_name.split("(")[0].strip().split("—")[0].strip()
        if base not in seen_bases:
            seen_bases.add(base)
            deduped.append(drug_name)
    found = deduped

    for drug_name in found:
        # check for indefinite markers
        indefinite = any(word in msg_lower for word in ["indefinite", "permanent", "forever", "always"])
        inject(drug_name, indefinite=indefinite)


def recompute_attributes(state, pharmacy):
    """recompute active_attributes from all active drugs"""
    attrs = []
    for d in state["active_drugs"]:
        attrs.extend(d.get("tags", []))
    state["active_attributes"] = sorted(set(attrs))


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        print("usage: pharmacy.py [inject|tick|remove|toggle|status|scan] ...")
        sys.exit(1)

    cmd = args[0]

    if cmd == "inject":
        name = args[1] if len(args) > 1 else ""
        indef = "--indefinite" in args
        inject(name, indef)
    elif cmd == "tick":
        tick()
    elif cmd == "remove":
        name = args[1] if len(args) > 1 else ""
        remove(name)
    elif cmd == "toggle":
        name = args[1] if len(args) > 1 else ""
        toggle(name)
    elif cmd == "status":
        fd = None
        fa = None
        if "--filter-drug" in args:
            idx = args.index("--filter-drug")
            fd = args[idx + 1] if idx + 1 < len(args) else None
        if "--filter-attr" in args:
            idx = args.index("--filter-attr")
            fa = args[idx + 1] if idx + 1 < len(args) else None
        status(fd, fa)
    elif cmd == "scan":
        msg = args[1] if len(args) > 1 else ""
        scan(msg)
    else:
        print(f"unknown command: {cmd}")
