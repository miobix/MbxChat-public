# MbxChat

[한국어](README.ko.md)

MbxChat is a Telegram bot for practising written Korean, built as a LangGraph agent over local open models. Tell it
something you want to say and it writes the Korean, checks the words in the learners' dictionary and turns the useful
pieces into [Anki](https://apps.ankiweb.net/) cards. In practice mode it sends writing prompts through the day,
grades the answers, remembers repeated mistakes and steers the next prompts at them. Everything runs on one machine
in Docker, the model included; no paid model API is used.

**Demo: [miobix.github.io/MbxChat-public](https://miobix.github.io/MbxChat-public/)**. It replays real bot runs,
recorded from the bot's own code; nothing in it calls a model. The [tour](#tour-of-the-demo) below shows what each
part of it is.

Built in 13 units, one branch and one PR each; how each part works and what was measured is in
[docs/FEATURES.md](docs/FEATURES.md), and `docs/STATUS.md` says where it stands.

## What happens to a message
**Capture**, when the learner sends something they want to say:
1. **Ask first.** Any text is a capture candidate; the bot asks before capturing it. A situation can follow `//`
   (`can we push the meeting // to my boss`).
2. **Agent.** A tool-calling agent (gemma4:e4b through Ollama) decides whether it is a word or a sentence, and
   looks things up itself: the learners' dictionary (krdict), the learner's known grammar and saved terms, and
   optionally example sentences from a companion reading app.
3. **Draft.** A word becomes a card with its dictionary meanings and examples whose stem matches. A sentence gets a
   polite and a casual version and a note, its content words checked in krdict, a critic pass, and up to three
   reusable chunks.
4. **Review.** The learner approves, edits or skips each chunk with a tap. Approved cards go to Anki, or wait in a
   queue while Anki is closed.

**Practice**, after `/practice` or at set times of day:
1. **Prompt.** "Write a sentence with this grammar" or "say this in Korean", from public NIKL lists and sentences
   written for the project.
2. **Grade.** An answer equal to the reference is correct with no model call; anything else goes to the grader
   model, which returns a verdict and a corrected sentence, shown as a word diff.
3. **Remember.** The answer and its correction are aligned morpheme by morpheme to tag the mistake (particle,
   ending, spelling, spacing). The same point missed twice in 30 days becomes a weak point.
4. **Steer.** At most one prompt in three targets a weak point, with a 🎯 line saying why, and grammar points come
   back on a 3/10/30/90-day ladder.

**Scope:** MbxChat serves one learner, and runs more than one learner needs: an MCP tool server, tracing,
Prometheus, Grafana and an alert. Those parts were added on purpose to practise building and running them, and each
is measured as if it mattered.

## Tour of the demo
The demo opens on a feature list (left), a chat that replays the bot's messages and taps (middle), and notes on
what is happening (right). Pick a feature, then a message to send.

**Capture a sentence.** "I'm running ten minutes late // texting a friend": the bot repeats the request and the
situation, gives a polite and a casual Korean version with a note on the difference, then two chunks to review.
Both were approved; Anki was closed during the recording, so the cards are queued.

![A sentence capture: polite and casual Korean, then two chunk cards approved](docs/img/demo-capture-sentence.png)

**Capture a word.** "postpone" becomes 미루다, with its meanings and three examples taken from krdict (the card says
where each example came from), approved as one card.

![A word capture: 미루다 with krdict meanings and examples](docs/img/demo-capture-word.png)

**Grammar lookup.** `/grammar 는데` explains a point from the NIKL grammar list, with its level, register, examples
and the forms it is often confused with. **I know this** hides it from practice. No model is called.

![Grammar lookup for -는데](docs/img/demo-grammar.png)

**Practice and memory.** Two earlier 을/를 slips were seeded, so the prompt is steered at that weak point (🎯 You
missed 책을 2 times). The answer drops the particle; the grader says Nearly and shows the corrected sentence.

![Practice: a prompt steered at a weak point, a missing particle caught](docs/img/demo-practice.png)

## Run it
**Needs:** Docker (Compose 2.18+), git, and [Ollama](https://ollama.com) on the same computer. A GPU is optional:
on a GPU an answer is graded in about 1.4 s, on a CPU in about 11 s ([Hardware](docs/FEATURES.md#hardware)).

1. Create a bot with Telegram's [@BotFather](https://t.me/BotFather) (`/newbot`) and copy its token. Get the
   numeric Telegram user ID of the account that will use it (for example from @userinfobot): the bot answers only
   that user.
2. Pull the model once: `ollama pull gemma4:e4b`.
3. Run:

```sh
git clone https://github.com/miobix/MbxChat-public.git
cd MbxChat-public
cp .env.example .env          # set TELEGRAM_BOT_TOKEN and TELEGRAM_ALLOWED_USER_ID
docker compose up -d --build
curl http://127.0.0.1:8005/health
```

Send `/start` to the bot. After pulling changes, run `docker compose up -d --build` again (plain, with no service
name: `bot` and `mcp` share one image). Every service has `restart: unless-stopped`, so the stack comes back
whenever Docker starts.

**Configuration (`.env`):**

| Variable | Needed for | |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | everything | From @BotFather |
| `TELEGRAM_ALLOWED_USER_ID` | everything | Numeric Telegram ID of the one allowed user; anyone else is ignored |
| `KRDICT_API_KEY` | dictionary checks | Free at https://krdict.korean.go.kr/openApi/openApiInfo; unset = no checks |
| `PRACTICE_TZ`, `PRACTICE_PINGS` | practice pings | IANA zone and local times (default UTC, 10:00, 13:00, 17:00, 21:00); empty = no pings |
| `ANKI_DECK`, `ANKI_WORD_DECK` | Anki | Decks for chunk and word cards (created on first use) |
| `MBXREAD_URL` | optional | A running [MbxRead](https://github.com/miobix/MbxRead-public): library examples and saved terms |
| `CAPTURE_MODEL`, `CAPTURE_MODEL_ID` | optional | Another Ollama model and its digest prefix (checked at startup) |
| `POSTGRES_PASSWORD`, `BACKUP_DIR` | optional | Default `mbxchat`, `./backups`; the database listens on 127.0.0.1 only |

The bot reaches Ollama at `host.docker.internal:11434`. When MbxRead runs on the same machine, its compose `ollama`
service on that port works as is, and both apps share one copy of the model.

**Optional parts:**
- **Anki:** Anki desktop with the AnkiConnect add-on (code `2055492159`), open on the same computer. While Anki is
  closed, approved cards queue and are sent within a minute of it opening (`/queue` shows them).
- **MbxRead:** with `MBXREAD_URL` set, captures also look for example sentences in the MbxRead library, and
  practice can use the words being learned there. Unset, both are off and the rest works the same. Import saved
  terms on the host (the importer doesn't read `.env`):
  `MBXREAD_URL=http://127.0.0.1:8002 python -m mbxchat.importer`.
- **Tracing:** Arize Phoenix at http://127.0.0.1:6006 shows every model and tool call.
- **Monitoring:** Grafana at http://127.0.0.1:3005, Prometheus at http://127.0.0.1:9090. If the bot stops or its
  polling stalls, Alertmanager sends a Telegram message to the allowed chat within about two minutes, and another
  when it recovers.
- All web UIs listen on 127.0.0.1 only and have no login. Don't publish their ports.

The bot handles text only; voice messages are out of scope.

**Backups and moving machines:** the `backup` service writes `mbxchat-<date>.dump` (`pg_dump -Fc`) daily into
`BACKUP_DIR` and keeps the newest 14; a failed dump (say, the database still starting) is retried every 5 minutes
until the day's dump exists (`docker compose logs backup` shows each dump and the first failure). The database holds the captures,
answers and mistake memory, which exist nowhere else, so copy the dumps off the machine. To restore: clone, copy
`.env`, then

```sh
docker compose up -d --wait db
docker compose exec -T db pg_restore -U mbxchat -d mbxchat --clean --if-exists < backups/mbxchat-<date>.dump
docker compose up -d --build
```

**Tests** need Python 3.14 and the database up; dependencies are locked with hashes (`requirements*.txt`, compiled
from `requirements*.in` with pip-tools):

```sh
py -3.14 -m venv .venv                      # Linux/macOS: python3.14 -m venv .venv
.venv/Scripts/python -m pip install --require-hashes -r requirements-dev.txt
docker compose up -d --wait db              # tests use it (127.0.0.1:5434)
.venv/Scripts/python -m pytest tests -q     # offline: Telegram, models, krdict, Anki faked
```

Each test gets a throwaway database, so tests never touch real data. To add a dependency, edit the `.in` file,
recompile `requirements.txt`, then the dev and eval files (they're constrained by it). Evals (`evals/`) score
models on labeled sets and log runs to Phoenix ([docs/SPEC.md](docs/SPEC.md) §9); the demo is rerecorded with
`demo/record.py` (SPEC §7h).

## Results
Every number, how it was measured and what it was compared with is in [docs/FEATURES.md](docs/FEATURES.md).

| What | Result |
|---|---|
| [Grader model](docs/FEATURES.md#choosing-the-model), 6 local models on 66 labeled answers | gemma4:e4b: verdict right on 43, correction right on 52, 2 false alarms on 18 correct answers; 1.4 s median on a GPU |
| [Capture agent](docs/FEATURES.md#capture-from-how-do-i-say-to-anki-cards) against the fixed workflow | the same on sentences, better on words (a real dictionary card instead of an echo), 0.8 to 1.9 s and 2 model calls |
| [Alert](docs/FEATURES.md#monitoring), bot stopped | `BotDown` arrives in Telegram 83 to 88 s later, "resolved" about 60 s after restart |
| [Demo](docs/FEATURES.md#the-recorded-demo) runs kept | 20 of 38, after automatic checks and a read-through; every rejected run kept with its reason |
| [Known problems](docs/FEATURES.md#known-problems) | the grader is soft on missing required grammar (11 of 12 such items not marked wrong) |

## Docs
`docs/FEATURES.md` (how each part works, results, known problems), `docs/STATUS.md` (current state),
`docs/SPEC.md` (what has been built), `docs/DECISIONS.md` (why), `docs/DATA.md` (content sources and licences),
`docs/PUBLIC_COPY.md` (this repository is a sanitized public copy of a private one: what was rewritten, and the
evidence that nothing else was).

## Licence
Code: MIT, see [LICENSE](LICENSE). Content keeps its own licences, listed with attribution in
[docs/DATA.md](docs/DATA.md): NIKL grammar and vocabulary lists (KOGL type 1), krdict text in the demo
(CC BY-SA 2.0 KR).
