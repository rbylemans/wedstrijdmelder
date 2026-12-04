#!/usr/bin/env python3
"""Controleert iCal-feeds van wedstrijden en meldt wijzigingen via ntfy.

Omgevingsvariabelen:
  FEEDS       een feed per regel, in de vorm  Naam|https://...ics?key=...
  NTFY_TOPIC  geheime topicnaam voor ntfy.sh (alleen letters/cijfers)
"""
import json, os, re, sys, urllib.request
from datetime import datetime

STATE_FILE = "state.json"
FIELDS = {"DTSTART": "Datum/uur", "LOCATION": "Locatie", "SUMMARY": "Wedstrijd", "STATUS": "Status"}


# Alleen echte wedstrijden: "THUIS - UIT (U12 A)". Reclame-items van foot24
# (brochure, "Update kalender", ...) eindigen niet op een ploegcode tussen haakjes.
MATCH_RE = re.compile(r" - .+\(U\d+[^)]*\)\s*$")


def is_match(ev):
    return bool(MATCH_RE.search(ev.get("SUMMARY", "")))


def only_matches(events):
    return {uid: ev for uid, ev in events.items() if is_match(ev)}


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "wedstrijdmelder/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", errors="replace")


def parse_ics(text):
    """Geeft {uid: {veld: waarde}} terug. Geen externe bibliotheken nodig."""
    text = re.sub(r"\r?\n[ \t]", "", text)  # regels samenvoegen (line unfolding)
    events, cur = {}, None
    for line in text.splitlines():
        if line == "BEGIN:VEVENT":
            cur = {}
        elif line == "END:VEVENT" and cur is not None:
            uid = cur.get("UID") or (cur.get("SUMMARY", "") + cur.get("DTSTART", ""))
            events[uid] = {k: cur.get(k, "") for k in FIELDS}
            cur = None
        elif cur is not None and ":" in line:
            key, val = line.split(":", 1)
            key = key.split(";")[0].upper()
            val = val.replace("\\n", ", ").replace("\\,", ",").replace("\\;", ";").strip()
            cur.setdefault(key, val)
    return events


def nice(field, value):
    if not value:
        return "(leeg)"
    if field == "DTSTART":
        for fmt in ("%Y%m%dT%H%M%SZ", "%Y%m%dT%H%M%S", "%Y%m%d"):
            try:
                return datetime.strptime(value, fmt).strftime("%d/%m/%Y %H:%M" if "T" in value else "%d/%m/%Y")
            except ValueError:
                pass
    return value


def diff(team, old, new):
    msgs = []
    for uid, ev in new.items():
        if uid not in old:
            msgs.append(f"{team}: NIEUW - {ev['SUMMARY']} op {nice('DTSTART', ev['DTSTART'])}, {nice('LOCATION', ev['LOCATION'])}")
            continue
        for f, label in FIELDS.items():
            if f == "SUMMARY":
                continue
            if old[uid][f] != ev[f]:
                msgs.append(f"{team}: {ev['SUMMARY']} - {label} gewijzigd\n  was: {nice(f, old[uid][f])}\n  nu:  {nice(f, ev[f])}")
    for uid, ev in old.items():
        if uid not in new:
            msgs.append(f"{team}: VERWIJDERD - {ev['SUMMARY']} op {nice('DTSTART', ev['DTSTART'])}")
    return msgs


def notify(topic, message):
    req = urllib.request.Request(
        f"https://ntfy.sh/{topic}",
        data=message.encode("utf-8"),
        headers={"Title": "Wedstrijdwijziging", "Priority": "high"},
    )
    urllib.request.urlopen(req, timeout=30).read()


def main():
    feeds = [l.split("|", 1) for l in os.environ["FEEDS"].splitlines() if "|" in l]
    topic = os.environ.get("NTFY_TOPIC", "")
    state = json.load(open(STATE_FILE)) if os.path.exists(STATE_FILE) else {}
    first_run = not state
    all_msgs, new_state = [], {}

    for team, url in feeds:
        team, url = team.strip(), url.strip()
        events = only_matches(parse_ics(fetch(url)))
        if not events:
            sys.exit(f"Geen wedstrijden gevonden voor {team}: feed leeg of formaat gewijzigd.")
        new_state[team] = events
        if team in state:
            all_msgs += diff(team, only_matches(state[team]), events)

    if all_msgs and not topic:
        print("WAARSCHUWING: NTFY_TOPIC is leeg, er is GEEN melding verstuurd.")
    if all_msgs and topic:
        # ntfy-berichten zijn beperkt in lengte; splits indien nodig
        chunk = ""
        for m in all_msgs:
            if len(chunk) + len(m) > 3500:
                notify(topic, chunk); chunk = ""
            chunk += m + "\n\n"
        if chunk:
            notify(topic, chunk.strip())
        print(f"Melding verstuurd naar ntfy-topic '{topic[:4]}...' ({len(all_msgs)} wijziging(en)).")
    print("\n\n".join(all_msgs) or ("Eerste run: basis opgeslagen." if first_run else "Geen wijzigingen."))

    json.dump(new_state, open(STATE_FILE, "w"), ensure_ascii=False, indent=1, sort_keys=True)


if __name__ == "__main__":
    main()
