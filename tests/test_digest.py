"""Checks on picking and rendering. No network."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import digest


def paper(n, title):
    return {"id": str(n), "title": title, "abstract": "We study an LLM. We find that it works.",
            "authors": ["A"], "published": "2026-12-22"}


def test_seen_and_off_topic_papers_are_not_picked():
    topics = digest.AREAS["llm-agents"]["topics"]
    papers = [paper(1, "Tool use in LLM agents"), paper(2, "Tool use for LLM apps"), paper(3, "LLM poetry")]
    assert [p["id"] for p in digest.choose(papers, {"1"}, topics)] == ["2"]


def test_day_is_capped_and_never_padded():
    topics = digest.AREAS["llm-agents"]["topics"]
    papers = [paper(n, "Tool use in LLM agents") for n in range(20)]
    assert len(digest.choose(papers, set(), topics)) == digest.MAX_PER_DAY
    assert digest.choose([paper(1, "LLM poetry")], set(), topics) == []


def test_page_names_its_subject():
    picks = digest.choose([paper(1, "Tool use in LLM agents")], set(), digest.AREAS["llm-agents"]["topics"])
    text = digest.render("2026-12-23", picks, "LLM agents")
    assert "1 new paper on LLM agents." in text
    assert "**Finding:** We find that it works." in text
