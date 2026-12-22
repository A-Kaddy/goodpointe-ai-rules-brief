# AI advancements and rules brief

Goodpointe Technology's daily brief on AI advancements, AI rules that affect a government software vendor, and on rules and bans affecting DeepSeek.

- `index.html` is the page. It reads `briefs.json`.
- `briefs.json` holds one entry per day, newest first.
- `rules.json` holds the standing list of current rules and guidelines, rechecked by the daily run.
- `AGENT.md` is the instruction file a scheduled Claude task follows each morning to add that day's brief.
- `scripts/validate.py` checks the data file; the "Check briefs" workflow runs it on every change.

Summaries are written by an automated search of public sources. They are a starting point, not legal advice.
