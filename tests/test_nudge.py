import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))
import nudge

TOPICS = json.loads((nudge.FOLDER / "topics.json").read_text(encoding="utf-8"))


@pytest.fixture
def sent(tmp_path, monkeypatch):
    for name in ("GEMINI_API_KEY", "GMAIL_ADDRESS", "GMAIL_APP_PASSWORD", "FORCE", "DRY_RUN"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(nudge, "MEMORY", tmp_path / "memory.csv")
    box = []
    monkeypatch.setattr(nudge, "send_github", lambda subject, text: box.append(("github", subject, text)))
    monkeypatch.setattr(nudge, "send_gmail", lambda subject, text: box.append(("gmail", subject, text)))
    return box


def test_topics_are_complete_and_unique():
    assert len({topic["concept"] for topic in TOPICS}) == len(TOPICS)
    assert all(all(topic.values()) for topic in TOPICS)


def test_no_topic_repeats_until_all_are_used(sent, monkeypatch):
    monkeypatch.setenv("FORCE", "true")
    for _ in range(len(TOPICS) + 1):
        nudge.main()
    subjects = [subject.split(": ", 1)[1] for _, subject, _ in sent]
    assert len(set(subjects[:-1])) == len(TOPICS)
    assert subjects[-1] == subjects[0]


def test_only_one_nudge_a_day(sent):
    nudge.main()
    nudge.main()
    assert len(sent) == 1


def test_gmail_is_used_when_the_password_is_set(sent, monkeypatch):
    monkeypatch.setenv("GMAIL_ADDRESS", "a@example.com")
    monkeypatch.setenv("GMAIL_APP_PASSWORD", "x")
    nudge.main()
    assert sent[0][0] == "gmail"


def test_ai_text_is_used(sent, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    text = "A fresh explanation. " * 6
    monkeypatch.setattr(nudge, "call_api", lambda *a: {"candidates": [{"content": {"parts": [{"text": text}]}}]})
    nudge.main()
    assert sent[0][2] == text.strip()
    assert nudge.read_memory()[0]["written_by"] == "gemini"


def test_ai_failure_still_sends_a_nudge(sent, monkeypatch):
    def fail(*args):
        raise OSError("429")
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    monkeypatch.setattr(nudge, "call_api", fail)
    nudge.main()
    assert "15-minute task" in sent[0][2]
    assert nudge.read_memory()[0]["written_by"] == "hand"


def test_nothing_is_remembered_when_sending_fails(sent, monkeypatch):
    def fail(*args):
        raise OSError("no network")
    monkeypatch.setattr(nudge, "send_github", fail)
    with pytest.raises(OSError):
        nudge.main()
    assert nudge.read_memory() == []
