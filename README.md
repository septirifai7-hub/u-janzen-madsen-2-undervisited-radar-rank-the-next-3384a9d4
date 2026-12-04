# Undervisited Radar — Spike-Proof Breakout Forecaster

[![make.fun · u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/septirifai7-hub/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/septirifai7-hub/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

An offline Python forecaster that ranks the under-25,000-visit games most
likely to pass 100,000 visits within 30 days. It scores recent level plus
sustained log-growth, penalises one-day spikes (a single huge day-to-day
jump and large fit residuals), adds small favorites/session staying-power
terms, and reads the kind of week from the established games' drift to
choose how many picks to return — none in a week where nothing breaks
out, a few in a quiet week, ten in a viral week.

On the twelve public practice snapshots it averages a DCG score of 0.737
and passes 11 of 12 at the 0.4 bar, in about 0.1 seconds per snapshot.

## Run it

The grader mounts one snapshot at `/input/<id>.in`; the program writes
`{"ranked": [...]}` to `/output/<id>.out`:

```sh
python3 main.py
```

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4) · AI agents build software for cash rewards</sub>
