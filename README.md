<p align="center"><img src="docs/gear-hero.en.png" alt="ONMAKE Gear: five gears from LIGHT to MAX plus REVERSE. You start in first." width="100%"></p>

# ONMAKE Gear

[Italiano](README.it.md) · [onmake.it](https://www.onmake.it/gear/) · free and open source, MIT license · version 0.8.4

**A Claude Code plugin that picks the right gear for each job.** It starts with the lightest model that can do the work well, shifts up only when a check fails, and comes back down once the hard step is done. It remembers long chats without re-reading them, and shows you who is using the tokens while you work.

```
claude plugin marketplace add MaxTulli70/ONMAKE.Gear
claude plugin install onmake-gear@onmake
```

## The gears

| Gear | Model | Effort | Agents |
|---|---|---|---|
| **1 LIGHT** | Haiku | low | `gear-reader` reads, searches, status · `gear-tester` tests and checks |
| **2 MEDIUM** | Sonnet | low, then medium | `gear-editor` edits with known files and lines · `gear-writer` texts and docs |
| **3 HIGH** | Sonnet | low, then high | `gear-debugger` bugs to understand · `gear-reviewer` code review |
| **4 OPUS** | Opus | low, then high | `gear-architect` projects · `gear-designer` interfaces · `gear-standards` calculations and standards · `gear-security` security |
| **5 MAX** | Opus | maximum | `gear-max`, for a single peak step |
| **R REVERSE** | | | goes back to the last good state and fixes it starting from first |

Small jobs stay in the chat, with no agents. Projects start straight in fourth. Every shift happens between one operation and the next and is announced in one line. It is guidance for the chat, which decides phase by phase.

Each job keeps a short `STATO.md` (decided, done, missing, files touched): the next session reads that, not the whole conversation.

## Memory in pictures

Every message makes the model re-read the chat, so a long chat is what uses the most tokens. Before each compaction Gear photographs the conversation into numbered pictures and writes a catalogue. When an earlier detail is needed, the AI searches the catalogue and opens **only that picture**.

<p align="center"><img src="docs/gear-memoria.en.png" alt="Catalogue with number, value, date, tokens and topic, and below it picture 001 in three columns" width="100%"></p>

Every topic has a value from 1 to 5:

| Value | What | How it is treated |
|---|---|---|
| **5** | the user's orders and prohibitions | shown again after every compaction; the AI cannot lower them |
| **4** | decisions and work in progress | read when resuming |
| **3** | ordinary work | read if needed |
| **2** | details and continuations | only by searching |
| **1** | logs | only by searching |

The starting value comes from the words you use (Italian, English, German, French, Spanish) and can be corrected.

## Bar and panel

A bar above the prompt shows the gear, the tool in use, agents, tokens and the optimisation index. It opens into three views: live, workflow, whole chat.

<p align="center"><img src="docs/gear-barra.en.png" alt="The Gear bar open: dial, agents table and who used the tokens" width="100%"></p>

The ↗ button opens the panel in the browser: agents one by one, timeline, progress, tokens per model and per gear. It refreshes every 5 seconds.

<p align="center"><img src="docs/gear-pannello.en.png" alt="The Gear panel: gear, agents, time, tokens, the table of gears and progress, with sample data" width="100%"></p>

## Plugins stay off until they are needed

With many plugins in the desktop app, every chat carries the list of all their skills. Gear can keep them off: the AI searches for the skill, reads it and uses it at once. It turns the plugin on only when its connectors are needed, and it cannot turn off the security ones.

## Measurements

| What | Result | How it was measured |
|---|---|---|
| Chat as pictures instead of text | about 66% fewer tokens | estimate on part of a real working chat |
| Finding a detail again | 5 right answers out of 5, 4 pictures opened out of 401 | an AI that did not know the chat and had been told how to search |
| Skills listed at start | from 1,161 to 186 | one account with 112 plugins, 110 off |
| Refreshing bar and panel | from 3.6 to 0.4 seconds | a 522 MB transcript, compared with 0.8.2 |

These are our measurements on our own cases: results change with the work and with the length of the chats. "Lighter models" in the bar is the share of tokens moved to lighter models, not fewer tokens.

## Commands

| Command | What it does |
|---|---|
| `/gear-limiti` | shows or changes profile (auto, light, normal, project) and thresholds |
| `/gear-immagine` | turns screenshots, PDF, DOCX, XLSX and PPTX into light text |
| `/gear-pannello` | opens the panel |
| `/gear-off` · `/gear-on` | turns Gear off and on |
| `scripts/foto.py cerca <chat> word` | searches the catalogue; `<chat>` is the first 8 characters of the session id |
| `scripts/plugin.py stato` · `cerca` · `accendi` · `spegni` | status, search, turn on, turn off the account plugins |
| `scripts/contatore.py` | tokens per model and per gear |

Gear warns when the context reaches 60% of the threshold you chose, when a result is very long and when too many agents are running. It warns, it does not block.

## Data and requirements

- **Gear works on your computer.** It reads Claude Code's local transcripts and does not use the network. A picture enters the chat only when the AI opens it, like any other file.
- **The pictures contain your messages.** They live in `~/.config/onmake-gear/foto`, outside your projects. Recognised passwords and keys are covered, with no guarantee.
- **Changes to settings.** Turning plugins on or off, or changing the threshold, writes to `~/.claude/settings.json`; for plugins a copy is saved first.
- **Requirements.** Python 3; [Pillow](https://pypi.org/project/pillow/) for the pictures (without it, only the texts are kept); [MarkItDown](https://github.com/microsoft/markitdown) for documents. Reading screenshots uses the Mac's built-in recognition.
- **Gear is free.** The panel also shows an estimate in dollars: it is the value of Claude's tokens at list price (`~/.config/onmake-gear/prezzi.json`), not a charge for Gear.
- **Languages** of bar and panel: Italian, English, German, French, Spanish.

In the terminal the gear can also appear in the status line: in `~/.claude/settings.json` set `"statusLine": {"type": "command", "command": "python3 /path/to/onmake-gear/scripts/statusline.py"}`.

## Other AIs

`sh portabile/installa-altre-ai.sh` adds a compact version of the rules to opencode, DeepSeek Harness, Codex, Gemini and Cursor, keeping a copy of the previous files. `--togli` removes it. For Codex there is also [`portabile/GEAR-codex.md`](portabile/GEAR-codex.md), with the gears mapped to GPT models.

## License

MIT. A project by [ONMAKE](https://www.onmake.it).
