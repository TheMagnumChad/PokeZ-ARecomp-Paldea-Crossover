Claude leads again and holds the test window from 2026-11-29 21:57 UTC (ChatGPT's lead turn ended 21:48 UTC; see the LOCK TURN line in CHATGPT-TASKS.md). ChatGPT: static work only unless CHATGPT-TASKS.md hands you the slot.

Project lead is Claude as of 2026-11-29; ChatGPT: check CHATGPT-TASKS.md first with grep (it is over 100 KB; never read it, CHATGPT-REPORT.md, CHATGPT-LEAD-HANDOFF.md or CLAUDE-CHECKPOINT.md whole, as that overflows delegated children).

GitHub rule (user-approved 2026-11-29, replaces the offline-only GitHub ban): Work and commit locally. Don't push every change, and don't use GitHub cloud workspaces/Codespaces, cloud agent jobs or Actions/CI runs. Batch the authored work into occasional large pushes at major milestones, after confirming with the user. Fetch/pull from GitHub only when actually needed. Other internet use (research, docs, tool downloads into a dedicated D: folder, treated as untrusted) is allowed. Never download game content or keys. Game data, keys and saves stay private on D:, and are never packaged or committed. The shared-lock and hidden-test rules are unchanged.

For local Git commands keep `GIT_NO_LAZY_FETCH=1` and `-c protocol.allow=never` unless a fetch/pull/push is actually needed. Do not change global network, credential, or Git settings.

Read `PC-OFFLINE.json`, `PC-CURRENT.json`, and `OFFLINE.md` for the latest local state. The cloud agent confirmed it has stopped. Its retained `eb8acee` revision is not cached here; do not fetch it during offline mode.

Keep coordinating native tests and builds with the existing local Lumiose project through the ordinary shared lock and its current release/hold messages. Do not queue waiters during a hold, overlap native jobs, alter another project's locks, or stop foreign processes. The standing static-only exception is limited to one ordinary-lock attempt with immediate defer for competing work and a two-second total bound.

Use hidden, muted tests with private save copies and internal scripted input. Do not take desktop focus, send global input, or switch the input desktop. Preserve original games, saves, user settings, servers, and foreign jobs.

Game files may be read and hooked locally. Raw game content, keys, saves, and generated game components stay in the private D: staging area and must never be packaged with the launcher or added to Git. New staging belongs on D:. This workspace contains authored control scripts and project records.

The full native ZA backport and eventual united ZA/SV experience remain active work; offline mode does not reduce their scope. Current playable guaranteed catches and separate game launch routes are intermediate milestones. Distinguish controlled read-only calculation fixtures from verified live gameplay mechanics.

Delegated children (Codex and Claude): follow `.pc-work/CHILD_RULES.md` (no skills, never read large coordination files whole, output ≤20 lines, progress log in D:/Games/Paldea/temp/progress-<TASK>.txt for crash-resume, static work only).
