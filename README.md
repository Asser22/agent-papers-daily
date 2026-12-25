# Agent Papers Daily

Every morning this repository picks between three and nine of the newest arXiv papers on **AI psychology**: studying language models and agents the way psychology studies people. That covers theory of mind, personality and personas, emotion and empathy, cognitive biases, self-knowledge and introspection, sycophancy and deception, moral judgment, and how agents behave in groups. It is the reading list for my PhD research on the psychology of agentic AI, kept in the open so others in the area can use it too.

Each entry gives the paper's opening question and the sentence from its abstract that states the main finding, so you can skim a day in a minute.

The digest is built automatically by [`digest.py`](digest.py), which runs once a day on my own machine. I read from it and add notes to my research.

## Latest

<!-- latest:start -->
**2026-12-25** ([full digest](papers/2026/2026-12-25.md))

- [The LLM as Social Actor: Toward a Dyadic Psychology of Conversational AI](https://arxiv.org/abs/2612.40457). Machine psychology, Human-AI interaction, Theory of mind, Personality and persona
- [SuperSycophantic: Stress-Testing Frontier Models from Single- to Multi-Turn Sycophancy](https://arxiv.org/abs/2612.40612). Sycophancy and deception
- [Thinking with Metacognition: Rebalanced Exploration-Exploitation in LLMs](https://arxiv.org/abs/2612.40806). Self-knowledge
- [LLM Personas as Creative Partners: How Synthetic Stakeholder Roles Shape Video-Based Ideation](https://arxiv.org/abs/2612.40674). Personality and persona, Emotion and empathy
- [Auth2State: Benchmarking Personalized Privacy in LLM Agent Memory](https://arxiv.org/abs/2612.40465). Personality and persona
- [Human Preferences of Sycophantic Behavior in Language Models](https://arxiv.org/abs/2612.39894). Sycophancy and deception

36 papers across 6 days so far. [Browse the archive](papers/).
<!-- latest:end -->

### Other areas I follow

<!-- areas:start -->
- LLM agents: [2026-12-25](papers/llm-agents/2026/2026-12-25.md), [all days](papers/llm-agents/)
- Reasoning in language models: [2026-12-25](papers/reasoning/2026/2026-12-25.md), [all days](papers/reasoning/)
- Reinforcement learning for language models: [2026-12-24](papers/reinforcement-learning/2026/2026-12-24.md), [all days](papers/reinforcement-learning/)
<!-- areas:end -->

## How papers are picked

`digest.py` asks the arXiv API for the newest papers in cs.CL, cs.AI, cs.HC, cs.CY, cs.MA and cs.LG whose abstracts mention a psychology theme. A paper must be about language models or AI agents to count. Each one is scored against ten topics (theory of mind, personality and persona, emotion and empathy, cognitive biases, machine psychology, self-knowledge, sycophancy and deception, morality and values, agents in society, human-AI interaction), with title matches counting triple. Each day lists up to six of the top papers not already listed, with at most two led by the same topic so the day stays varied. LLM agents, reasoning and reinforcement learning for language models each get their own page, picked the same way with the topics in `AREAS`. A paper is listed in one digest only. Each digest is one commit, and the day goes in as one merged pull request. Edit `TOPICS` or `AREAS` to follow something else.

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
