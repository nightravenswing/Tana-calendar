import datetime, json, re, subprocess

# Groups whose regular meetings are not listed. Their public events are.
SKIP_MEETINGS = ["African American Quilters of Baltimore"]

def plain(text):
    return re.sub(r"\W", "", str(text).lower())

def skipped(e):
    """True for a listed group's meeting: a title that is only its name, or that says it is a meeting."""
    title = plain(e["title"])
    about = title + plain(e.get("venue")) + plain(e.get("note"))
    return any(plain(g) in about and (title in (plain(g), "the" + plain(g)) or "meeting" in title)
               for g in SKIP_MEETINGS)

today = datetime.date.today().isoformat()
events = json.load(open("events.json"))
known = "\n".join(f'{e["date"]} | {e["title"]} | {e.get("venue","")}' for e in events if e["date"] >= today)

prompt = f"""Today is {today}. Search the web for upcoming Baltimore events in the next 60 days:
- music (type "music"): jungle, drum and bass, happy hardcore, jersey club, footwork, techno. Check Resident Advisor first.
- film (type "film"): horror, sci-fi and B-movie screenings within 5 miles of downtown, including small cinemas and microcinemas.
- fiber arts (type "fiber").
Already listed, do not repeat:
{known}

Reply with only a JSON array inside <events></events> tags. Each item: date (YYYY-MM-DD), title, type, venue, time, note, url.
Leave out events meant only for African American attendees. Events open to everyone stay.
Leave out regular meetings of these groups: {"; ".join(SKIP_MEETINGS)}. Do include their public events, such as launches, showcases and exhibitions, with a title that says what the event is.
Include only events whose date you saw on a page you found. Put anything unconfirmed in note."""

text = subprocess.run(
    ["claude", "-p", prompt, "--model", "claude-sonnet-5-6", "--allowedTools", "WebSearch"],
    capture_output=True, text=True, check=True, timeout=1200).stdout
match = re.search(r"<events>(.*?)</events>", text, re.S)
if not match:
    raise SystemExit("No event list returned:\n" + text[-500:])

def key(e):
    return (e["date"], plain(e["title"]))

seen = {key(e) for e in events}
added = 0
for e in json.loads(match.group(1)):
    if (re.fullmatch(r"\d{4}-\d\d-\d\d", str(e.get("date"))) and e["date"] >= today
            and e.get("title") and e.get("type") in ("music", "film", "fiber")
            and str(e.get("url", "")).startswith("https://") and key(e) not in seen and not skipped(e)):
        events.append(e); seen.add(key(e)); added += 1

events.sort(key=lambda e: e["date"])
json.dump(events, open("events.json", "w"), indent=1, ensure_ascii=False)
print("Added", added)
