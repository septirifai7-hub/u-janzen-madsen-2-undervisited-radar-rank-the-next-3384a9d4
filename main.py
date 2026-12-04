"""Rank small Roblox games that look ready to break out.

The grader drops one snapshot at /input/<id>.in and expects
{"ranked": [...]} at /output/<id>.out, with at most ten ids whose
total visits are still below 25,000.  Local runs may instead pass the
two paths as arguments, or point MAKEFUN_INPUT_DIR /
MAKEFUN_OUTPUT_DIR at other folders.

How a game is judged
--------------------
Recent level matters first: a breakout needs a few thousand visits a
day sustained for a month, so the mean of the last three days enters
through its logarithm.  On top of that sits sustained growth -- the
least-squares slope of log daily visits over the active days, plus a
second slope over just the last week.  Both slopes are capped, and
the whole growth term is shrunk when a game is only a few days old,
because a slope fitted to two or three points is mostly noise.

The trap in these snapshots is the one-day spike that fades.  It
leaves two fingerprints: a single enormous day-to-day jump, and large
residuals around a log-linear fit.  In the public practice snapshots
no genuine breakout jumped more than about 0.83 in log terms or had
a fit residual above 0.25, so exceeding either mark is penalised
hard.  The share of all visits arriving on the single biggest day is
penalised gently for the same reason.  Favorites per visit and mean
session length add a small staying-power bonus.

How many to pick
----------------
Established games (25,000+ visits) reveal what kind of week it is:
the median log ratio of their second week of daily visits to their
first sits near -0.15 when nothing breaks out, -0.05 in a quiet
week, 0 in a normal week and +0.20 in a viral week.  The shortlist
length follows that drift -- empty, 3, 6 or 10 -- because picks past
the likely number of breakouts only dilute the score.
"""

import json
import math
import os
import statistics
import sys

ELIGIBLE_CEILING = 25000
MAX_PICKS = 10


def fit_log_line(counts):
    """Slope and RMS residual of log(count + 10) against day number."""
    points = len(counts)
    if points < 3:
        return 0.0, 0.0
    logs = [math.log(value + 10) for value in counts]
    centre_x = (points - 1) / 2.0
    centre_y = sum(logs) / points
    spread_x = sum((day - centre_x) ** 2 for day in range(points))
    slope = (
        sum((day - centre_x) * (value - centre_y)
            for day, value in enumerate(logs))
        / spread_x
    )
    residual = math.sqrt(
        sum((value - (centre_y + slope * (day - centre_x))) ** 2
            for day, value in enumerate(logs))
        / points
    )
    return slope, residual


def active_days(game):
    """Daily counts since release; pre-release zeroes are dropped."""
    daily = game["daily_visits"]
    age = game["days_since_release"]
    if age < len(daily):
        return daily[-min(age, len(daily)):]
    return daily[:]


def score_game(game):
    daily = game["daily_visits"]
    age = game["days_since_release"]
    active = active_days(game)

    recent_level = sum(daily[-3:]) / 3.0
    slope, residual = fit_log_line(active)
    slope_week, _ = fit_log_line(active[-7:])

    jumps = [
        math.log((active[today] + 10) / (active[today - 1] + 10))
        for today in range(1, len(active))
    ]
    biggest_jump = max(jumps) if jumps else 0.0

    # Cap runaway slopes; trust growth less from very young games.
    growth = 9.0 * min(slope, 0.24) + 4.0 * min(slope_week, 0.24)
    growth *= min(age, 14) / (min(age, 14) + 2.0)

    favourite_share = game["favorites"] / max(game["visits"], 1)
    spike_share = max(daily) / max(sum(daily), 1)

    # Only the part past each practice-derived mark is punished.
    jump_excess = max(0.0, biggest_jump - 0.8)
    residual_excess = max(0.0, residual - 0.25)

    return (
        math.log(recent_level + 10)
        + growth
        + 3.0 * favourite_share
        + 0.035 * game["avg_session_min"]
        - 0.5 * spike_share
        - 4.0 * jump_excess
        - 3.0 * residual_excess
    )


def platform_drift(games):
    """Median week-over-week log change among established games."""
    changes = []
    for game in games:
        daily = game["daily_visits"]
        if game["visits"] >= ELIGIBLE_CEILING and len(daily) >= 14:
            first_week = sum(daily[:7]) / 7.0
            second_week = sum(daily[7:14]) / 7.0
            if first_week > 20:
                changes.append(
                    math.log((second_week + 1) / (first_week + 1))
                )
    return statistics.median(changes) if changes else 0.0


def shortlist_size(drift, available):
    if drift < -0.115:
        wanted = 0       # nothing breaks out this week: stay empty
    elif drift < -0.015:
        wanted = 3       # quiet week
    elif drift < 0.10:
        wanted = 6       # normal week
    else:
        wanted = 10      # viral week
    return min(wanted, available, MAX_PICKS)


def choose_ranked(games):
    contenders = [g for g in games if g["visits"] < ELIGIBLE_CEILING]
    ordered = sorted(contenders, key=lambda g: (-score_game(g), g["id"]))
    size = shortlist_size(platform_drift(games), len(ordered))
    return [game["id"] for game in ordered[:size]]


def locate_files():
    """Work out which input to read and where the answer goes."""
    positional = [arg for arg in sys.argv[1:] if not arg.startswith("-")]
    if len(positional) >= 2:
        return positional[0], positional[1]
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        candidates = sorted(
            name for name in os.listdir(input_dir) if name.endswith(".in")
        )
    except OSError:
        candidates = []
    if candidates:
        stem = candidates[0][:-3]
        return (os.path.join(input_dir, candidates[0]),
                os.path.join(output_dir, stem + ".out"))
    return None, None


def run():
    input_path, output_path = locate_files()
    if input_path is None:
        return
    with open(input_path, "rb") as handle:
        snapshot = json.loads(handle.read().decode("utf-8-sig"))
    answer = {"ranked": choose_ranked(snapshot["games"])}
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as handle:
        handle.write(json.dumps(answer) + "\n")


if __name__ == "__main__":
    run()
