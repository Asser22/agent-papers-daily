#!/usr/bin/env python3
"""Daily digest of new arXiv papers on LLM agents, reasoning and AI behavior.

Each run asks arXiv for the newest papers in cs.CL, cs.AI, cs.LG and cs.MA,
scores them against the topics below, writes the best ones to
papers/YYYY/YYYY-MM-DD.md, refreshes the README, commits, pushes and sends a
Telegram message with what was added.

Standard library only. Optional: if Ollama is running with a model, each paper
gets a one-line plain-English summary.

    python3 digest.py              # full run
    python3 digest.py --dry-run    # print the digest, change nothing
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SEEN = ROOT / "seen.json"
CONFIG = Path.home() / ".config" / "agent-papers-daily" / "telegram.env"
REPO_URL = "https://github.com/Asser22/agent-papers-daily"
PER_DAY = 5

# Topic -> phrases. A paper's score is the number of topics it touches,
# weighted by where the phrase appears (title counts double).
TOPICS = {
    "LLM agents": ["llm agent", "language agent", "agentic", "autonomous agent", "tool use", "tool-use", "web agent"],
    "Multi-agent": ["multi-agent", "multiagent", "agent society", "agents collaborate", "debate"],
    "Reasoning": ["chain-of-thought", "chain of thought", "reasoning trace", "implicit reasoning", "latent reasoning", "test-time compute"],
    "Faithfulness": ["faithful", "unfaithful", "self-explanation", "introspection", "self-knowledge"],
    "Persona and behavior": ["persona", "personality", "sycophancy", "sycophantic", "theory of mind", "psychology", "deception", "self-preservation"],
    "Alignment and evals": ["ai alignment", "llm alignment", "value alignment", "reward hacking", "agent benchmark", "red teaming", "misalignment", "ai safety"],
}

ATOM = {"a": "http://www.w3.org/2005/Atom"}


def fetch(n: int = 200) -> list[dict]:
    query = "cat:cs.CL OR cat:cs.AI OR cat:cs.LG OR cat:cs.MA"
    url = "http://export.arxiv.org/api/query?" + urllib.parse.urlencode(
        {"search_query": query, "sortBy": "submittedDate", "sortOrder": "descending", "max_results": n}
    )
    req = urllib.request.Request(url, headers={"User-Agent": "agent-papers-daily/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        root = ET.fromstring(r.read())
    papers = []
    for e in root.findall("a:entry", ATOM):
        arxiv_id = e.findtext("a:id", "", ATOM).rsplit("/abs/", 1)[-1]
        papers.append(
            {
                "id": re.sub(r"v\d+$", "", arxiv_id),
                "title": " ".join(e.findtext("a:title", "", ATOM).split()),
                "abstract": " ".join(e.findtext("a:summary", "", ATOM).split()),
                "authors": [a.findtext("a:name", "", ATOM) for a in e.findall("a:author", ATOM)],
                "published": e.findtext("a:published", "", ATOM)[:10],
            }
        )
    return papers


# A paper must be about language models or agents at all before topics count.
GATE = ("language model", "llm", "agent", "transformer", "chain-of-thought")


def score(p: dict) -> tuple[int, list[str]]:
    title, abstract = p["title"].lower(), p["abstract"].lower()
    if not any(g in title or g in abstract for g in GATE):
        return 0, []
    total, hit = 0, []
    for topic, phrases in TOPICS.items():
        s = sum(2 for ph in phrases if ph in title) + sum(1 for ph in phrases if ph in abstract)
        if s:
            total += s
            hit.append(topic)
    return total, hit


def first_sentence(text: str) -> str:
    m = re.match(r"(.+?[.!?])\s", text + " ")
    return (m.group(1) if m else text)[:300]


def ollama_line(p: dict) -> str | None:
    """One plain sentence from a local Ollama model, if one is available."""
    model = os.environ.get("OLLAMA_MODEL")
    if not model:
        return None
    body = json.dumps(
        {
            "model": model,
            "prompt": "In one plain English sentence under 30 words, say what this paper finds.\n\n"
            f"Title: {p['title']}\nAbstract: {p['abstract']}",
            "stream": False,
        }
    ).encode()
    try:
        req = urllib.request.Request("http://localhost:11434/api/generate", data=body, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=120) as r:
            line = json.loads(r.read())["response"].strip().split("\n")[0]
        return line or None
    except Exception:
        return None


def authors(names: list[str]) -> str:
    return ", ".join(names[:4]) + (" et al." if len(names) > 4 else "")


def render(day: str, picks: list[dict]) -> str:
    out = [f"# {day}", "", f"{len(picks)} new papers on LLM agents, reasoning and AI behavior.", ""]
    for i, p in enumerate(picks, 1):
        out += [
            f"## {i}. [{p['title']}](https://arxiv.org/abs/{p['id']})",
            "",
            f"{authors(p['authors'])} · {p['published']} · {', '.join(p['topics'])}",
            "",
            f"> {p['summary']}",
            "",
        ]
    return "\n".join(out)


def update_readme(day: str, picks: list[dict], total_days: int, total_papers: int) -> None:
    readme = (ROOT / "README.md").read_text()
    latest = [f"**{day}** ([full digest](papers/{day[:4]}/{day}.md))", ""]
    latest += [f"- [{p['title']}](https://arxiv.org/abs/{p['id']}). {', '.join(p['topics'])}" for p in picks]
    latest += ["", f"{total_papers} papers across {total_days} days so far. [Browse the archive](papers/)."]
    block = "<!-- latest:start -->\n" + "\n".join(latest) + "\n<!-- latest:end -->"
    readme = re.sub(r"<!-- latest:start -->.*<!-- latest:end -->", block, readme, flags=re.S)
    (ROOT / "README.md").write_text(readme)


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()


def telegram(text: str) -> None:
    if not CONFIG.exists():
        return
    env = dict(line.split("=", 1) for line in CONFIG.read_text().split() if "=" in line)
    data = urllib.parse.urlencode(
        {"chat_id": env["TELEGRAM_CHAT_ID"], "text": text, "disable_web_page_preview": "true"}
    ).encode()
    urllib.request.urlopen(f"https://api.telegram.org/bot{env['TELEGRAM_BOT_TOKEN']}/sendMessage", data=data, timeout=30)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    day = dt.date.today().isoformat()
    target = ROOT / "papers" / day[:4] / f"{day}.md"
    seen = set(json.loads(SEEN.read_text())) if SEEN.exists() else set()

    if not args.dry_run:
        git("pull", "--rebase", "--autostash", "--quiet")
    if target.exists() and not args.dry_run:
        print(f"{day} already done")
        return

    fresh = [p for p in fetch() if p["id"] not in seen]
    ranked = []
    for p in fresh:
        s, topics = score(p)
        if s:
            ranked.append((s, p, topics))
    ranked.sort(key=lambda t: -t[0])
    picks = []
    for _, p, topics in ranked[:PER_DAY]:
        p["topics"] = topics
        p["summary"] = ollama_line(p) or first_sentence(p["abstract"])
        picks.append(p)

    if not picks:
        telegram(f"agent-papers-daily {day}: no matching papers today, nothing committed.")
        print("no matching papers")
        return

    text = render(day, picks)
    if args.dry_run:
        print(text)
        return

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text + "\n")
    seen.update(p["id"] for p in picks)
    SEEN.write_text(json.dumps(sorted(seen), indent=0) + "\n")
    days = sorted((ROOT / "papers").rglob("*.md"))
    update_readme(day, picks, len(days), len(seen))

    git("add", "-A")
    git("commit", "--quiet", "-m", f"Digest for {day}: {len(picks)} papers")
    git("push", "--quiet")
    sha = git("rev-parse", "--short", "HEAD")

    lines = [f"✅ agent-papers-daily {day}: {len(picks)} papers committed ({sha})"]
    lines += [f"• {p['title']}" for p in picks]
    lines += [f"{REPO_URL}/blob/main/papers/{day[:4]}/{day}.md"]
    telegram("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # tell the phone, then fail loudly for the log
        try:
            telegram(f"⚠️ agent-papers-daily failed: {exc}")
        finally:
            raise
