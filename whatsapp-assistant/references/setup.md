# Setup

About 15 minutes, once. Do it with the user, step by step. Tell them what each step does and wait for a yes before you download or install anything.

The bridge is [GOWA](https://github.com/aldinokemal/go-whatsapp-web-multidevice), a free open-source program (MIT). This guide was written for v10.11.1. If a command below is missing in the version you get, follow that version's own guide.

## 1. Tell the user first

Say this in their language, calmly and once:

> This links to your WhatsApp as one more linked device. I can read your groups, and if you want, send messages and manage groups. I send only what you have approved. GOWA is not an official WhatsApp app, and WhatsApp says it may ban accounts that use unofficial apps. The author of this skill runs this setup and has not been banned. The settings below keep it calm: no auto-reply, no bulk messages, and nothing goes out without your yes. When I answer you, the messages I read become part of our chat with Claude.

Then ask: groups only (recommended), or private chats too? Any chats I should never read? Should I also be able to send when you ask, or only read?

## 2. Get the bridge

1. Open the [latest release](https://github.com/aldinokemal/go-whatsapp-web-multidevice/releases/latest) and pick the ZIP for this computer: `windows_amd64`, `darwin_arm64` (Apple chips), `darwin_amd64` or `linux_amd64`.
2. Tell the user the file name, the source and the size. Download it after they agree.
3. Compare its SHA-256 with `checksums.txt` (`checksums-macos.txt` on a Mac). Stop if they differ.
4. Unzip it and rename the program to `whatsapp` (`whatsapp.exe` on Windows).

Put it in a private folder that is not in Git and not synced to a cloud, for example `~/whatsapp-bridge`.

## 3. Settings

In that folder:

```bash
./whatsapp setup --json --target native --dry-run   # shows what it will create
./whatsapp setup --json --target native --apply     # creates .env with a random password
```

Then make sure `.env` has these lines. Change only these and do not print the file, because it holds the password:

```
APP_HOST=127.0.0.1
MCP_ENABLED=false
WHATSAPP_AUTO_REPLY=
WHATSAPP_AUTO_MARK_READ=false
WHATSAPP_AUTO_DOWNLOAD_MEDIA=false
WHATSAPP_WEBHOOK=
```

| Setting | Why |
|---|---|
| `APP_HOST` | Only this computer can reach the bridge |
| `MCP_ENABLED` | The bridge's own agent tools skip the approval step of this skill, so they stay off |
| `WHATSAPP_AUTO_REPLY` | The bridge never answers people |
| `WHATSAPP_AUTO_DOWNLOAD_MEDIA` | Photos and files are not saved. Set it to `true` if the user wants them |

## 4. Link the phone

1. Start it from the same folder: `./whatsapp rest`
2. The user opens `http://127.0.0.1:3000` and signs in. The user name and password are after `APP_BASIC_AUTH=` in `.env`; let them read it themselves.
3. They choose **Add device**, then on the phone: **WhatsApp > Linked devices > Link a device**, and scan the code. The user does this part, not you.

## 5. Point the skill at the messages

Create `~/.whatsapp-assistant/config.json` with the full path. On Windows use `/` in the path:

```json
{
  "db": "C:/Users/me/whatsapp-bridge/storages/chatstorage.db",
  "private_chats": false,
  "exclude": [],
  "actions": true
}
```

Use `"actions": false` if the user wants reading only.

Then run `python scripts/wa.py doctor` and fix every `FIX` line. Restart the bridge after changing `.env`. Finish with `python scripts/wa.py groups` and ask the user which groups matter. If sending is on, let the user try it first in their own "Message yourself" chat.

## 6. Start it with the computer (optional)

Ask first. Use Task Scheduler on Windows ("At log on", start in the bridge folder), a LaunchAgent on a Mac, or a systemd user service on Linux. Run one copy only.

## Good to know

- **Old messages:** linking brings only part of the recent history. After that, everything is saved as it arrives.
- **Computer off:** messages arrive when it is back on. After about two weeks offline WhatsApp may unlink the device; link it again.
- **Online status:** by default the bridge shows as online for about five minutes a day. `WHATSAPP_PRESENCE_PULSE_ENABLED=false` turns that off.
- **Times** are saved in UTC. The script shows them in this computer's time zone.
- **Stop using it:** on the phone, **Linked devices**, choose it, **Log out**. Then delete the bridge folder and `~/.whatsapp-assistant`.
