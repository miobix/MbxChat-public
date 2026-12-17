# STATUS (living state: rewrite in place, prune finished steps)

**Phase:** SPEC §8 units 0-11 are done (cycles 1-3), unit 12 is in review. The bot is in use; work
from here is shaped by that use. New work starts as a SPEC change plus a branch and PR on this repository.

**Unit 12 (real-use notes, SPEC §7i) is in review.** Phone check: on a grammar prompt with a
word, tap 🔤 and approve the card; ask "what's X in Korean?", tap 💬 Answer it, then ➕ Save.

**For the user, later:** proofread g67-g84 in `evals/grader_set.md`.

**On hold until there is more real-use data (user):** grader and model work.

## Next session: blind agent audit (as done on MbxRead)
Run the prompt below before any new unit; no fixes in that pass. Fill the placeholders for this
repo: live resources are `db` `127.0.0.1:5434`, bot health `:8005`, `phoenix` `:6006`,
`prometheus` `:9090`, `grafana` `:3005`, Ollama `:11434`, AnkiConnect `:8765`, MbxRead `:8002`,
`.env` (token, krdict key) and `./backups`; no-call APIs are krdict and Telegram. Agent 3's "UI"
is the Telegram buttons and free-text routing; agent 5's domain is grading (`grade()` and the
chunked correction), with spacing-only fixes staying `correct` already decided. The bot reaches
Telegram by long polling (`run_polling` in `mbxchat/__main__.py`); secrets are
`TELEGRAM_BOT_TOKEN`, `TELEGRAM_ALLOWED_USER_ID` and `KRDICT_API_KEY`; no paid API keys. The
Ollama on `127.0.0.1:11434` belongs to MbxRead's compose stack and is shared with it. Delete this
section once the audit's pick list is handed over.

```
Run a blind audit of this repo with six fresh-context agents in parallel, then curate one pick list. No fixes in this pass.

## Setup (do this before spawning anything)
1. Read the repo's CLAUDE.md, README and living-state doc so you know how it runs, where the live data is, and which ports and services are live. The agents get none of this beyond what the brief below says.
2. Make a scratch sandbox per agent that needs to run things: its own git clone under the scratchpad, its own empty database / data dir, and its own port. Write each agent's exact env (DATABASE_URL or data path, port) into its brief.
3. List every live resource (db URLs, ports, volumes, files, external accounts) and every default that points at one. Any script whose default config reaches live data is a hazard: name it in the briefs. Note how the bot reaches Telegram (polling or webhook), which env vars hold the token, chat IDs and API keys, and that the Ollama on 127.0.0.1:11434 is shared with MbxRead.
4. No clone gets a copy of the real `.env`. Each clone gets a `.env` built from `.env.example` with a fake bot token (e.g. `000000:fake`, unless I hand you a separate test bot's token for this audit), fake chat/user IDs, and empty or fake API keys.

## Agent briefs
Each agent gets ONLY: the repo path (its clone), its target, its sandbox env, and the safety rules. No design rationale, no session history, no list of known issues. Ask each for findings in this shape: what, file:line, concrete failure scenario, suggested fix, and how it was confirmed (probe test run / code read / plausible).

1. **Vulnerabilities**: network exposure, auth, injection (SQL, HTML into downstream tools), uploads and archives (size caps, zip bombs), SSRF from outbound fetches, secrets in code.
2. **Error handling + data integrity**: transactions left poisoned after an error, partial commits, long jobs that lose progress on a crash, swallowed errors, raw 500s, retries, timeouts, races between concurrent writes, uniqueness and normalization gaps.
3. **User mistakes (UI-facing)**: what one wrong tap or click destroys. Deletes with no confirm, dismissals that drop unsaved input, actions with no undo, states the user can't get out of.
4. **Fresh setup**: follow the README on a clean clone as a newcomer would. Report every stumble and every place the docs disagree with the code. Most dangerous agent: sandbox it hardest (see rules).
5. **Domain correctness: <the app's core logic, e.g. "the tokenizer/lemmatizer", "the scheduler", "the pricing math">**. Build a realistic test set of <inputs>, run them through the code, and report the error rate and the patterns behind the misses. <List borderline cases already decided so they aren't re-flagged.>
6. **Ponytail**: run `/ponytail-audit` in the main session instead of spawning an agent (cheap; it covers over-engineering).

## Safety rules (paste these into every brief verbatim)
- Work only in your clone at <path>. Never edit the main working tree.
- Your database/data is <sandbox env> and nothing else. Set it explicitly in every command. Never rely on a code default or the repo's .env: <name the defaults that point at live data>.
- Never connect to <live ports / db / services>. Never stop, restart or kill containers or processes you didn't start.
- Commands that may write: only against your sandbox. Before running ANY script, read its argument handling first (a script that treats `--help` as a path once wiped real data).
- No outbound calls to rate-limited or paid third-party APIs (<list, e.g. krdict, DeepL>). Mock them or skip.
- Read-only on git: no commits, pushes, branches on the remote, PRs or issues.
- Never use the real Telegram bot token, never start the bot's polling loop or set a webhook against it, and never send a message to a real chat. If a check needs the bot running, use the fake token and mock the Telegram API (or the test bot I provide, if any).
- If you see a real-looking token in any file, environment or log, don't use it. Report where it is, with the value redacted.
- No calls to paid APIs. Mock them.
- Don't load models into or send load to the shared Ollama on 11434. Mock it, or report "needs live model" and stop there.
- If anything you ran reached Telegram, a paid API or the live Ollama, stop and report it first.
- If something you ran touched data outside your sandbox, stop and report it first.

## After the agents return
1. Dedupe. A finding from 2-3 agents independently is the strongest signal; say so.
2. Verify the top claims yourself by reading the code. Mark verified items ✔, and the rest as probe-confirmed or plausible.
3. Check the live data wasn't touched (row counts or file timestamps against before). Check that the live bot still answers and that its logs show no `409 Conflict` (`terminated by other getUpdates request`) during the audit window.
4. Write `docs/AUDIT_<date>.md` (ephemeral, state that in its first line): tiers (1 data loss/exposure, 2 user-facing loss/wrong data, 3 robustness, 4 setup/docs drift, then ponytail). Each line has what, where, fix, and which agents found it.
5. Append to the decision log how it ran, the token cost and the value of each agent, and any incident.
6. Hand me the pick list. I choose what gets fixed.
```

## What the app is, in one paragraph
Capture (units 3, 7) runs as a tool-calling agent: words get a krdict card, sentences a chunked
correction, both to Anki through an outbox (unit 4). Practice (units 5, 8) serves grammar and
translate prompts, grades them with `gemma4:e4b` (chosen in 6b on a labeled set, GPU), resurfaces
grammar points on a 3/10/30/90-day ladder and steers one prompt in three to repeated mistakes.
Monitoring (unit 9) is Prometheus, Grafana and a `BotDown` alert; the recorded demo (unit 10) and
this public repository (unit 11) are the public face. Each step's reasons are in DECISIONS.

## Later
- **Candidate unit: eval audit + decider shadow trial.** (1) Audit `evals/grader_set.md` and the
  model-choice runs before more model work: guess floors (an always-`correct` grader, the most
  common verdict per item type), reader probes with gold answers rephrased, tune/confirm split,
  paired sign test instead of raw score gaps. (2) Run a Strands-style decider beside the current
  router classifier in shadow mode (both decide, the current one acts, disagreements logged and
  judged), so routing work gets real-use data while grader work stays on hold. Reference:
  https://strandsagents.com/blog/amazon-saves-millions-replacing-sonnet-with-strands-decider/
- **Revisit memory with more data (user):** thresholds (2 in 30 days, one in three steered),
  tagging quality (`other` share, the 습니다 → 어요 register case), and an agent choosing the next
  drill once there are a few hundred graded answers.
- **Long multi-clause sentences** (conditionals, counterfactuals) are what writing practice
  should push toward; a candidate for generated prompts once memory has data.
- **Open question (user): spacing slips.** `grade()` compares with spaces stripped, so a
  spacing-only fix keeps the verdict `correct`. Spacing slips are now recorded in `mistake`.
- **Later, not now (user):** move the benchmark core (grader set + harness + results log) into
  a standalone project, run once a month against new model versions.
- **Practice is shaped by use:** the user tweaks prompts, mix and grading as real use shows what
  to change; record each change in DECISIONS.
- **Retention, revisit at the next hardening pass:** none is needed yet (sizes in DECISIONS
  "Cycle 3 hardening pass"). Checkpoints grow about 17 kB per capture, the largest unbounded
  one. Backups sit on the same disk as the database; copying them off the machine is the
  user's call.
- **Idea for next cycle, unscoped (user): "how would a native reply to X".** Capture today is
  "how do I say this"; this is the reverse: paste what a Korean speaker said (plus optionally
  what the user replied) and get natural replies, as a post-conversation review ("I said A,
  what would have gone better?"). May be out of scope; decide at cycle planning.
- **Skill proposal, on hold:** `capture-smoke` (scratch-DB traced capture).
- **Spacing corrections feel like noise (user, from real use).** Look at real graded examples
  after the trailing-punctuation diff fix has been in use for a while: part of the noise may
  have been that display bug. Then decide: stricter, explained, or shown apart.
- **Screenshots:** `docs/img/` is taken with headless Chrome (commands in DECISIONS
  2026-11-25 "Real-use fixes"); retake after a demo page change.

## Facts
- Remote: `miobix/MbxChat-public`, public. The private `miobix/MbxChat` is a read-only archive
  (archived on GitHub; PRs #1-#19, commit map in `docs/PUBLIC_COPY.md`). Ruleset `main`: PR
  required, checks `test`, `demo`, `image` must pass, no force push or deletion. The user merges
  every PR on GitHub.
- Compose (`name: mbxchat`, `restart: unless-stopped`): `bot` (health `127.0.0.1:8005`), `mcp`
  (tool server on the bot's image, compose network only, `mcp:8006/mcp`), `db`
  (`127.0.0.1:5434`, user and database `mbxchat`), `phoenix` (`127.0.0.1:6006`, auth off),
  `backup` (`pg_dump` every 24 h from container start to `./backups`, newest 14; restore in
  README, proved in each hardening pass). **Rebuild with plain `docker compose up -d --build`**:
  naming only `bot` leaves `mcp` on old code. Rebuilds leave dangling images:
  `docker image prune -f --filter label=com.docker.compose.project=mbxchat`.
- Monitoring (SPEC §7g): `prometheus` (`127.0.0.1:9090`, 30 days), `grafana` (`127.0.0.1:3005`,
  no login, dashboard provisioned from `monitoring/grafana/`), `alertmanager` (network only;
  `BotDown` to the allowed chat). Rule tests: `monitoring/alerts_test.yml` via `promtool` in CI.
- Demo (SPEC §7h): `demo/index.html` + `demo/conversations.json`, live at
  https://miobix.github.io/MbxChat-public/; rerecord with the `record-demo` skill after any
  change to what the bot sends. Preview: `python -m http.server` in `demo/`, then
  `http://127.0.0.1:8000/#0`…`#3`.
- Config in `.env`: `KRDICT_API_KEY` (set), `MBXREAD_URL=http://host.docker.internal:8002`
  (set), `CAPTURE_MODE` (unset = agent), `ANKI_WORD_DECK` (unset = `MbxChat::Words`).
- Practice (SPEC §7d, §7f): `/practice`, `/stop`, `/pause`, `/weak`; pings in `PRACTICE_TZ`.
  Tables `session`, `prompt` (`pick` new/due/weak, `focus`), `drill` (grammar points; old
  capture and sentence rows ignored), `mistake`, `setting`. Free-text routing: SPEC §7e.
- `/` menu: set at startup for the allowed chat only. `/demo` is a UI preview; remove it once
  real flows replace it.
- Capture: workflow (SPEC §7c) and agent (SPEC §7e, default). A pending ✏️ edit lives in memory
  (a restart forgets it). Model `gemma4:e4b` (ID `dc35e8d9c606`, checked at startup) on
  MbxRead's Ollama :11434, GPU.
- Anki (SPEC §7): chunks → deck `MbxChat::Chunks`, note type `MbxChat Chunk`; words →
  `ANKI_WORD_DECK`, note type `MbxChat Word` (template changes in code do not reach an existing
  note type). AnkiConnect at `host.docker.internal:8765`; both outboxes retried every 60 s.
- Shutdown: `post_stop` cancels the two background loops and `main` closes the checkpointer
  pool, so a stop logs nothing past "Application.stop() complete".
- krdict: `krdict_cache` table, `krdict_last` / `krdict_blocked_until` in `setting`.
- Lockfiles: use the `lockfile-recompile` skill (keeps the `pywin32` Windows marker).
- Errors: reported in the chat, except Telegram network errors (logged; polling retries alone).
  `httpx` logging is held at WARNING because request URLs contain the token.
- Evals: on the host (`requirements-eval.txt`, `PYTHONUTF8=1` when output goes to a file):
  `evals.grader_eval`, `evals.capture_side_by_side`, `evals.tool_calling`; needing `mcp`: the
  `eval-in-container` skill (`evals.capture_ab`). Results in `evals/results/`.
- Tests: 159 passing (`.venv/Scripts/python -m pytest tests -q`), need
  `docker compose up -d --wait db`; Telegram, Anki, model, krdict HTTP and MbxRead faked.
- Content: one `item` table (kinds grammar, sentence, word, term). Public pools (`data/`) are
  upserted at every bot start; MbxRead terms via `MBXREAD_URL=http://127.0.0.1:8002
  .venv/Scripts/python -m mbxchat.importer` on the host (refuses an answer with under half the
  stored count). Nothing reads MbxWrite. Provenance in `docs/DATA.md`. Known grammar in
  `known_grammar`; basics seeded on the first import only.
