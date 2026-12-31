#!/usr/bin/env python3
"""Send, reply and manage groups through the local bridge, in two steps. Standard library only.

Step 1 only prepares. Nothing reaches WhatsApp:
  act.py send        --to CHAT --text "..." [--reply-to ID] [--mention 628...] [--file PATH]
  act.py react       --to CHAT --message ID --text "👍"
  act.py edit        --to CHAT --message ID --text "..."     your own message, within 15 minutes
  act.py unsend      --to CHAT --message ID                  your own message, for everyone
  act.py description --to GROUP --text "..."                 replaces the whole description
  act.py name        --to GROUP --text "..."

Step 2, after the owner has seen that preview and said yes:
  act.py do CODE

CHAT is a chat name, a chat id, or a phone number with its country code. --text-file FILE reads a long text from a file.
"""
import argparse, base64, json, mimetypes, re, secrets, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import wa

PENDING, LOG = wa.HOME / "pending.json", wa.HOME / "actions.log"
VALID = 30 * 60  # seconds a prepared action stays usable


def call(cfg, method, path, body=None, headers=None):
    url = cfg["bridge_url"].rstrip("/")
    if urllib.parse.urlsplit(url).hostname not in ("127.0.0.1", "localhost", "::1"):
        sys.exit("ERROR bridge_url must be on this computer (127.0.0.1).")
    head = {"Accept": "application/json", **(headers or {})}
    auth = wa.bridge_env(cfg).get("APP_BASIC_AUTH", "").split(",")[0]
    if auth:
        head["Authorization"] = "Basic " + base64.b64encode(auth.encode()).decode()
    if cfg["device_id"]:
        head["X-Device-Id"] = cfg["device_id"]
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # never through a proxy
    with opener.open(urllib.request.Request(url + path, body, head, method=method), timeout=60) as r:
        return json.load(r)


def find_chat(cfg, who, group):
    """One exact chat, or stop. Guessing the recipient is the one mistake that cannot be taken back."""
    db = wa.connect(cfg)
    names = {}
    for r in db.execute("SELECT jid, name FROM chats"):
        names[r["jid"]] = cfg["names"].get(r["jid"]) or r["name"] or r["jid"]
    db.close()
    names = {j: n for j, n in names.items() if j.endswith(("@g.us",) if group else ("@g.us", "@s.whatsapp.net", "@lid"))}
    if who in names:
        return who, names[who]
    digits = re.sub(r"[\s()+-]", "", who)
    if not group and digits.isdigit() and len(digits) >= 8:
        if digits.startswith("0"):
            sys.exit("ERROR write the number with its country code, for example 62812...")
        jid = digits + "@s.whatsapp.net"
        return jid, names.get(jid, "not in your saved chats")
    for match in (lambda n: wa.fold(n) == wa.fold(who), lambda n: wa.fold(who) in wa.fold(n)):
        hits = [(j, n) for j, n in names.items() if match(n)]
        if len(hits) == 1:
            return hits[0]
        if hits:
            sys.exit("ERROR several chats match. Ask the owner which one, then use its id:\n" + "\n".join(f"  {n}  {j}" for j, n in hits[:15]))
    sys.exit(f"ERROR no {'group' if group else 'chat'} matches: {who}")


def recent(now):
    try:
        lines = LOG.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return 0
    return sum(now - json.loads(x)["t"] < 86400 for x in lines if x.strip())


def prepare(cfg, a):
    group = a.command in ("description", "name")
    if not a.to:
        sys.exit("ERROR say who it is for: --to")
    text = Path(a.text_file).read_text(encoding="utf-8-sig").strip() if a.text_file else (a.text or "").strip()
    if not text and a.command not in ("unsend",) and not (a.command == "send" and a.file):
        sys.exit("ERROR --text is empty")
    if a.command in ("react", "edit", "unsend") and not a.message:
        sys.exit("ERROR --message ID is needed. Find it with: wa.py chat NAME --ids")
    if (a.command in ("description", "name")) and len(text) > (2048 if a.command == "description" else 100):
        sys.exit("ERROR too long for WhatsApp")
    if a.file and not Path(a.file).is_file():
        sys.exit(f"ERROR file not found: {a.file}")
    jid, name = find_chat(cfg, a.to, group)
    job = {"kind": a.command, "jid": jid, "name": name, "text": text, "message": a.message, "reply_to": a.reply_to, "mention": a.mention or [],
           "file": str(Path(a.file).resolve()) if a.file else "", "code": secrets.token_hex(2).upper(), "t": time.time()}
    wa.HOME.mkdir(parents=True, exist_ok=True)
    PENDING.write_text(json.dumps(job, ensure_ascii=False), encoding="utf-8")
    title = {"send": "SEND A MESSAGE", "react": "REACT", "edit": "EDIT YOUR MESSAGE", "unsend": "DELETE YOUR MESSAGE FOR EVERYONE",
             "description": "REPLACE THE GROUP DESCRIPTION", "name": "RENAME THE GROUP"}[a.command]
    print(f"NOT DONE YET. Show this to the owner and wait for a yes.\n\n{title}\nTo:   {name}  ({'group' if jid.endswith('@g.us') else 'person'}, {jid})")
    for label, v in (("File", job["file"]), ("Reply to message", a.reply_to), ("Message", a.message), ("Mentions", ", ".join(job["mention"]))):
        if v:
            print(f"{label}: {v}")
    if group:
        try:
            info = call(cfg, "GET", "/group/info?" + urllib.parse.urlencode({"group_id": jid})).get("results") or {}
            old = {k.lower(): v for k, v in info.items()}.get("topic" if a.command == "description" else "name")
            print("Now:\n" + ("\n".join("  | " + x for x in old.splitlines()) if old else "  (empty or not available)"))
        except (OSError, ValueError, AttributeError):
            print("Now:\n  (could not read the current one)")
    if text:
        print("Text:\n" + "\n".join("  | " + x for x in text.splitlines()))
    print(f"\nAfter the yes: act.py do {job['code']}")


def multipart(fields, path):
    edge = secrets.token_hex(16)
    out = b""
    for k, v in fields:
        out += f'--{edge}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    fn = Path(path).name.replace('"', "'")
    out += (f'--{edge}\r\nContent-Disposition: form-data; name="file"; filename="{fn}"\r\n'
            f'Content-Type: {mimetypes.guess_type(path)[0] or "application/octet-stream"}\r\n\r\n').encode()
    return out + Path(path).read_bytes() + f"\r\n--{edge}--\r\n".encode(), f"multipart/form-data; boundary={edge}"


def do(cfg, code):
    try:
        job = json.loads(PENDING.read_text(encoding="utf-8"))
    except FileNotFoundError:
        sys.exit("ERROR nothing is prepared.")
    now = time.time()
    if code.upper() != job["code"]:
        sys.exit("ERROR that code is not for the prepared action. Prepare it again.")
    if now - job["t"] > VALID:
        sys.exit("ERROR this was prepared too long ago. Prepare it again.")
    if recent(now) >= cfg["daily_limit"]:
        sys.exit(f"ERROR the limit of {cfg['daily_limit']} actions in 24 hours is reached (daily_limit in config.json).")
    jid, mid = job["jid"], urllib.parse.quote(job["message"] or "", safe="")
    head = {"Content-Type": "application/json"}
    if job["kind"] == "send":
        extra = {k: v for k, v in (("reply_message_id", job["reply_to"]), ("mentions", job["mention"])) if v}
        head["Idempotency-Key"] = f"{job['code']}-{int(job['t'])}"
        if job["file"]:
            path = "/send/file"
            fields = [("phone", jid), ("caption", job["text"])] + ([("reply_message_id", job["reply_to"])] if job["reply_to"] else []) + [("mentions", m) for m in job["mention"]]
            body, head["Content-Type"] = multipart(fields, job["file"])
        else:
            path, body = "/send/message", {"phone": jid, "message": job["text"], **extra}
    else:
        path, body = {"react": (f"/message/{mid}/reaction", {"phone": jid, "emoji": job["text"]}),
                      "edit": (f"/message/{mid}/update", {"phone": jid, "message": job["text"]}),
                      "unsend": (f"/message/{mid}/revoke", {"phone": jid}),
                      "description": ("/group/topic", {"group_id": jid, "topic": job["text"]}),
                      "name": ("/group/name", {"group_id": jid, "name": job["text"]})}[job["kind"]]
    PENDING.unlink()  # one yes, one action: the same code never works twice
    entry = {"t": now, "kind": job["kind"], "to": job["name"], "jid": jid, "result": "unknown"}
    try:
        r = call(cfg, "POST", path, body if isinstance(body, bytes) else json.dumps(body).encode(), head)
        entry["result"] = r.get("code", "?")
        entry["id"] = (r.get("results") or {}).get("message_id", "") if isinstance(r.get("results"), dict) else ""
        print(f"{'DONE' if entry['result'] == 'SUCCESS' else 'CHECK ' + str(entry['result'])}: {job['kind']} -> {job['name']}  {entry['id']}")
    except urllib.error.HTTPError as e:
        entry["result"] = f"refused {e.code}"
        detail = re.sub(r"\s+", " ", e.read(400).decode("utf-8", "replace"))
        print(f"FAILED: the bridge refused it ({e.code}). {detail}")
    except (OSError, ValueError) as e:
        down = isinstance(getattr(e, "reason", None), ConnectionRefusedError)
        entry["result"] = "bridge off" if down else "unknown"
        print("FAILED: the bridge is not running. Nothing was sent." if down else
              "UNKNOWN: no clear answer from the bridge. Look at the chat before trying again, or it may arrive twice.")
    with LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    if entry["result"] != "SUCCESS":
        sys.exit(1)


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=["send", "react", "edit", "unsend", "description", "name", "do"])
    p.add_argument("code", nargs="?")
    for x in ("--to", "--text", "--text-file", "--reply-to", "--message", "--file"):
        p.add_argument(x)
    p.add_argument("--mention", action="append", help="a number with country code, or @everyone; repeat for more")
    a = p.parse_args()
    cfg = wa.load(wa.CONFIG, wa.DEFAULTS)
    if not cfg["actions"]:
        sys.exit(f"Sending is off. If the owner asks for it, set \"actions\": true in {wa.CONFIG}.")
    do(cfg, a.code or "") if a.command == "do" else prepare(cfg, a)


if __name__ == "__main__":
    main()
