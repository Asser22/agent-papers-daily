#!/usr/bin/env python3
"""Daily digest of new arXiv papers on AI psychology.

AI psychology here means studying language models and agents the way
psychology studies people: theory of mind, personality and personas,
emotion, cognitive biases, self-knowledge, sycophancy and deception, moral
judgment, and how agents behave together.

Each run asks arXiv for the newest papers in cs.CL, cs.AI, cs.HC, cs.CY, cs.MA
and cs.LG that mention these themes, scores them against the topics below,
writes the best ones to papers/YYYY/YYYY-MM-DD.md, refreshes the README,
commits, pushes and sends a Telegram message with what was added.

Standard library only, no language model needed: each entry shows the
abstract's opening line and the sentence that states the main finding.

    python3 digest.py              # full run
    python3 digest.py --dry-run    # print the digest, change nothing
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import random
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
# Papers per day, picked at random in this range. Each paper is its own commit.
PER_DAY = (3, 9)

# Topic -> phrases. A paper's score is the number of phrase hits, weighted by
# where the phrase appears (title counts triple). Psychology topics come first
# and carry the weight; the last two only break ties.
TOPICS = {
    "Theory of mind": ["theory of mind", "false belief", "false-belief", "mental state", "perspective-taking", "perspective taking", "social cognition", "social reasoning", "belief tracking"],
    "Personality and persona": ["personality", "big five", "big-five", "persona", "role-play", "roleplay", "psychometric", "character consistency", "trait"],
    "Emotion and empathy": ["emotion", "emotional", "empathy", "empathetic", "affective"],
    "Cognitive biases": ["cognitive bias", "anchoring", "framing effect", "heuristics and biases", "human-like cognition", "cognitive science", "cognitive psychology", "dual-process"],
    "Machine psychology": ["machine psychology", "psychology of", "psychological", "psychologist", "human subjects", "behavioral experiment", "cognitive profile"],
    "Self-knowledge": ["introspection", "introspective", "self-awareness", "self-knowledge", "metacognition", "metacognitive", "self-report", "self-model", "situational awareness"],
    "Sycophancy and deception": ["sycophancy", "sycophantic", "deception", "deceptive", "manipulation", "persuasion", "self-preservation", "scheming", "sandbagging"],
    "Morality and values": ["moral", "morality", "value alignment", "human values", "ethical judgment"],
    "Agents in society": ["agent society", "social simulation", "generative agents", "multi-agent", "emergent behavior", "cooperation", "social dilemma"],
    "Human-AI interaction": ["anthropomorph", "trust in ai", "human-ai interaction", "parasocial", "user wellbeing", "mental health"],
    "Reasoning (tiebreak)": ["chain-of-thought", "chain of thought", "faithful", "implicit reasoning", "latent reasoning"],
    "Agents (tiebreak)": ["llm agent", "language agent", "agentic"],
}
TIEBREAK = {"Reasoning (tiebreak)", "Agents (tiebreak)"}

# Narrow the arXiv request to papers that mention at least one theme.
QUERY_TERMS = [
    "theory of mind", "personality", "persona", "psychology", "psychological", "emotion", "empathy",
    "cognitive bias", "introspection", "metacognition", "self-awareness", "sycophancy", "deception",
    "manipulation", "moral", "social simulation", "anthropomorphism", "social cognition",
]
CATS = ["cs.CL", "cs.AI", "cs.HC", "cs.CY", "cs.MA", "cs.LG"]

ATOM = {"a": "http://www.w3.org/2005/Atom"}


def fetch(n: int = 300) -> list[dict]:
    cats = " OR ".join(f"cat:{c}" for c in CATS)
    terms = " OR ".join(f'abs:"{t}"' if " " in t else f"abs:{t}" for t in QUERY_TERMS)
    query = f"({cats}) AND ({terms})"
    url = "http://export.arxiv.org/api/query?" + urllib.parse.urlencode(
        {"search_query": query, "sortBy": "submittedDate", "sortOrder": "descending", "max_results": n}
    )
    req = urllib.request.Request(url, headers={"User-Agent": "agent-papers-daily/2.0"})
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


# A paper must be about language models or AI agents before topics count.
GATE = ("language model", "llm", "gpt", "chatbot", "generative agent", "foundation model",
        "ai assistant", "conversational agent", "ai agent", "language agent", "ai system")


def score(p: dict) -> tuple[int, list[str]]:
    title, abstract = p["title"].lower(), p["abstract"].lower()
    if not any(g in title or g in abstract for g in GATE):
        return 0, []
    total, hit = 0, []
    for topic, phrases in TOPICS.items():
        s = sum(3 for ph in phrases if ph in title) + sum(1 for ph in phrases if ph in abstract)
        if not s:
            continue
        if topic in TIEBREAK:
            total += 1
        else:
            total += s
            hit.append((s, topic))
    hit.sort(key=lambda t: -t[0])  # strongest topic first
    return (total, [t for _, t in hit]) if hit else (0, [])


def sentences(text: str) -> list[str]:
    return [x.strip() for x in re.split(r"(?<=[.!?])\s+(?=[A-Z(])", text) if x.strip()]


FINDING = re.compile(
    r"\b(we (find|show|observe|demonstrate|reveal|uncover)|results (show|reveal|indicate|suggest)|"
    r"(our|these) (findings|results|experiments|analyses)|reveals?|shows? that|find that|suggest(s)? that)\b",
    re.I,
)


def summarize(p: dict) -> tuple[str, str]:
    """The abstract's opening sentence and the sentence that states the main finding."""
    sents = sentences(p["abstract"]) or [p["abstract"]]
    opening = sents[0]
    finding = next((x for x in sents[1:] if FINDING.search(x)), sents[-1] if len(sents) > 1 else "")
    return clip(opening), clip(finding)


def clip(text: str, n: int = 450) -> str:
    return text if len(text) <= n else text[:n].rsplit(" ", 1)[0] + "..."


def authors(names: list[str]) -> str:
    return ", ".join(names[:4]) + (" et al." if len(names) > 4 else "")


def render(day: str, picks: list[dict]) -> str:
    out = [f"# {day}", "", f"{len(picks)} new papers on AI psychology.", ""]
    for i, p in enumerate(picks, 1):
        out += [
            f"## {i}. [{p['title']}](https://arxiv.org/abs/{p['id']})",
            "",
            f"{authors(p['authors'])} · {p['published']} · {', '.join(p['topics'])}",
            "",
        ]
        if not p.get("described", True):
            continue
        out += [f"**Question:** {p['opening']}", ""]
        if p["finding"]:
            out += [f"**Finding:** {p['finding']}", ""]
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


def publish(day: str, branch: str, papers: int, commits: int) -> None:
    """Open a pull request for the day's branch and merge it, keeping every commit.

    Falls back to pushing straight to main if the GitHub CLI is unavailable.
    """
    try:
        git("push", "--quiet", "-u", "origin", branch)
        gh = ["gh", "--repo", "Asser22/agent-papers-daily"]
        body = f"{papers} new AI psychology papers, {commits} commits. Opened and merged by digest.py."
        subprocess.run([*gh[:1], "pr", "create", *gh[1:], "--base", "main", "--head", branch,
                        "--title", f"Digest for {day}", "--body", body],
                       cwd=ROOT, check=True, capture_output=True, text=True)
        subprocess.run([*gh[:1], "pr", "merge", *gh[1:], branch, "--merge", "--delete-branch"],
                       cwd=ROOT, check=True, capture_output=True, text=True)
        git("checkout", "--quiet", "main")
        git("pull", "--quiet", "--ff-only")
    except (subprocess.CalledProcessError, FileNotFoundError):
        git("checkout", "--quiet", "main")
        git("merge", "--quiet", "--ff-only", branch)
        git("push", "--quiet")
        subprocess.run(["git", "push", "--quiet", "origin", "--delete", branch], cwd=ROOT, capture_output=True)
    finally:
        subprocess.run(["git", "branch", "-D", branch], cwd=ROOT, capture_output=True)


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
    want = random.randint(*PER_DAY)
    # Keep the day varied: at most two papers led by the same topic, relaxed
    # only if that leaves the day short.
    picks, led, spare = [], {}, []
    for _, p, topics in ranked:
        p["topics"] = topics
        if led.get(topics[0], 0) >= 2:
            spare.append(p)
            continue
        led[topics[0]] = led.get(topics[0], 0) + 1
        picks.append(p)
    picks = (picks + spare)[:want]
    for p in picks:
        p["opening"], p["finding"] = summarize(p)

    if not picks:
        telegram(f"agent-papers-daily {day}: no matching papers today, nothing committed.")
        print("no matching papers")
        return

    text = render(day, picks)
    if args.dry_run:
        print(text)
        return

    # Two commits per paper: first the entry (title, authors, link), then its
    # summary (the question it asks and what it found).
    target.parent.mkdir(parents=True, exist_ok=True)
    branch = f"digest/{day}"
    git("checkout", "--quiet", "-B", branch)
    days = len(list((ROOT / "papers").rglob("*.md"))) + 1
    commits = 0
    for i, paper in enumerate(picks, 1):
        short = paper["title"] if len(paper["title"]) <= 80 else paper["title"][:80].rsplit(" ", 1)[0] + "..."
        for described, msg in ((False, f"{day}: add {short}"), (True, f"{day}: summarize {short}")):
            paper["described"] = described
            target.write_text(render(day, picks[:i]) + "\n")
            if not described:
                seen.add(paper["id"])
                SEEN.write_text(json.dumps(sorted(seen), indent=0) + "\n")
                update_readme(day, picks[:i], days, len(seen))
            git("add", "-A")
            git("commit", "--quiet", "-m", msg)
            commits += 1
    sha = git("rev-parse", "--short", "HEAD")
    publish(day, branch, len(picks), commits)

    lines = [f"✅ agent-papers-daily {day}: {len(picks)} papers, {commits} commits pushed ({sha})"]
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
