# AI Daily Nudge

Every morning I get one short learning nudge by email: an idea, a 15-minute task and a question to think about. It runs free on GitHub Actions and never repeats a topic until all 50 are used.

The first version was an n8n workflow. When my n8n Cloud account asked for a paid plan, the project was rebuilt in Python with AI help.

## How it works

1. **GitHub Actions** starts `nudge.py` around 7:53 AM India time. GitHub can start it late on busy days.
2. **Memory:** `memory.csv` holds every past nudge. The program picks the topic from `topics.json` that was used least.
3. **Writing:** with a Gemini key, the AI writes a fresh nudge. Without a key, or if the AI fails, the hand-written version is sent.
4. **Sending:** with a Gmail app password, it sends a normal email. Without one, it comments on the "Daily nudges" issue and mentions me, so GitHub sends the email.
5. **Saving:** the new row is committed to `memory.csv`, only after the nudge was sent.

## Use it yourself

1. Fork this repo and enable Actions and Issues. It works now, with no keys.
2. Optional: in **Settings → Secrets and variables → Actions**, add these secrets.

| Secret | What it does |
|---|---|
| `GEMINI_API_KEY` | AI-written nudges, using a key from Google AI Studio |
| `GMAIL_ADDRESS` and `GMAIL_APP_PASSWORD` | Sends from your own Gmail |

3. To test, open **Actions → Daily nudge → Run workflow**.

Run it on your computer without sending anything: set `DRY_RUN=true`, then `python nudge.py`. Tests: `pytest`.

## What was fixed

- **Repeated topics.** Before, the model chose the topic and could repeat one under a new name. Now the code chooses it.
- **Too few topics.** The old prompt allowed about eight concepts, so it ran out in about a week. There are 50 now.
- **One point of failure.** If the AI is down, a nudge still arrives.

## The n8n version

It is still here: import `workflow/ai-daily-nudge.json` into n8n, add your sheet ID and email address, and connect Google Sheets, Gmail and OpenAI.
