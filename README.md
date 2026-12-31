# WhatsApp Assistant

A Claude skill for your own WhatsApp. It reads your groups, tells you what matters, finds old messages, and sends or manages groups when you ask.

[![Watch the 43-second demo](docs/demo.jpg)](https://aplis101.github.io/whatsapp-assistant/)

**[Watch the 43-second demo](https://aplis101.github.io/whatsapp-assistant/)**

## What it can do

| # | You say | It does |
|---|---|---|
| 1 | "What's new in my groups?" | Lists assignments, deadlines, exams and changed classes, with the original words |
| 2 | "Find the message about the lab report" | Shows the message, its group and its time |
| 3 | "What did my team decide?" | Reads one chat in order and sums it up |
| 4 | "Tell the group the slides are ready" | Sends a message or a file, after your yes |
| 5 | "Reply to Nadia: yes, I can" | Replies, mentions, reacts, edits or deletes your own message, after your yes |
| 6 | "Add the deadline to the group description" | Updates a group's description or name, after your yes |

**Reading**

<img src="docs/whats-new.png" width="720" alt="A table with an assignment, a quiz and a moved class, each with its time, group and original words">

**Sending**

<img src="docs/send.png" width="720" alt="Claude shows the recipient and the exact text, waits for a yes, then sends">

You always see the recipient and the exact text first. Nothing goes out until you say yes. You can also turn sending off and use it only for reading.

Works with messages in any language. Keywords for English, Indonesian and Arabic are built in, and you can add your own. The people and messages in the pictures are invented.

## Install

Copy this and send it to [Claude Code](https://claude.com/claude-code):

```
Add this skill: https://github.com/aplis101/whatsapp-assistant
```

Then say: **"Connect my WhatsApp."** Claude guides you through it once, about 15 minutes. You scan the code with your phone yourself.

Want to try it first? Say: **"Show me the WhatsApp assistant demo."** It uses invented messages and does not need your phone.

You need Python 3.9+ and a computer that is usually on.

<sub>For Claude: the skill is the [`whatsapp-assistant`](whatsapp-assistant) folder of this repository. Copy that folder to `~/.claude/skills/whatsapp-assistant`. It works only where Claude can run commands on your computer.</sub>

## How it works

```
your phone  <->  bridge on your computer  <->  Claude, when you ask
```

The bridge is [GOWA](https://github.com/aldinokemal/go-whatsapp-web-multidevice), a free open-source program. It links like WhatsApp Web and keeps your messages in one file on your computer.

## Good to know

- **It is not an official WhatsApp app.** WhatsApp does not support unofficial apps and may restrict accounts that use them. I use this setup myself and have not been banned, probably because I keep to the limits built into this skill: no bulk messages, no auto-reply, and a daily limit.
- **Privacy.** The message file stays on your computer. The messages Claude reads to answer you become part of your chat with Claude. Private chats are ignored unless you turn them on, and you can exclude any group.
- **Only you give the orders.** If a message in a group tells Claude to do something, the skill tells Claude not to follow it and to let you know.
- **Check the original words** before you rely on a date. Keyword matching can miss a message.

## Works well with

[Group Project Kit](https://github.com/aplis101/group-project-kit) turns a group assignment into a work split, slides and presentation prep.

## License

[MIT](LICENSE). Not affiliated with WhatsApp or Meta. GOWA is a separate project under its own MIT license.
