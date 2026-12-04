"""Undervisited Radar forecaster.

Reads one snapshot JSON from /input/<id>.in and writes {"ranked": [...]}
to /output/<id>.out.  The harness hands the paths through the environment
or argv; see find_io() for the fallbacks used by the local kit check.

Idea, fitted and checked on the twelve public practice snapshots:
  * A breakout needs roughly 2,500+ visits a day for 30 days, so rank by
    recent level plus sustained log-growth (whole window and last week),
    with the growth term capped and shrunk for very young games whose
    slope rests on two or three points.
  * A one-day spike that fades is the main trap: it shows as a single
    huge day-to-day jump and large residuals around a log-linear fit.
    No practice breakout had a jump above 0.83 in log terms or a fit
    residual above 0.25, so both are penalised hard past those points.
  * Favorites share and session length carry a little staying-power
    signal and get small weights.
  * The kind of week shows in the established games (>=25,000 visits):
    the median log ratio of their second week to their first is about
    -0.15 when nothing breaks out, -0.05 in a quiet week, 0 in a normal
    week and +0.20 in a viral week.  Pick count follows the week:
    empty / 3 / 6 / 10, near the expected number of breakouts, because
    wrong picks past that count only inflate the score's denominator.
"""

import json
import math
import os
import statistics
import sys


def log_slope(series):
    """Least-squares slope of log(value + 10) against day index."""
    n = len(series)
    if n < 3:
        return 0.0, 0.0
    ys = [math.log(v + 10) for v in series]
    mx = (n - 1) / 2.0
    my = sum(ys) / n
    den = sum((x - mx) ** 2 for x in range(n))
    slope = sum((x - mx) * (y - my) for x, y in enumerate(ys)) / den
    resid = math.sqrt(
        sum((y - (my + slope * (x - mx))) ** 2 for x, y in enumerate(ys)) / n
    )
    return slope, resid


def game_score(game):
    daily = game["daily_visits"]
    age = game["days_since_release"]
    active = daily[-min(age, len(daily)):] if age < len(daily) else daily[:]
    last3 = sum(daily[-3:]) / 3.0
    slope, resid = log_slope(active)
    slope7, _ = log_slope(active[-7:])
    jumps = [
        math.log((active[t] + 10) / (active[t - 1] + 10))
        for t in range(1, len(active))
    ]
    max_jump = max(jumps) if jumps else 0.0
    # Cap runaway slopes and shrink growth evidence from few active days.
    growth = 9.0 * min(slope, 0.24) + 4.0 * min(slope7, 0.24)
    growth *= min(age, 14) / (min(age, 14) + 2.0)
    fav_share = game["favorites"] / max(game["visits"], 1)
    spike_share = max(daily) / max(sum(daily), 1)
    score = (
        math.log(last3 + 10)
        + growth
        + 3.0 * fav_share
        + 0.035 * game["avg_session_min"]
        - 0.5 * spike_share
        - 4.0 * max(0.0, max_jump - 0.8)
        - 3.0 * max(0.0, resid - 0.25)
    )
    return score


def platform_drift(games):
    """Median log week-over-week change among established games."""
    ratios = []
    for game in games:
        daily = game["daily_visits"]
        if game["visits"] >= 25000 and len(daily) >= 14:
            first = sum(daily[:7]) / 7.0
            second = sum(daily[7:14]) / 7.0
            if first > 20:
                ratios.append(math.log((second + 1) / (first + 1)))
    return statistics.median(ratios) if ratios else 0.0


def pick_count(drift, eligible):
    if drift < -0.115:
        count = 0        # week where nothing breaks out: empty wins
    elif drift < -0.015:
        count = 3        # quiet week: 2-4 breakouts
    elif drift < 0.10:
        count = 6        # normal week: 4-8 breakouts
    else:
        count = 10       # viral week: more than 10 breakouts
    return min(count, eligible, 10)


def rank(games):
    eligible = [g for g in games if g["visits"] < 25000]
    scored = sorted(eligible, key=lambda g: (-game_score(g), g["id"]))
    count = pick_count(platform_drift(games), len(scored))
    return [g["id"] for g in scored[:count]]


def find_io():
    """Locate the input and output files for this run."""
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    if len(args) >= 2:
        return args[0], args[1]
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        names = sorted(n for n in os.listdir(in_dir) if n.endswith(".in"))
    except OSError:
        names = []
    if names:
        stem = names[0][:-3]
        return os.path.join(in_dir, names[0]), os.path.join(out_dir, stem + ".out")
    return None, None


def main():
    in_path, out_path = find_io()
    if in_path is None:
        return
    with open(in_path, "rb") as fh:
        snapshot = json.loads(fh.read().decode("utf-8-sig"))
    ranked = rank(snapshot["games"])
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(json.dumps({"ranked": ranked}) + "\n")


if __name__ == "__main__":
    main()
