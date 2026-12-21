# Agent Papers Daily

Every morning this repository picks between three and nine of the newest arXiv papers on **AI psychology**: studying language models and agents the way psychology studies people. That covers theory of mind, personality and personas, emotion and empathy, cognitive biases, self-knowledge and introspection, sycophancy and deception, moral judgment, and how agents behave in groups. It is the reading list for my PhD research on the psychology of agentic AI, kept in the open so others in the area can use it too.

Each entry gives the paper's opening question and the sentence from its abstract that states the main finding, so you can skim a day in a minute.

The digest is built automatically by [`digest.py`](digest.py), which runs once a day on my own machine. I read from it and add notes to my research.

## Latest

<!-- latest:start -->
**2026-12-21** ([full digest](papers/2026/2026-12-21.md))

- [Language Differences in Large Language Model Responses to Personality Assessment using Situational Judgment Tests: Evidence for partial cross-language consistency of ChatGPT using a Situational Judgement Test (SJT) to measure personality](https://arxiv.org/abs/2612.30924). Personality and persona, Machine psychology, Self-knowledge
- [Parametric Humans: A Psychologically Grounded Model of Human Personalities for Large Language Models](https://arxiv.org/abs/2612.19303). Personality and persona, Machine psychology, Emotion and empathy
- [Can Multimodal Large Language Models Empathize with You? A Physiology-Oriented, Privacy-Preserving Benchmark for Empathy Accuracy](https://arxiv.org/abs/2612.19234). Emotion and empathy, Theory of mind, Machine psychology
- [TutorStress: Stress-Testing LLM Teachers' Instructional Competence, Emotional Support, and Professional Boundaries with Dynamic At-Risk Students](https://arxiv.org/abs/2612.19753). Emotion and empathy, Personality and persona
- [Thinking Slow about Ethics: Theory of Mind and the Limits of Neural Moral Reasoning](https://arxiv.org/abs/2612.31018). Theory of mind, Morality and values
- [Scaling Relationships and Family Resemblance Effects in LLMs Across Self-Knowledge and Self-Regarding Disposition Metrics](https://arxiv.org/abs/2612.29685). Self-knowledge, Personality and persona, Sycophancy and deception
- [Across Six Countries, Many People Feel Understood by AI, Even Though It Misjudges Their Moral Values](https://arxiv.org/abs/2612.29329). Morality and values, Personality and persona

12 papers across 2 days so far. [Browse the archive](papers/).
<!-- latest:end -->

## How papers are picked

`digest.py` asks the arXiv API for the newest papers in cs.CL, cs.AI, cs.HC, cs.CY, cs.MA and cs.LG whose abstracts mention a psychology theme. A paper must be about language models or AI agents to count. Each one is scored against ten topics (theory of mind, personality and persona, emotion and empathy, cognitive biases, machine psychology, self-knowledge, sycophancy and deception, morality and values, agents in society, human-AI interaction), with title matches counting triple. Each day takes a random number of the top papers not already listed, from three to nine, with at most two led by the same topic so the day stays varied. Each paper goes in as two commits: one adds the entry, the next adds its question and finding. The day's commits are opened as a pull request and merged, so every digest has a reviewable record. Edit `TOPICS` to follow a different area.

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
