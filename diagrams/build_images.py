#!/usr/bin/env python3
"""Draw the README pictures as SVG files, one light and one dark version of each.

Run from anywhere:  python3 diagrams/build_images.py
Edit the text or the data below, run it again, and commit diagrams/images/.
"""

from html import escape
from pathlib import Path

OUT = Path(__file__).parent / "images"
W = 720  # Drawn at 720, shown at about 360 on a phone: keep text at 20 or more.
SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"

THEMES = {
    "light": {
        "bg": "#ffffff", "ink": "#1f2328", "muted": "#59636e", "line": "#818b98", "rule": "#d1d9e0",
        "lead": "#0969da", "lead-tint": "#eef5fe",
        "arch": "#8250df", "arch-tint": "#f6f0fe",
        "eng": "#0f766e", "eng-tint": "#e8f6f3",
        "person": "#ffd070", "person-ink": "#1f2328",
    },
    "dark": {
        "bg": "#0d1117", "ink": "#f0f6fc", "muted": "#9198a1", "line": "#7d8590", "rule": "#3d444d",
        "lead": "#1a62d6", "lead-tint": "#111d30",
        "arch": "#7d4fd9", "arch-tint": "#1c1730",
        "eng": "#107a72", "eng-tint": "#0d2222",
        "person": "#f0b849", "person-ink": "#1f2328",
    },
}


class Picture:
    """Collects SVG shapes. Colours are names from THEMES."""

    def __init__(self, theme, height, title):
        self.c = THEMES[theme]
        self.height = height
        self.title = title
        self.parts = []

    def add(self, markup):
        self.parts.append(markup)

    def rect(self, x, y, w, h, fill="none", stroke=None, r=12, dash=None):
        line = f' stroke="{self.c[stroke]}" stroke-width="2"' if stroke else ""
        line += f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{self.c.get(fill, fill)}"{line}/>')

    def text(self, x, y, words, size=22, fill="ink", weight=400, anchor="start", mono=False):
        family = f' font-family="{MONO}"' if mono else ""
        self.add(
            f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{self.c.get(fill, fill)}"'
            f' text-anchor="{anchor}"{family}>{escape(words)}</text>'
        )

    def arrow(self, points, dash=None):
        path = "M" + " L".join(f"{x} {y}" for x, y in points)
        line = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(
            f'<path d="{path}" fill="none" stroke="{self.c["line"]}" stroke-width="3" stroke-linejoin="round"{line}'
            f' marker-end="url(#tip)"/>'
        )

    def person_box(self, x, y, w, h):
        """A six-sided box: a person decides here."""
        cut = min(20, w / 3)
        points = [(x + cut, y), (x + w - cut, y), (x + w, y + h / 2), (x + w - cut, y + h), (x + cut, y + h), (x, y + h / 2)]
        flat = " ".join(f"{px},{py}" for px, py in points)
        self.add(
            f'<polygon points="{flat}" fill="{self.c["person"]}" stroke="{self.c["person"]}"'
            f' stroke-width="6" stroke-linejoin="round"/>'
        )

    def save(self, name):
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {self.height}" width="{W}" height="{self.height}"'
            f' role="img" font-family="{SANS}">\n<title>{escape(self.title)}</title>\n'
            f'<defs><marker id="tip" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto">'
            f'<path d="M0 0 L10 5 L0 10 z" fill="{self.c["line"]}"/></marker></defs>\n'
            f'<rect width="{W}" height="{self.height}" rx="16" fill="{self.c["bg"]}"/>\n' + "\n".join(self.parts) + "\n</svg>\n"
        )
        (OUT / name).write_text(svg, encoding="utf-8")


def text_width(words, size):
    """Rough width in a system font, a little generous so that text never touches its box."""
    narrow, wide = "iljtfr-.,:/ '", "mwMW&"
    return sum(0.34 if ch in narrow else 0.9 if ch in wide else 0.6 for ch in words) * size


# --- Picture 1: the flow over time -------------------------------------------------

# key, name, x, width
LANES = [("lead", "Product Lead", 68, 226), ("arch", "Architect", 300, 188), ("eng", "Engineer", 494, 186)]

# lane, kind, name (a list makes two lines), label on the arrow to the next box (same)
FLOW = [
    ("lead", "agent", ["Research"], ["Evidence Pack"]),
    ("lead", "agent", ["Roadmap"], ["Outcome Contract"]),
    ("lead", "agent", ["Prototype"], ["Option", "Assessment"]),
    ("arch", "agent", ["Spec & design"], ["Product Slice"]),
    ("lead", "person", ["Gate A"], ["GO"]),
    ("eng", "agent", ["Development"], ["Local branch"]),
    ("eng", "agent", ["QA"], ["READY"]),
    ("lead", "person", ["Gate B"], ["HAND-OFF"]),
    ("eng", "person", ["Push, review", "and go live"], ["New metrics"]),
    ("lead", "agent", ["Analytics"], []),
]


def timeline(theme):
    box_h, pitch, top = 64, 116, 96
    height = top + pitch * len(FLOW) + 66
    p = Picture(theme, height, "One feature over time: seven agents, three lanes, and the points where a person decides")
    lanes = {key: (x, w) for key, _, x, w in LANES}
    lane_bottom = top + pitch * len(FLOW) - 26

    for key, name, x, w in LANES:
        p.rect(x, 16, w, lane_bottom - 16, fill=f"{key}-tint")
        p.text(x + w / 2, 53, name, 24, weight=700, anchor="middle")

    p.text(32, 53, "Time", 21, "muted", anchor="middle")
    p.arrow([(32, 72), (32, lane_bottom)])

    def box(i):
        x, w = lanes[FLOW[i][0]]
        return x + 10, top + i * pitch, w - 20

    def lines(x, middle, words, size, fill="ink", weight=400, anchor="start"):
        first = middle + size * 0.35 - (len(words) - 1) * size * 0.58
        for n, line in enumerate(words):
            p.text(x, round(first + n * size * 1.16, 1), line, size, fill, weight, anchor)

    step = 0
    for i, (lane, kind, name, label) in enumerate(FLOW):
        x, y, w = box(i)
        middle = y + box_h / 2
        if kind == "agent":
            step += 1
            p.add(f'<circle cx="32" cy="{middle}" r="18" fill="{p.c["bg"]}" stroke="{p.c["line"]}" stroke-width="3"/>')
            p.text(32, middle + 8, str(step), 22, weight=700, anchor="middle")
            p.rect(x, y, w, box_h, fill=lane)
            lines(x + w / 2, middle, name, 22, "#ffffff", 600, "middle")
        else:
            p.person_box(x + 2, y + 2, w - 4, box_h - 4)
            lines(x + w / 2, middle, name, 22, "person-ink", 700, "middle")
        if not label:
            continue
        nx, ny, nw = box(i + 1)
        drop = nx + 24  # Every arrow lands here, with its label on the right, inside the lane.
        if FLOW[i + 1][0] == lane:
            p.arrow([(drop, y + box_h + 4), (drop, ny - 5)])
            lines(drop + 12, (y + box_h + ny) / 2 - 2, label, 20)
        else:
            p.arrow([(x + w + 3 if nx > x else x - 3, middle), (drop, middle), (drop, ny - 5)])
            lines(drop + 12, (middle + ny) / 2, label, 20)

    # Analytics loops back to Research around the right edge.
    x, y, w = box(len(FLOW) - 1)
    edge, note = W - 20, lanes["arch"][0] + 18
    first = top + box_h / 2
    p.arrow([(x + w + 4, y + box_h / 2), (edge, y + box_h / 2), (edge, first), (x + w + 6, first)], dash="9 8")
    p.text(note, first - 14, "The next cycle starts here", 22)
    p.text(note, y + box_h / 2 - 14, "Metrics baseline", 21)

    key_y = height - 54
    p.rect(68, key_y, 40, 28, fill="muted", r=7)
    p.text(120, key_y + 22, "An agent does the work", 22)
    p.person_box(414, key_y + 2, 42, 24)
    p.text(470, key_y + 22, "A person decides", 22)
    p.save(f"workflow-over-time-{theme}.svg")


# --- Picture 2: steps and skills ---------------------------------------------------

# lane, name, command, what happens, skills always loaded, skills loaded when needed, output
STEPS = [
    ("lead", "Research", "research", "Reads your inputs and finds the evidence.",
     ["research-synthesis"], ["competitor-research", "win-loss-analysis", "codebase-discovery", "user-research"], "Evidence Pack"),
    ("lead", "Roadmap", "roadmap", "Proposes KPIs and scores the backlog.",
     ["prioritization-scoring"], ["market-sizing"], "Outcome Contract"),
    ("lead", "Prototype", "prototype", "Tries 2 to 4 options. You confirm the choice.",
     ["design-decisions", "prioritization-scoring", "user-research"], [], "Option Assessment"),
    ("arch", "Spec & design", "spec", "Writes stories, design and quality targets.",
     ["requirements-generator", "nfr-definition", "design-decisions"],
     ["canonical-data", "api-contracts", "event-integration", "migration-path", "operating-model", "codebase-discovery"],
     "Product Slice"),
    ("person", "Gate A", "gate-a", "The Product Lead says GO, REWORK or NO-GO.", [], [], None),
    ("eng", "Development", "develop", "Builds on a local branch. Improves it in rounds.",
     ["acceptance-tests", "codebase-discovery", "test-set", "production-checks"], [], "Code, tests and scores"),
    ("eng", "QA", "qa", "Checks it for production: READY or HOLD.",
     ["acceptance-tests", "nfr-definition", "test-set", "production-checks"], [], "Delivery evidence and score"),
    ("person", "Gate B", "gate-b", "HAND-OFF, ANOTHER-ROUND, PIVOT or STOP.", [], [], None),
    ("person", "Engineers", "handoff", "Get the branch and the PR text. They push it.", [], [], None),
    ("lead", "Analytics", "analytics", "Says if the KPIs moved after the go-live.",
     [], [], "Metrics baseline"),
]


def chip_rows(always, needed, start, limit):
    """Place the skill chips left to right and wrap. Returns [(x, row, width, name, when_needed)]."""
    placed, x, row = [], start, 0
    for name, when_needed in [(s, False) for s in always] + [(s, True) for s in needed]:
        w = round(text_width(name, 21) + 26)
        if x + w > limit:
            x, row = start, row + 1
        placed.append((x, row, w, name, when_needed))
        x += w + 10
    return placed


def steps_and_skills(theme):
    spine, left, right, chip_h, chip_gap = 44, 92, W - 20, 38, 10
    layout, y, step = [], 84, 0
    for lane, name, command, what, always, needed, output in STEPS:
        chips = chip_rows(always, needed, left, right)
        rows = chips[-1][1] + 1 if chips else 0
        h = 78 + rows * (chip_h + chip_gap) + (36 if output else 0)
        layout.append((y, h, chips))
        y += h + 30
    height = y + 148
    p = Picture(theme, height, "Each step, the command that starts it, the skills it loads, and the file it writes")

    for x, key, words in ((20, "lead", "Product Lead"), (200, "arch", "Architect"), (346, "eng", "Engineer")):
        p.add(f'<circle cx="{x + 11}" cy="35" r="11" fill="{p.c[key]}"/>')
        p.text(x + 31, 43, words, 22)
    p.person_box(489, 26, 34, 18)
    p.text(535, 43, "Person decides", 22)
    p.add(f'<path d="M20 64 H{W - 20}" stroke="{p.c["rule"]}" stroke-width="2"/>')

    p.arrow([(spine, layout[0][0] + 20), (spine, layout[-1][0] - 8)])
    for (lane, name, command, what, always, needed, output), (y, h, chips) in zip(STEPS, layout):
        if lane == "person":
            p.person_box(spine - 26, y, 52, 40)
        else:
            step += 1
            p.add(f'<circle cx="{spine}" cy="{y + 20}" r="24" fill="{p.c[lane]}" stroke="{p.c["bg"]}" stroke-width="6"/>')
            p.text(spine, y + 28, str(step), 24, "#ffffff", 700, "middle")
        p.text(left, y + 28, name, 27, weight=700)
        if command:
            p.text(right, y + 27, f"/agentic-pm:{command}", 21, "muted", anchor="end", mono=True)
        p.text(left, y + 62, what, 22)
        for x, row, w, skill, when_needed in chips:
            cy = y + 78 + row * (chip_h + chip_gap)
            p.rect(x, cy, w, chip_h, fill="none" if when_needed else f"{lane}-tint", stroke="line" if when_needed else lane,
                   r=19, dash="5 5" if when_needed else None)
            p.text(x + w / 2, cy + 26, skill, 21, anchor="middle")
        if output:
            p.text(left, y + h - 6, "Writes:", 22, "muted")
            p.text(left + 80, y + h - 6, output, 22, weight=600)

    ky = height - 132
    p.add(f'<path d="M20 {ky - 16} H{W - 20}" stroke="{p.c["rule"]}" stroke-width="2"/>')
    p.rect(20, ky + 6, 56, 30, fill="lead-tint", stroke="lead", r=15)
    p.text(88, ky + 29, "Skill, always loaded", 22)
    p.rect(366, ky + 6, 56, 30, stroke="line", r=15, dash="5 5")
    p.text(434, ky + 29, "Skill, only when needed", 22)
    p.text(20, ky + 74, "Every agent also loads operating-rules, handoff-artifacts", 22)
    p.text(20, ky + 104, "and the company skills that you chose for its step.", 22)
    p.save(f"steps-and-skills-{theme}.svg")


# --- Picture 3: decisions ----------------------------------------------------------

# name, who decides, question, [(answer, kind, lines)], label on the arrow to the next decision
DECISIONS = [
    ("Gate A", "person", "Product Lead", "Do we build this?", [
        ("GO", "forward", ["Development builds", "the slice"]),
        ("REWORK", "back", ["Back to Spec & design,", "or back to Prototype"]),
        ("NO-GO", "stop", ["Feature closed. Roadmap", "picks the next item"]),
    ], "Built, then QA checks it"),
    ("QA verdict", "eng", "QA agent", "Does every check pass?", [
        ("READY", "forward", ["On to Gate B"]),
        ("HOLD", "back", ["Back to Development", "to fix the failures"]),
    ], "The Product Lead tries the build"),
    ("Gate B", "person", "Product Lead", "Do engineers get it?", [
        ("HAND-OFF", "forward", ["Engineers push, review", "and go live"]),
        ("ANOTHER-\nROUND", "back", ["Back to Development", "to improve it"]),
        ("PIVOT", "back", ["Back to Research: next", "cycle, new approach"]),
        ("STOP", "stop", ["Feature closed. Lessons", "become new sources"]),
    ], "Engineers review it"),
    ("Engineers", "person", "Their answer", "Does it go live?", [
        ("MERGED", "forward", ["Live. Closed when the", "KPI result is known"]),
        ("CHANGES", "back", ["Back to Development with", "their comments"]),
    ], None),
]


def decisions(theme):
    row_h, head, gap = 74, 56, 74
    block_heights = [head + row_h * len(d[4]) for d in DECISIONS]
    height = 24 + sum(block_heights) + gap * (len(DECISIONS) - 1) + 76
    p = Picture(theme, height, "The four decisions and where each answer sends the work")
    y = 24
    for (name, kind, who, question, answers, onward), h in zip(DECISIONS, block_heights):
        p.text(20, y + 28, question, 27, weight=700)
        rows_top = y + head
        mid = rows_top + row_h * len(answers) / 2
        box_w, box_h, trunk = 184, 88, 230
        if kind == "person":
            p.person_box(23, mid - box_h / 2 + 3, box_w - 6, box_h - 6)
            ink = "person-ink"
        else:
            p.rect(20, mid - box_h / 2, box_w, box_h, fill=kind)
            ink = "#ffffff"
        p.text(20 + box_w / 2, mid - 6, name, 25, ink, 700, "middle")
        p.text(20 + box_w / 2, mid + 24, who, 21, ink, 400, "middle")
        for i, (answer, way, lines) in enumerate(answers):
            cy = rows_top + row_h * i + row_h / 2
            p.arrow([(20 + box_w + 4, mid), (trunk, mid), (trunk, cy), (258, cy)])
            fill = {"forward": "ink", "back": "bg", "stop": "bg"}[way]
            words = answer.split("\n")
            tall = 42 + 18 * (len(words) - 1)
            p.rect(264, cy - tall / 2, 136, tall, fill=fill, stroke="muted" if way == "stop" else "ink", r=21,
                   dash="5 5" if way == "stop" else None)
            for n, word in enumerate(words):
                p.text(332, cy + 8 + (n - (len(words) - 1) / 2) * 23, word, 21, "bg" if way == "forward" else "ink", 700, "middle")
            first = cy + 8 if len(lines) == 1 else cy - 6
            for n, words in enumerate(lines):
                p.text(416, first + n * 27, words, 22)
        y += h
        if onward:
            p.arrow([(112, y + 14), (112, y + gap - 18)])
            p.text(134, y + gap / 2 + 6, onward, 22, "muted")
            y += gap

    ky = height - 46
    p.add(f'<path d="M20 {ky - 20} H{W - 20}" stroke="{p.c["rule"]}" stroke-width="2"/>')
    x = 20
    for way, words in (("forward", "Moves on"), ("back", "Goes back"), ("stop", "Closes")):
        p.rect(x, ky, 50, 28, fill="ink" if way == "forward" else "bg", stroke="muted" if way == "stop" else "ink", r=14,
               dash="5 5" if way == "stop" else None)
        p.text(x + 62, ky + 22, words, 22)
        x += 220
    p.save(f"decisions-{theme}.svg")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for theme in THEMES:
        timeline(theme)
        steps_and_skills(theme)
        decisions(theme)
    print(f"Wrote {len(THEMES) * 3} pictures to {OUT}")
