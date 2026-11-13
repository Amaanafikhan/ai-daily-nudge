# AI Daily Nudge

An n8n workflow that emails me one short learning nudge every morning: a concept, a 15-minute task, and a reflection question. It uses a Google Sheet as memory, so it doesn't teach the same concept twice.

## How it works

1. **Schedule Trigger** runs every day at 8 AM.
2. **Get row(s) in sheet** reads every past nudge from the log sheet. This is the agent's memory.
3. **Message a model** (GPT-4o-mini) gets the list of concepts already taught and is told not to repeat them. It returns JSON: `concept` and `full_message`.
4. **Parse nudge** (Code node) pulls the text out of the model response and parses the JSON. If the model doesn't return valid JSON, the text is still sent and the concept is logged as `unknown`.
5. **Send a message** (Gmail) emails the nudge as plain text, with the concept in the subject line.
6. **Append row in sheet** saves today's date, concept and message, so tomorrow's run knows about it.

## Setup

1. In n8n, go to **Workflows → Import from file** and choose `workflow/ai-daily-nudge.json`.
2. Create a Google Sheet with three columns in row 1: `date`, `concept`, `full_message`.
3. In both Google Sheets nodes, replace `YOUR_GOOGLE_SHEET_ID` with your sheet's ID (the long part of its URL).
4. In **Send a message**, replace `YOUR_EMAIL@example.com` with your address.
5. Connect your own credentials to the Google Sheets, Gmail and OpenAI nodes.
6. Click **Execute workflow** once to test, then activate it.

## What I fixed from my first version

- **The memory wasn't working.** The concept column was saved as a fixed test value, so the model never saw the real past topics and could repeat them. It now saves the concept the model actually chose. Old test rows are ignored in the prompt.
- **The email was raw JSON.** It now sends only the nudge text.
- **Duplicate runs.** The sheet node returns one item per row, so the model and the email could run once per row. The model step now runs once, and the extra direct link from the sheet to Gmail is gone.
- **First run.** The sheet node now passes data on even when the sheet is empty.

## What I'm still figuring out

- How to check the quality of each nudge automatically, instead of reading them myself.
- Whether the model really stops repeating similar concepts that have different names.
