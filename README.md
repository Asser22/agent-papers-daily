# Agent Papers Daily

Every morning this repository picks between three and nine of the newest arXiv papers on **AI psychology**: studying language models and agents the way psychology studies people. That covers theory of mind, personality and personas, emotion and empathy, cognitive biases, self-knowledge and introspection, sycophancy and deception, moral judgment, and how agents behave in groups. It is the reading list for my PhD research on the psychology of agentic AI, kept in the open so others in the area can use it too.

Each entry gives the paper's opening question and the sentence from its abstract that states the main finding, so you can skim a day in a minute.

The digest is built automatically by [`digest.py`](digest.py), which runs once a day on my own machine. I read from it and add notes to my research.

## Latest

<!-- latest:start -->
**2026-12-27** ([full digest](papers/2026/2026-12-27.md))

- [SIEVE: Schema-Adaptive Moral Evidence Selection for Large Language Models](https://arxiv.org/abs/2612.39601). Morality and values
- [Guidelines for Using LLM-Based Personas in Automated Evaluation: Lessons from 27 Human-Centered Datasets](https://arxiv.org/abs/2612.39256). Personality and persona
- [MemoryMate: Exploring Conversational Guidance to Foster Photo-Based Memory Recall and Reflection](https://arxiv.org/abs/2612.38782). Emotion and empathy, Personality and persona, Self-knowledge
- [AfriNameBench: Evaluating Cultural Understanding and Fairness of Large Language Models on African Personal Names](https://arxiv.org/abs/2612.38467). Personality and persona
- [HingeTrace: Learning Transferable 3D Motion Guidance for Articulated Object Manipulation](https://arxiv.org/abs/2612.36514). Sycophancy and deception
- [Use, but Verify: The Promise and Limits of AI in Psychological Research](https://arxiv.org/abs/2612.36309). Machine psychology

48 papers across 8 days so far. [Browse the archive](papers/).
<!-- latest:end -->

### Other areas I follow

<!-- areas:start -->
- LLM agents: [2026-12-26](papers/llm-agents/2026/2026-12-26.md), [all days](papers/llm-agents/)
- Reasoning in language models: [2026-12-26](papers/reasoning/2026/2026-12-26.md), [all days](papers/reasoning/)
- Reinforcement learning for language models: [2026-12-26](papers/reinforcement-learning/2026/2026-12-26.md), [all days](papers/reinforcement-learning/)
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
