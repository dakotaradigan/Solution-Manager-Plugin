#!/usr/bin/env python3
"""Write product/roadmap.md: what is shipped, and what comes now, next and later, for all features.

    python3 roadmap.py product

The rows are the open features and the backlog ideas that nobody picked yet, with the
scores of their own files. A feature that is being built is "now". So is a feature on the
short path: it has no score, because the Product Lead already decided to do it. Then the
best scores fill the free places. How many places there are is in product/team-context.md,
on the line "- Features at the same time: 2". A shipped feature stays on the roadmap until
someone checked if its KPIs moved.

The Product Lead has the last word. The section "Changes by the Product Lead" of the roadmap
holds one line for each change, and this script never edits it:

    - <feature or idea>: now | next | later | no. <why>
"""

import re
import sys
from pathlib import Path

import check_handoffs as ch
import content_rules as rules

UNDER_WAY = {"building", "verified", "gate-b", "handoff", "with-engineers"}
CHANGES = "Changes by the Product Lead"
NAMES = {"shipped": "Shipped", "now": "Now", "next": "Next", "later": "Later", "no": "Not doing"}
HEAD = """# Roadmap

What we do now, next and later. {places}. The score gives the first order. Features move different KPIs, so the Product Lead has the last word.

| When | What | Expected result | Reach | Score | Where it is |
|------|------|-----------------|-------|-------|-------------|
"""
NO_CHANGES = "One line for each change: `- <what>: now, next, later or no. <why>`\n"


def confirmed(path):
    text = ch.read(path) if path.exists() else ""
    return text if (ch.parse_front_matter(text) or {}).get("status") != "draft" else ""


def expected_result(row, kpis):
    """Reach times the move, as 'Trial-to-paid conversion: 8% to about 10.7% (target 11%)'."""
    kid, move = rules.kpi_move(row.get("Value", ""))
    kpi = kpis.get(kid)
    if not kpi:
        return "Barely moves a KPI" if ch.first_number(row.get("Value")) == 1 else "Not written down"
    move *= (ch.first_number(row.get("Reach")) or 0) / 100
    if kpi["from"] is None:
        return f"{kpi['Metric']}: about {move:+.2g} (nobody measured the baseline)"
    end = rules.NUMBER.sub(f"{round(kpi['from'] + move, 1):g}", kpi["Baseline"], count=1)
    return f"{kpi['Metric']}: {kpi['Baseline']} to about {end} (target {kpi['Target']})"


def read_features(folder):
    """The rows for the roadmap, and notes about the features whose scores are missing or old."""
    features, ideas, picks, unscored, old, live = [], {}, set(), [], [], []
    for stage in ch.stages(folder):
        slug, path = stage["feature"], Path(folder) / stage["feature"]
        contract, options = confirmed(path / "outcome-contract.md"), confirmed(path / "option-assessment.md")
        where, when = f"`{slug}`, {stage['stage']}", "now" if stage["stage"] in UNDER_WAY else None
        if stage["decision"] == "MERGED":
            day = ch.judge_on(path)
            where, when = f"`{slug}`, " + (f"check the KPIs on {day}" if day else "merged, users do not have it yet"), "shipped"
        slice_ = ch.load(path).get("product-slice", "")
        if ch.section(slice_, ch.SHORT):  # no score: the Product Lead already decided to do it
            what = re.search(r"^# (?:Product Slice: )?(.+)", slice_, re.M).group(1)
            picks.add(what)
            goal = "; ".join(f"{k['Metric']}: {k['Baseline']}, target {k['Target']}" for k in rules.table(slice_, "KPIs"))
            features += [] if stage["closed"] else [{"what": what, "score": 0, "reach": "-", "result": goal, "where": where + ", short path", "when": when or "now"}]
            continue
        if not contract:
            unscored += [] if stage["closed"] else [slug]
            continue
        kpis, backlog = rules.kpi_table(contract), rules.table(contract, "Ranked backlog")
        pick = rules.picked_item(contract)
        picks.add(pick)
        old += [slug] if backlog and "Reach" not in backlog[0] else []
        live += [slug] if ch.judge_on(path) else []
        for row in backlog:
            if row.get("Item") == pick:
                chosen = [o for o in rules.table(options, "Comparison") if o.get("Option") == ch.chosen_option(options)]
                features += [] if stage["closed"] else [entry(pick, (chosen or [row])[0], kpis, where, when)]
            else:
                idea = entry(row.get("Item"), row, kpis, f"idea in `{slug}`", None)
                if idea["score"] > ideas.get(idea["what"], {"score": -1})["score"]:  # one idea can be in two backlogs
                    ideas[idea["what"]] = idea
    left = [idea for what, idea in ideas.items() if what not in picks]
    before = [slug for slug in live if any(idea["where"] == f"idea in `{slug}`" for idea in left)]
    notes = [f"{words}: " + ", ".join(f"`{s}`" for s in slugs) + "." for words, slugs in (
        ("No confirmed score yet", unscored), ("The scores of these features do not count reach, so they look too high", old),
        ("The ideas in these features are scored with the numbers from before the go-live, so their order can change", before)) if slugs]
    return features + left, notes


def entry(what, row, kpis, where, when):
    return {"what": what, "score": ch.first_number(row.get("Score")) or 0, "reach": re.sub(r" \(.*", "", row.get("Reach", "-")),
            "result": expected_result(row, kpis), "where": where, "when": when}


def score(row):
    return f"{row['score']:.2f}" if row["score"] else "-"


def plan(rows, changes, places):
    """Give each row its place. Changes come first, then the features under way, then the best scores."""
    for row in rows:
        row["when"] = row["when"] if row["when"] == "shipped" else changes.get(row["what"], row["when"])
    free = {"now": places, "next": places}
    for row in rows:
        if row["when"] in free:
            free[row["when"]] -= 1
    notes, open_rows = [], sorted((r for r in rows if not r["when"]), key=lambda r: -r["score"])
    for row, after in zip(open_rows, open_rows[1:] + [None]):
        row["when"] = next((when for when in free if free[when] > 0), "later")
        if row["when"] in free:
            free[row["when"]] -= 1
            if after and free[row["when"]] == 0 and after["score"] >= rules.CLOSE * row["score"]:
                notes.append(f"Close call: {row['what']} ({row['score']:.2f}) and {after['what']} ({after['score']:.2f}). One band can change this order.")
    if free["now"] < 0:
        notes.append(f"{places - free['now']} features are in Now, and the team has room for {places}.")
    order = list(NAMES)
    return sorted(rows, key=lambda r: (order.index(r["when"]), -r["score"])), notes


def main(product):
    product = Path(product)
    if not (product / "features").is_dir():
        sys.exit(f"There is no folder {product / 'features'}. Run /agentic-pm:start first.")
    team, target = product / "team-context.md", product / "roadmap.md"
    room = re.search(r"^- Features at the same time: *(\d+)", ch.read(team) if team.exists() else "", re.M)
    places = max(1, int(room.group(1))) if room else 1
    written = ch.section(ch.read(target), CHANGES).strip() if target.exists() else ""

    rows, notes = read_features(product / "features")
    changes = {}
    for line in re.findall(r"^- (?!<)(.+)", written, re.M):
        what = max((r["what"] for r in rows if line.lower().startswith(r["what"].lower() + ":")), key=len, default=None)
        change = re.match(r"\s*(now|next|later|no)\b[.,:]?\s*(.*)", line[len(what) + 1:], re.I) if what else None
        if change and change.group(2):
            changes[what] = change.group(1).lower()
        else:
            notes.append(f"This change has no effect: \"{line.rstrip('.')}\". " + ("Say now, next, later or no, and why." if what else "No open feature or idea has this name."))
    rows, more = plan(rows, changes, places)
    notes += more

    head = HEAD.format(places=f"Room for {places} feature{'s' * (places > 1)} at the same time" + ("" if room else " (not set in `team-context.md`)"))
    body = "".join(f"| {NAMES[r['when']]} | {r['what']} | {r['result']} | {r['reach']} | {score(r)} | {r['where']} |\n" for r in rows)
    text = head + body + "".join(f"\n- {n}" for n in notes) + "\n" * bool(notes) + f"\n## {CHANGES}\n\n{written or NO_CHANGES.strip()}\n"
    target.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1].startswith("-"):
        sys.exit(__doc__.strip())
    main(sys.argv[1])
