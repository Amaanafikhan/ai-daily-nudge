"""Sends one short learning nudge a day. GitHub Actions runs this file every morning."""
import csv
import json
import os
import smtplib
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from pathlib import Path

FOLDER = Path(__file__).parent
MEMORY = FOLDER / "memory.csv"
IST = timezone(timedelta(hours=5, minutes=30))
ISSUE_TITLE = "Daily nudges"


def call_api(url, headers, data=None):
    body = json.dumps(data).encode() if data is not None else None
    request = urllib.request.Request(url, body, {"Content-Type": "application/json", **headers})
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def read_memory():
    if not MEMORY.exists():
        return []
    with open(MEMORY, newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def save_memory(row):
    new_file = not MEMORY.exists()
    with open(MEMORY, "a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, ["date", "concept", "written_by", "message"], lineterminator="\n")
        if new_file:
            writer.writeheader()
        writer.writerow(row)


def pick_topic(topics, memory):
    """The topic taught the fewest times, in list order. Nothing repeats until every topic is used."""
    taught = [row["concept"] for row in memory]
    return min(topics, key=lambda topic: taught.count(topic["concept"]))


def written_by_hand(topic):
    return f"{topic['idea']}\n\n15-minute task: {topic['task']}\n\nThink about it: {topic['question']}"


def written_by_ai(topic, memory):
    """Ask Gemini (free tier) for a fresh version of today's topic."""
    earlier = [row["message"] for row in memory if row["concept"] == topic["concept"]]
    prompt = (
        "You are a friendly mentor for Amaan, a Python and Django fresher who builds AI automations "
        "and is looking for his first developer job.\n"
        f"Today's topic: {topic['concept']}. Facts to stay close to: {topic['idea']}\n"
        "Write a nudge under 120 words in simple English: explain the idea with one everyday analogy, "
        "give one specific 15-minute task on a laptop, and end with one reflection question. "
        "Plain text only. No markdown, no emojis, no greeting."
    )
    if earlier:
        prompt += f"\nHe already read this version, so use a new angle and a new task:\n{earlier[-1]}"
    model = os.getenv("GEMINI_MODEL") or "gemini-3.5-flash-lite"
    reply = call_api(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        {"x-goog-api-key": os.environ["GEMINI_API_KEY"]},
        {"contents": [{"parts": [{"text": prompt}]}]},
    )
    text = "".join(part.get("text", "") for part in reply["candidates"][0]["content"]["parts"]).strip()
    if len(text) < 80:
        raise ValueError("the AI reply was too short")
    return text


def write_message(topic, memory):
    if os.getenv("GEMINI_API_KEY"):
        try:
            return written_by_ai(topic, memory), "gemini"
        except Exception as error:  # limit reached, model renamed, no internet: still send something
            print("AI failed, using the hand-written nudge:", type(error).__name__, error)
    return written_by_hand(topic), "hand"


def send_gmail(subject, text):
    address = os.environ["GMAIL_ADDRESS"]
    mail = EmailMessage()
    mail["Subject"], mail["From"], mail["To"] = subject, address, address
    mail.set_content(text)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=60) as server:
        server.login(address, os.environ["GMAIL_APP_PASSWORD"].replace(" ", ""))
        server.send_message(mail)


def send_github(subject, text):
    """No password needed: comment on one issue and mention the owner, so GitHub emails him."""
    repo = os.environ["GITHUB_REPOSITORY"]
    base = f"https://api.github.com/repos/{repo}/issues"
    headers = {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Accept": "application/vnd.github+json"}
    found = [issue for issue in call_api(f"{base}?state=open&creator=github-actions%5Bbot%5D", headers)
             if issue["title"] == ISSUE_TITLE]
    issue = found[0] if found else call_api(
        base, headers, {"title": ISSUE_TITLE, "body": "One learning nudge is posted here every morning."})
    call_api(f"{base}/{issue['number']}/comments", headers,
             {"body": f"### {subject}\n\n{text}\n\n@{repo.split('/')[0]}"})


def main():
    now = datetime.now(IST)
    today = now.strftime("%Y-%m-%d")
    memory = read_memory()
    if os.getenv("FORCE") != "true" and any(row["date"] == today for row in memory):
        print("Today's nudge was already sent.")
        return
    topics = json.loads((FOLDER / "topics.json").read_text(encoding="utf-8"))
    topic = pick_topic(topics, memory)
    text, author = write_message(topic, memory)
    subject = f"Daily nudge, {now:%d %b}: {topic['concept']}"
    if os.getenv("DRY_RUN") == "true":
        print(subject, text, sep="\n\n")
        return
    if os.getenv("GMAIL_ADDRESS") and os.getenv("GMAIL_APP_PASSWORD"):
        send_gmail(subject, text)
        print("Sent by Gmail:", subject)
    else:
        send_github(subject, text)
        print("Sent by GitHub:", subject)
    save_memory({"date": today, "concept": topic["concept"], "written_by": author, "message": text})


if __name__ == "__main__":
    sys.exit(main())
