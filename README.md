# Agent Papers Daily

Every morning this repository picks between three and nine of the newest arXiv papers on **AI psychology**: studying language models and agents the way psychology studies people. That covers theory of mind, personality and personas, emotion and empathy, cognitive biases, self-knowledge and introspection, sycophancy and deception, moral judgment, and how agents behave in groups. It is the reading list for my PhD research on the psychology of agentic AI, kept in the open so others in the area can use it too.

Each entry gives the paper's opening question and the sentence from its abstract that states the main finding, so you can skim a day in a minute.

The digest is built automatically by [`digest.py`](digest.py), which runs once a day on my own machine. I read from it and add notes to my research.

## Latest

<!-- latest:start -->
**2026-12-22** ([full digest](papers/2026/2026-12-22.md))

- ["Should I Follow My Heart or Focus on My Career?": Identity Disclosure Shapes Sycophancy in LLM Personal Advice](https://arxiv.org/abs/2612.35209). Personality and persona, Sycophancy and deception
- [Persona as a Construct-Indexed Basis: A Conceptual Framework and a Scoping Review for the Interpretability and Safety of Large Language Models](https://arxiv.org/abs/2612.35118). Personality and persona, Machine psychology, Sycophancy and deception
- [Delay, Detect, or Mislead? What Cyber Deception Does to Attacks by LLM Agents](https://arxiv.org/abs/2612.32096). Sycophancy and deception, Personality and persona
- [Betting on Truth: Shaping LLM Metacognitive Confidence through Game-Theoretic Incentives and Batch Contrast](https://arxiv.org/abs/2612.23649). Self-knowledge
- [Multi-Agent Negotiation: Disentangling Role-Based Social Biases from Incentives in LLMs](https://arxiv.org/abs/2612.35473). Agents in society
- [DexWLA: Scaling Embodied Foundation Models for Agentic Dexterous Manipulation](https://arxiv.org/abs/2612.35449). Sycophancy and deception

18 papers across 3 days so far. [Browse the archive](papers/).
<!-- latest:end -->

## How papers are picked

`digest.py` asks the arXiv API for the newest papers in cs.CL, cs.AI, cs.HC, cs.CY, cs.MA and cs.LG whose abstracts mention a psychology theme. A paper must be about language models or AI agents to count. Each one is scored against ten topics (theory of mind, personality and persona, emotion and empathy, cognitive biases, machine psychology, self-knowledge, sycophancy and deception, morality and values, agents in society, human-AI interaction), with title matches counting triple. Each day lists up to six of the top papers not already listed, with at most two led by the same topic so the day stays varied. The day's digest is one commit, opened as a pull request and merged, so every digest has a reviewable record. Edit `TOPICS` to follow a different area.

## Run your own

```sh
git clone https://github.com/Asser22/agent-papers-daily
cd agent-papers-daily
python3 digest.py --dry-run   # print today's picks, change nothing
python3 digest.py             # write, commit and push today's digest
```

It needs only Python 3.9+ and no language model. One optional extra:

- **Phone confirmation:** put `TELEGRAM_BOT_TOKEN=...` and `TELEGRAM_CHAT_ID=...` in `~/.config/agent-papers-daily/telegram.env`. That file lives outside the repository and is never committed.

To run it every day on a Mac, load [`launchd/com.asser.agentpapers.plist`](launchd/com.asser.agentpapers.plist) after editing its paths.

Paper metadata comes from the [arXiv API](https://info.arxiv.org/help/api/index.html). Thank you to arXiv for use of its open access interoperability.

## License

Code under the MIT License. Paper titles and abstracts belong to their authors.
