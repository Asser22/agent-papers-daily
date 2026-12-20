# Agent Papers Daily

Every morning this repository picks the five newest arXiv papers most relevant to **LLM agents, reasoning, chain-of-thought faithfulness, multi-agent systems, and AI personas and behavior**, and files them as a short digest. It is my reading list for research on how language-model agents think and behave, kept in the open so others in the area can use it too.

The digest is built automatically by [`digest.py`](digest.py), which runs once a day on my own machine. I read from it and add notes to my research.

## Latest

<!-- latest:start -->
The first digest appears after the first run.
<!-- latest:end -->

## How papers are picked

`digest.py` asks the arXiv API for the newest papers in cs.CL, cs.AI, cs.LG and cs.MA, scores each one against six topics (LLM agents, multi-agent, reasoning, faithfulness, persona and behavior, alignment and evals), and keeps the top five not already listed. A title match counts double. Edit `TOPICS` to follow a different area.

## Run your own

```sh
git clone https://github.com/Asser22/agent-papers-daily
cd agent-papers-daily
python3 digest.py --dry-run   # print today's picks, change nothing
python3 digest.py             # write, commit and push today's digest
```

It needs only Python 3.9+. Two optional extras:

- **One-line summaries:** run [Ollama](https://ollama.com) locally and set `OLLAMA_MODEL` (for example `qwen2.5:3b`). Without it, the digest uses each abstract's first sentence.
- **Phone confirmation:** put `TELEGRAM_BOT_TOKEN=...` and `TELEGRAM_CHAT_ID=...` in `~/.config/agent-papers-daily/telegram.env`. That file lives outside the repository and is never committed.

To run it every day on a Mac, load [`launchd/com.asser.agentpapers.plist`](launchd/com.asser.agentpapers.plist) after editing its paths.

Paper metadata comes from the [arXiv API](https://info.arxiv.org/help/api/index.html). Thank you to arXiv for use of its open access interoperability.

## License

Code under the MIT License. Paper titles and abstracts belong to their authors.
