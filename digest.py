#!/usr/bin/env python3
"""Daily digests of new arXiv papers on AI psychology, LLM agents, reasoning and RL.

AI psychology is the main digest. The three areas in AREAS get their own page
and commit on days they have new papers.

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
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SEEN = ROOT / "seen.json"
CONFIG = Path.home() / ".config" / "agent-papers-daily" / "telegram.env"
REPO_URL = "https://github.com/Asser22/agent-papers-daily"
# The most papers listed in one day: the top-scoring ones, never padded.
MAX_PER_DAY = 6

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
# The other areas I work in. Each has its own topics, query and folder under papers/.
AREAS = {
    "llm-agents": {
        "name": "LLM agents",
        "query": ["LLM agent", "LLM agents", "language agents", "agentic", "tool use", "tool calling",
                  "computer use", "web agents", "agent memory"],
        "topics": {
            "Tool use": ["tool use", "tool-use", "tool calling", "function calling", "tool learning", "api call"],
            "Planning": ["planning", "planner", "task decomposition", "long-horizon"],
            "Memory": ["agent memory", "episodic memory", "long-term memory", "memory management"],
            "Web and computer use": ["web agent", "computer use", "computer-use", "gui agent", "browser agent"],
            "Multi-agent systems": ["multi-agent", "agent collaboration", "orchestration"],
            "Coding agents": ["coding agent", "software engineering agent", "swe-bench", "code agent"],
            "Agent evaluation": ["agent benchmark", "agent evaluation", "evaluating agents", "agentic benchmark"],
            "Agent safety": ["prompt injection", "agent safety", "agent security", "guardrail"],
        },
    },
    "reasoning": {
        "name": "reasoning in language models",
        "query": ["chain-of-thought", "chain of thought", "reasoning models", "latent reasoning",
                  "test-time compute", "mathematical reasoning", "reasoning traces"],
        "topics": {
            "Chain-of-thought": ["chain-of-thought", "chain of thought", "reasoning trace", "reasoning chain"],
            "Faithfulness": ["faithful", "unfaithful", "post-hoc", "rationaliz"],
            "Latent reasoning": ["latent reasoning", "implicit reasoning", "continuous thought"],
            "Test-time compute": ["test-time", "inference-time", "self-consistency", "best-of-n"],
            "Efficient reasoning": ["overthinking", "token budget", "reasoning length", "early exit", "distill"],
            "Math and logic": ["mathematical reasoning", "math reasoning", "theorem prov", "logical reasoning"],
            "Verification": ["process reward", "verifier", "self-correction", "self-verification"],
        },
    },
    "reinforcement-learning": {
        "name": "reinforcement learning for language models",
        "query": ["RLHF", "GRPO", "reward model", "reward hacking", "preference optimization",
                  "reinforcement learning from human feedback", "RLVR"],
        "topics": {
            "Preference optimization": ["preference optimization", "dpo", "rlhf", "human feedback"],
            "Policy optimization": ["grpo", "ppo", "policy gradient", "policy optimization"],
            "Reward models": ["reward model", "reward modeling", "reward function"],
            "Reward hacking": ["reward hacking", "specification gaming", "overoptimization", "over-optimization"],
            "RL for reasoning": ["rlvr", "verifiable reward", "rl for reasoning"],
            "RL for agents": ["agentic rl", "agentic reinforcement learning", "multi-turn rl"],
            "Exploration and stability": ["exploration", "entropy collapse", "off-policy"],
        },
    },
}
CATS = ["cs.CL", "cs.AI", "cs.HC", "cs.CY", "cs.MA", "cs.LG"]

ATOM = {"a": "http://www.w3.org/2005/Atom"}


def fetch(query_terms: list[str] = QUERY_TERMS, n: int = 300) -> list[dict]:
    cats = " OR ".join(f"cat:{c}" for c in CATS)
    terms = " OR ".join(f'abs:"{t}"' if " " in t else f"abs:{t}" for t in query_terms)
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


def score(p: dict, topics: dict = TOPICS) -> tuple[int, list[str]]:
    title, abstract = p["title"].lower(), p["abstract"].lower()
    if not any(g in title or g in abstract for g in GATE):
        return 0, []
    total, hit = 0, []
    for topic, phrases in topics.items():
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


def choose(papers: list[dict], seen: set[str], topics: dict = TOPICS) -> list[dict]:
    """The best unseen papers, at most two led by the same topic unless the day is short."""
    ranked = []
    for p in papers:
        if p["id"] in seen:
            continue
        s, hit = score(p, topics)
        if s:
            ranked.append((s, p, hit))
    ranked.sort(key=lambda t: -t[0])
    picks, led, spare = [], {}, []
    for _, p, hit in ranked:
        p["topics"] = hit
        if led.get(hit[0], 0) >= 2:
            spare.append(p)
            continue
        led[hit[0]] = led.get(hit[0], 0) + 1
        picks.append(p)
    picks = (picks + spare)[:MAX_PER_DAY]
    for p in picks:
        p["opening"], p["finding"] = summarize(p)
    return picks


def render(day: str, picks: list[dict], subject: str = "AI psychology") -> str:
    noun = "paper" if len(picks) == 1 else "papers"
    out = [f"# {day}", "", f"{len(picks)} new {noun} on {subject}.", ""]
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
    readme = re.sub(r"<!-- latest:start -->.*<!-- latest:end -->", lambda _: block, readme, flags=re.S)
    (ROOT / "README.md").write_text(readme)


def update_areas() -> None:
    """Refresh the README list of the newest page in each extra area."""
    readme = (ROOT / "README.md").read_text()
    lines = []
    for slug, area in AREAS.items():
        pages = sorted((ROOT / "papers" / slug).rglob("*.md"))
        if pages:
            page = pages[-1]
            name = area["name"][0].upper() + area["name"][1:]
            lines.append(f"- {name}: [{page.stem}]({page.relative_to(ROOT)}), [all days](papers/{slug}/)")
    block = "<!-- areas:start -->\n" + "\n".join(lines) + "\n<!-- areas:end -->"
    readme = re.sub(r"<!-- areas:start -->.*<!-- areas:end -->", lambda _: block, readme, flags=re.S)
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
        body = f"{papers} new papers in {commits} digest(s). Opened and merged by digest.py."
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
    main_page = ROOT / "papers" / day[:4] / f"{day}.md"

    if not args.dry_run:
        git("pull", "--rebase", "--autostash", "--quiet")
    seen = set(json.loads(SEEN.read_text())) if SEEN.exists() else set()

    # Areas already written today are skipped, so a second run only fills gaps.
    jobs = [("", "AI psychology", QUERY_TERMS, TOPICS, main_page)]
    jobs += [(slug, a["name"], a["query"], a["topics"], ROOT / "papers" / slug / day[:4] / f"{day}.md")
             for slug, a in AREAS.items()]
    jobs = [j for j in jobs if args.dry_run or not j[4].exists()]
    if not jobs:
        print(f"{day} already done")
        return

    found = []
    for n, (slug, name, query, topics, page) in enumerate(jobs):
        if n:
            time.sleep(4)  # arXiv asks for at least 3 seconds between requests
        try:
            papers = fetch(query)
        except (OSError, ET.ParseError) as exc:
            print(f"{name}: arXiv request failed ({exc}), skipped")
            continue
        picks = choose(papers, seen, topics)
        seen.update(p["id"] for p in picks)  # a paper is listed in one digest only
        if picks:
            found.append((slug, name, page, picks))
    if args.dry_run:
        print("\n".join(render(day, picks, name) for _, name, _, picks in found))
        return
    if not found:
        telegram(f"agent-papers-daily {day}: no matching papers today, nothing committed.")
        print("no matching papers")
        return

    # One commit per digest, all in one pull request.
    branch = f"digest/{day}"
    git("checkout", "--quiet", "-B", branch)
    listed = set(json.loads(SEEN.read_text())) if SEEN.exists() else set()
    for slug, name, page, picks in found:
        page.parent.mkdir(parents=True, exist_ok=True)
        page.write_text(render(day, picks, name) + "\n")
        listed.update(p["id"] for p in picks)
        SEEN.write_text(json.dumps(sorted(listed), indent=0) + "\n")
        if slug:
            update_areas()
        else:
            pages = list((ROOT / "papers").glob("[0-9]*/*.md"))
            count = sum(x.read_text().count("\n## ") for x in pages)
            update_readme(day, picks, len(pages), count)
        git("add", "-A")
        noun = "paper" if len(picks) == 1 else "papers"
        git("commit", "--quiet", "-m", f"Digest for {day}, {name}: {len(picks)} {noun}")
    total = sum(len(picks) for *_, picks in found)
    publish(day, branch, total, len(found))

    lines = [f"✅ agent-papers-daily {day}: {total} papers in {len(found)} digests"]
    for slug, name, page, picks in found:
        lines += ["", name] + [f"• {p['title']}" for p in picks]
        lines += [f"{REPO_URL}/blob/main/{page.relative_to(ROOT)}"]
    telegram("\n".join(lines)[:4000])
    print("\n".join(lines))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # tell the phone, then fail loudly for the log
        try:
            telegram(f"⚠️ agent-papers-daily failed: {exc}")
        finally:
            raise
