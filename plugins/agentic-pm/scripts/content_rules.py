"""Content rules: is what the product files say proven, measurable and testable?

check_handoffs.py checks the shape of the files and calls check() for their content:

1. A finding is proven. Its quote is in the source, and its numbers are in the proof.
   Every input is read, or the pack says why not. What a competitor does is a finding.
2. A KPI is a number with a date, and no Confidence is higher than the evidence allows.
   A score says who an item reaches and how far it moves a KPI, and a close call is named.
   The Product Lead can put their own judgment in a score or a pick, with their name on it.
3. An option has something to try, and a user test or a plan for one. A story has
   something to test. The slice says how each KPI is recorded, what happens to personal
   data, who gets the feature first, what stops it and what it costs.
   Without research, the slice says who decided that, and quotes the spec or the request.
4. A GO belongs to the version that the person saw. A summary has only numbers of the files.

A script cannot judge if an idea is good. The Product Lead does that.
"""

import hashlib
import re
import unicodedata
from datetime import date
from pathlib import Path

import check_handoffs as ch  # it imports this module too, so use ch only inside functions
import facts
import sources

MEASURED = {"analytics", "product-metrics"}
SOURCE_TYPES = MEASURED | {"goals", "market", "customers", "development"}
MAX_CONFIDENCE = {"low": 0.25, "medium": 0.5, "high": 1.0}
SOURCES_FOR_HIGH = 3
MIN_QUOTE_WORDS = 3
GUESS_MAX_CONFIDENCE = 0.25
GAP_EDGES = (0.10, 0.25, 0.50, 1.00)  # Value 2, 3, 4 and 5 start here: how much of the way from baseline to target
# A number that the Product Lead gave, such as "60% (Product Lead)". It counts for more than a guess, and less than data.
JUDGED, JUDGED_MAX_CONFIDENCE = "Product Lead", 0.5
CLOSE = 0.75  # one Value band less, from 4 to 3, takes a quarter off a score
UNTESTED, UNTESTED_MAX_CONFIDENCE = "not tested with users yet", 0.5
# What a slice says before the build: the label, what its line must hold, and what is wrong without it.
PRIVACY = (("Personal data", r"\S", "says what data about people the slice reads, stores or sends, or 'none'."),
           ("Who can see it", r"\S", "names the people or the roles."),
           ("Kept for", r"\S", "says how long, and how it is deleted."))
ROLLOUT = (("First", r"\d", "says who gets it first, with a number."),
           ("Stop", r"\b(G|KPI)-\d+.*\d", "names a guardrail or a KPI, and the number that turns the feature off."),
           ("Judge after", r"\d", "says after how many weeks or users the numbers can answer. how_long.py computes it."))
SUMMARY_MAX_WORDS = 350
APPROVED = ("outcome-contract", "option-assessment", "product-slice")  # what a GO approves

# A number, but not the digits of a date or of a name such as E-2, H1 or v3.
DATE = re.compile(r"\b\d{4}-\d\d(-\d\d)?\b")
NUMBER = re.compile(r"(?<![\w.])(?<![A-Za-z]-)\d+(?:,\d{3})*(?:\.\d+)?")


def numbers(text):
    return [float(n.replace(",", "")) for n in NUMBER.findall(DATE.sub("", text))]


def table(text, title):
    """The rows of a section's table as dicts: column name to cell."""
    header, rows = ch.parse_table(ch.section(text, title))
    return [dict(zip(header, row)) for row in rows]


def items(text, title):
    """The '- **X-1** ...' lines of a section, each with the lines under it."""
    return re.findall(r"^- \*\*(\w+-\d+)\*\*(.*(?:\n(?!- |#).*)*)", ch.section(text, title), re.M)


def plain(text):
    """Text without markdown marks, line breaks, capitals, curly quotes and joined letters, so that a quote can be found."""
    text = unicodedata.normalize("NFKC", text)
    return " ".join(re.sub(r"[*`>]", " ", text.translate(str.maketrans("“”‘’", "\"\"''"))).split()).lower()


def find_file(location, feature_dir):
    """The file at a Location, seen from the feature folder or a folder above it."""
    place = find_place(location, feature_dir)
    return place if place and place.is_file() else None


def find_place(location, feature_dir):
    folder = Path(feature_dir).resolve()
    return next((d / location for d in (folder, *folder.parents) if location and (d / location).exists()), None)


# ---------------------------------------------------------------- the four rules


def proof_problem(proof, path):
    """Why a proof does not hold in its source, or None. A proof is "exact words", or a fact = number."""
    quote = re.fullmatch(r'["“](.+)["”]', proof)
    if quote:
        if len(proof.split()) < MIN_QUOTE_WORDS:
            return f"{proof} is too short to prove anything"
        return None if plain(quote.group(1)) in plain(path.read_text(encoding="utf-8", errors="replace")) else f"{path.name} does not say {proof}"
    fact = re.fullmatch(r"(.+\))\s*=\s*([\d,.]+)%?", proof)
    if not fact:
        return f"'{proof}' is not \"exact words\" and not a fact such as share(status = open) = 41%"
    try:
        value, stated = facts.compute(path, fact.group(1)), fact.group(2).replace(",", "")
    except ValueError as why:
        return f"cannot compute {fact.group(1)}: {why}"
    decimals = len(stated.partition(".")[2])
    return None if abs(value - float(stated)) <= 0.5 * 10 ** -decimals + 1e-9 else f"{fact.group(1)} is {value:.4g}, not {stated}"


def check_evidence(pack, feature_dir, add):
    """Return the highest Confidence that each finding allows."""
    kinds, files, limits = {}, {}, {}
    for row in table(pack, "Sources"):
        sid, location = row.get("ID"), re.sub(r" \(from .*\)$", "", row.get("Location", "").replace("`", ""))
        kinds[sid] = row.get("Type")
        if kinds[sid] not in SOURCE_TYPES:
            add("BAD_SOURCE", f"{sid}: Type is '{kinds[sid]}'. Use one of {', '.join(sorted(SOURCE_TYPES))}.")
        files[sid] = find_file(location, feature_dir)
        if sources.is_web(location):
            add("SOURCE_MISSING", f"{sid}: save the page with sources.py, so that its quotes can be looked up. Location is then 'sources/... (from {location})'.")
        elif files[sid] is None:
            add("SOURCE_MISSING", f"{sid}: there is no file '{location}'.")
    for eid, body in items(pack, "Findings"):
        claim, _, rest = body.partition("Sources:")
        cited = ch.ids(r"SRC-\d+", rest.partition("\n")[0])
        proofs = re.findall(r"^\s+- Proof: (SRC-\d+) (.+?)\s*$", body, re.M)
        for sid in sorted(cited - {sid for sid, _ in proofs}):
            add("NO_PROOF", f"{eid} cites {sid}. Add the line '  - Proof: {sid} \"exact words\"' under it, or a computed fact.")
        for sid, proof in proofs:
            problem = proof_problem(proof, files[sid]) if files.get(sid) else None
            if problem:
                add("PROOF_WRONG", f"{eid}, {sid}: {problem}.")
        unproven = set(numbers(claim)) - set(numbers(" ".join(p for _, p in proofs)))
        if unproven:
            add("NUMBER_NOT_PROVEN", f"{eid} says {', '.join(f'{n:.10g}' for n in sorted(unproven))}, but no proof shows that.")
        level = re.search(r"Confidence: (high|medium|low)\b", rest)
        limits[eid] = MAX_CONFIDENCE[level.group(1)] if level else 0
        if not level:
            add("NO_CONFIDENCE", f"{eid} does not say 'Confidence: high', 'medium' or 'low'.")
        elif level.group(1) == "high" and len(cited) < SOURCES_FOR_HIGH and not MEASURED & {kinds.get(s) for s in cited}:
            add("OVERSTATED", f"{eid} says high. That needs measured data or {SOURCES_FOR_HIGH} independent sources.")
    return limits


def check_inputs(pack, feature_dir, add):
    """Every file that the agent got is in the pack: as a source, or under the gaps with the reason."""
    line = re.search(r"^Inputs: *(\S.*)", ch.section(pack, "Sources"), re.M)
    if not line:
        add("NO_INPUTS", "Sources has no line such as 'Inputs: `research/`, the web'. Name every file and folder that you got.")
        return
    for name in re.findall(r"`(.+?)`", line.group(1)):
        place = find_place(name, feature_dir)
        if place is None:
            add("SOURCE_MISSING", f"Inputs: there is no file or folder '{name}'.")
            continue
        paths = [name if place.is_file() else f"{name.rstrip('/')}/{p.relative_to(place).as_posix()}" for p in sources.files(place)]
        for path in paths:
            if path not in pack:
                add("NOT_READ", f"'{path}' is not in the pack. Read it, or name it under 'Gaps and open questions' and say why not.")


def check_competitors(pack, wanted, add):
    """A pack that used the web has a Competitors part. Each row stands on a finding from a market source."""
    part = re.search(r"^### Competitors\n(.*?)(?=^##|\Z)", pack, re.M | re.S)
    if not part:
        if wanted:
            add("NO_COMPETITORS", "The web is an input, but there is no '### Competitors' part. Say who else solves this problem, or that you found nobody.")
        return
    header, rows = ch.parse_table(part.group(1))
    market = {row.get("ID") for row in table(pack, "Sources") if row.get("Type") == "market"}
    proven = {eid for eid, body in items(pack, "Findings") if market & ch.ids(r"SRC-\d+", body)}
    for row in (dict(zip(header, cells)) for cells in rows):
        if not proven & ch.ids(r"E-\d+", row.get("Evidence", "")):
            add("COMPETITOR_NOT_PROVEN", f"{row.get('Competitor')}: Evidence is '{row.get('Evidence', '')}'. Name a finding that has a market source.")


def kpi_table(contract):
    """KPI ID to its row, with the numbers of Baseline and Target. A baseline that nobody measured is None."""
    first = lambda cell: next(iter(numbers(cell)), None)
    return {k.get("ID"): {**k, "from": first(k.get("Baseline", "")), "to": first(k.get("Target", ""))} for k in table(contract, "KPIs")}


def kpi_move(value_cell):
    """'4 (KPI-1 -2)' is ('KPI-1', -2.0): what the item changes for each user that it reaches."""
    move = re.search(r"\((KPI-\d+) ([+−–-]) ?(\d+(?:\.\d+)?)", value_cell)
    return (move.group(1), float(move.group(3)) * (1 if move.group(2) == "+" else -1)) if move else (None, 0.0)


def value_band(kpi, move):
    """The Value band of a move, or None when the way from baseline to target is not known."""
    if kpi["from"] is None or kpi["to"] in (None, kpi["from"]):
        return None
    share = move / (kpi["to"] - kpi["from"])
    return 1 + sum(share >= edge - 1e-9 for edge in GAP_EDGES)


def close_calls(rows, pick, label):
    """The other rows whose score is near the score of the pick, or above it."""
    score = {row.get(label): ch.first_number(row.get("Score")) or 0 for row in rows}
    return [name for name in score if name != pick and score[name] >= CLOSE * score.get(pick, 0) > 0]


def findings(docs):
    return dict(items(docs.get("evidence-pack", ""), "Findings"))


def own_call(text, add):
    """True if the text has a line "Product Lead's call: <why> (<name>, <date>)". Only a person can make it."""
    call = re.search(r"^Product Lead['\u2019]s call:(.*)", text, re.M)
    signed = call and re.search(r"\w.*\((.+), \d{4}-\d\d-\d\d\)\.?\s*$", call.group(1))
    if call and (not signed or ch.is_agent_name(signed.group(1))):
        add("CALL_NOT_SIGNED", "Write 'Product Lead's call: <why> (<name>, <YYYY-MM-DD>)'. Only a person can make this call.")
    return bool(call)


def check_scores(rows, label, pick, reason, kpis, proof, old, add):
    """Reach comes from a finding, Value is a move of a KPI, and a close call is named."""
    if rows and "Reach" not in rows[0]:
        if not old:
            add("NO_REACH", "The score has no Reach. Say for each row which share of the users it reaches, and which KPI it moves.")
        return
    for row in rows:
        name, cell = row.get(label), row.get("Reach", "")
        reach, cited = ch.first_number(cell), ch.ids(r"E-\d+", cell)
        if "guess" in cell:
            if (ch.first_number(row.get("Confidence")) or 0) > GUESS_MAX_CONFIDENCE:
                add("REACH_NOT_PROVEN", f"'{name}': Reach is a guess, so its Confidence is {GUESS_MAX_CONFIDENCE} at most.")
        elif JUDGED in cell:
            if (ch.first_number(row.get("Confidence")) or 0) > JUDGED_MAX_CONFIDENCE:
                add("REACH_NOT_PROVEN", f"'{name}': Reach is the Product Lead's own number, so its Confidence is {JUDGED_MAX_CONFIDENCE} at most.")
        elif not (reach == 100 and "(all" in cell) and not any(reach in numbers(proof.get(e, "")) for e in cited):
            add("REACH_NOT_PROVEN", f"'{name}': Reach is '{cell}'. Name the finding that has this number, such as '40% (E-2)'. Else write '100% (all)' or '40% (guess)'.")
        band, (kid, move) = ch.first_number(row.get("Value")), kpi_move(row.get("Value", ""))
        if band is None:
            continue
        if kid not in kpis:
            if band != 1:
                add("VALUE_NOT_A_MOVE", f"'{name}': Value is '{row.get('Value')}'. Say what it changes for each user that it reaches, such as '4 (KPI-1 -2)'.")
            continue
        right = value_band(kpis[kid], move)
        if right and band != right:
            add("VALUE_NOT_A_MOVE", f"'{name}': {move:+g} on the way from {kpis[kid]['Baseline']} to {kpis[kid]['Target']} is Value {right}, not {band:g}.")
    if own_call(reason, add):  # a reason that no score has, such as compliance or strategy
        return
    unnamed = [name for name in close_calls(rows, pick, label) if name not in "".join(re.findall(r"^Close call:.*", reason, re.M))]
    if unnamed:
        add("CLOSE_CALL", f"The score of {' and '.join(unnamed)} is near the score of {pick}, or above it. One band can change the order. Add the line 'Close call: {', '.join(unnamed)}.' and say why {pick} wins. If the Product Lead has another reason, that is a 'Product Lead's call:' line.")


def picked_item(contract):
    """The backlog item that 'Picked feature' names first, or None."""
    text = ch.section(contract, "Picked feature")
    places = {row["Item"]: text.find(row["Item"]) for row in table(contract, "Ranked backlog") if row.get("Item")}
    return min((name for name in places if places[name] >= 0), key=lambda name: (places[name], -len(name)), default=None)


def check_kpis(text, known, add):
    """A KPI is a number with a date, and today's number is one of the known numbers."""
    for kpi in table(text, "KPIs"):
        baseline = kpi.get("Baseline", "")
        for cell in ("Baseline", "Target"):
            if not numbers(kpi.get(cell, "")) and not (cell == "Baseline" and baseline.startswith("unknown")):
                add("VAGUE_KPI", f"{kpi.get('ID')}: {cell} is '{kpi.get(cell)}'. Give a number.")
        try:
            date.fromisoformat(kpi.get("By when", ""))
        except ValueError:
            add("VAGUE_KPI", f"{kpi.get('ID')}: By when is '{kpi.get('By when')}'. Give a date, YYYY-MM-DD.")
        if not baseline.startswith("unknown") and numbers(baseline) and numbers(baseline)[0] not in known:
            add("BASELINE_NOT_PROVEN", f"{kpi.get('ID')}: no finding and no metrics baseline has the number {baseline}. Write unknown if nobody measured it.")
    for row in table(text, "Guardrails"):
        if not numbers(row.get("Limit", "")):
            add("VAGUE_KPI", f"{row.get('ID')}: Limit is '{row.get('Limit')}'. Give a number.")


def check_contract(text, docs, limits, add):
    check_kpis(text, numbers(ch.section(docs.get("evidence-pack", ""), "Findings") + docs.get("metrics-baseline", "")), add)
    for row in table(text, "Ranked backlog"):
        allowed = [limits[e] for e in ch.ids(r"E-\d+", row.get("Evidence", "")) if e in limits]
        if allowed and JUDGED in row.get("Confidence", ""):
            allowed.append(JUDGED_MAX_CONFIDENCE)
        if allowed and (ch.first_number(row.get("Confidence")) or 0) > max(allowed):
            add("CONFIDENCE_ABOVE_EVIDENCE", f"'{row.get('Item')}': its evidence allows Confidence {max(allowed):g} at most.")
    pick, old = picked_item(text), "gate-a-decision" in docs
    if pick is None and not old:
        add("PICK_NOT_IN_BACKLOG", "'Picked feature' does not name an item of the ranked backlog.")
    check_scores(table(text, "Ranked backlog"), "Item", pick, ch.section(text, "Picked feature"), kpi_table(text), findings(docs), old, add)


def check_options(text, docs, feature_dir, add):
    confidence = {row.get("Option"): ch.first_number(row.get("Confidence")) or 0 for row in table(text, "Comparison")}
    learned = dict(items(text, "What the prototypes showed"))
    check_scores(table(text, "Comparison"), "Option", ch.chosen_option(text), ch.section(text, "Chosen option"),
                 kpi_table(docs.get("outcome-contract", "")), findings(docs), "gate-a-decision" in docs, add)
    for oid, body in items(text, "Options"):
        where = re.search(r"Prototype: (\S+?)\.?\s*$", body)
        folder = Path(feature_dir) / where.group(1) if where else None
        if folder is None or not (where.group(1).startswith("http") or len([p for p in folder.rglob("*") if p.is_file() and p.stat().st_size]) > 1):
            add("PROTOTYPE_MISSING", f"{oid} has nothing to try. Its folder needs a README.md and the prototype.")
        if UNTESTED in learned.get(oid, "").lower():
            if confidence.get(oid, 0) > UNTESTED_MAX_CONFIDENCE:
                add("UNTESTED_CONFIDENCE", f"{oid} is not tested with users, so its Confidence is {UNTESTED_MAX_CONFIDENCE} at most.")
        elif not any(find_file(p, feature_dir) for p in re.findall(r"[\w./-]+\.\w+", learned.get(oid, ""))):
            add("TEST_NOT_RECORDED", f"{oid}: name the file with the notes of the user test, or write 'Not tested with users yet'.")


    chosen = re.search(r"^Chosen: (O-\d+)", text, re.M)
    plan = Path(feature_dir) / "prototypes" / "test-plan.md"
    if chosen and UNTESTED in learned.get(chosen.group(1), "").lower() and not (plan.exists() and re.search(r"^- Pass: .*\d", ch.read(plan), re.M)):
        add("NO_TEST_PLAN", f"No user has tried {chosen.group(1)}. prototypes/test-plan.md needs the people, the tasks, and a line '- Pass:' with a number.")


def check_short_path(text, docs, feature_dir, add):
    """A slice without research says who decided that and why, and each of its needs is in the exact words of a source."""
    reason = ch.section(text, ch.SHORT)
    if not reason:
        return
    there = [f"{name}.md" for name in ch.SKIPPED if name in docs]
    if there:
        add("SHORT_PATH_MIXED", f"This feature has {' and '.join(there)}, so it is not on the short path. Use these files and delete the section '{ch.SHORT}'.")
        return
    if not own_call(reason, add):
        add("CALL_NOT_SIGNED", "The short path needs the line 'Product Lead's call: <why this needs no research> (<name>, <YYYY-MM-DD>)'.")
    known = numbers(docs.get("metrics-baseline", ""))
    for eid, body in items(text, ch.SHORT):
        proofs = re.findall(r"^\s+- Proof: `(.+?)` (.+?)\s*$", body, re.M)
        if not proofs:
            add("NO_PROOF", f"{eid} needs the line '  - Proof: `<file>` \"exact words\"' under it.")
        for location, proof in proofs:
            known += numbers(proof)
            path = find_file(location, feature_dir)
            problem = proof_problem(proof, path) if path else f"there is no file '{location}'"
            if problem:
                add("PROOF_WRONG", f"{eid}: {problem}.")
    check_kpis(text, known, add)


def check_slice(text, docs, add):
    stories, design = ch.section(text, "Stories"), ch.section(text, "Design")
    for story in re.split(r"^### ", stories, flags=re.M)[1:]:
        sid = story.split(maxsplit=1)[0]
        if not re.search(r"\bAs an? .+?\bI want .+?\bso that ", story, re.S):
            add("STORY_FORMAT", f"{sid} does not say 'As a ..., I want ..., so that ...'.")
        for criterion in re.findall(r"- \[[ xX]\] (.*(?:\n(?!\s*- )[ \t]*\S.*)*)", story):
            if not re.match(r"Given\b.+\bwhen\b.+\bthen\b", criterion, re.S):
                add("BAD_CRITERION", f"{sid}: '{criterion[:50]}' does not say 'Given ..., when ..., then ...', so QA cannot test it.")
    if len(design.strip().splitlines()) < 2:
        add("DESIGN_EMPTY", "The Design section is empty or one line.")
    recorded, wanted = ch.section(text, "Measurement"), ch.ids(r"KPI-\d+", " ".join(re.findall(r"Traces to:(.*)", stories)))
    if recorded:
        wanted |= {row.get("ID") for row in table(ch.kpi_source(docs), "Guardrails")}
    known = {row.get("ID") for row in table(text, "Measurement") if row.get("Event or field")} if recorded else ch.ids(r"KPI-\d+", design)
    for kpi in sorted(wanted - known):
        add("KPI_NOT_MEASURED", f"Measurement does not say which event or field records {kpi}, so nobody can see if it moved.")
    for title, code, needed in (("Privacy and security", "NO_PRIVACY", PRIVACY), ("Rollout", "NO_ROLLOUT", ROLLOUT)):
        body = ch.section(text, title)
        if not body or re.search(r"^n/a: \S", body, re.M):  # a missing section has its own message
            continue
        for label, pattern, what in needed:
            line = ch.field(text, title, label)
            if not re.search(pattern, line):
                add(code, f"'- {label}:' in {title} {what}")
            if label == "Personal data" and line.lower().startswith("none"):
                break
    check_cost(text, docs.get("option-assessment", ""), add)
    if not ch.bullets(text, "NFRs"):
        add("NO_NFRS", "The Product Slice has no NFRs.")
    for nfr in ch.bullets(text, "NFRs"):
        if not (numbers(nfr) and re.search(r"\bunder\b.+\bmeasured by\b", nfr)):
            add("NFR_FORMAT", f"'{nfr[:50]}' needs a number, 'under ...' and 'measured by ...'.")


def check_cost(text, assessment, add):
    """The slice says what it costs and who confirmed that, and the score of the chosen option uses the same bands."""
    if not ch.section(text, "Cost"):  # a missing section has its own message
        return
    bands = re.search(r"\bcost ([1-5])\b.*\btime to market ([1-5])\b", ch.field(text, "Cost", "Estimate"), re.I)
    who = ch.field(text, "Cost", "Confirmed by")
    if not bands:
        add("NO_COST", "'- Estimate:' in Cost says what it takes to build and run, and ends with the bands, such as 'Cost 3, time to market 2'.")
    if not who or ch.is_agent_name(who.split(",")[0]):
        add("NO_COST", f"'- Confirmed by:' in Cost is '{who}'. Name the person who confirmed it, or write 'nobody yet'.")
    chosen = ch.chosen_option(assessment)
    for row in table(assessment, "Comparison"):
        scored = [ch.first_number(row.get(name)) for name in ("Cost", "Time to market")]
        if bands and row.get("Option") == chosen and None not in scored and scored != [float(b) for b in bands.groups()]:
            add("COST_CHANGED", f"The slice says Cost {bands.group(1)} and time to market {bands.group(2)}, but {chosen} was scored with {scored[0]:g} and {scored[1]:g}. "
                                f"Change these two bands and the score of {chosen} in option-assessment.md.")


def check_summary(feature_dir):
    """summary.md is for people who do not know the plugin: one page, no IDs, and only numbers that the files have."""
    issues, path, earlier = [], Path(feature_dir) / "summary.md", ch.last_cycle(feature_dir)
    add = lambda code, message: issues.append(ch.Issue(code, path.name, message))
    if not path.exists():
        add("NO_SUMMARY", "There is no summary.md. /agentic-pm:status <feature> writes it.")
        return issues
    text, files = ch.read(path), [*ch.load(feature_dir).values(), *(ch.load(earlier).values() if earlier else ())]
    if "{{" in text or "<!--" in text:
        add("PLACEHOLDER", "Fill in every '{{...}}' and delete the comment with the rules.")
    strange = sorted(set(numbers(text)) - set(numbers("\n".join(files))))
    if strange:
        add("SUMMARY_NUMBER", f"No file of this feature has {', '.join(f'{n:.10g}' for n in strange)}. Use the number from the files, or write the summary again if they changed.")
    codes = sorted(ch.ids(r"\b(?:KPI|SRC|[A-Z])-\d+\b", text))
    if codes:
        add("SUMMARY_IDS", f"Say in words what {', '.join(codes)} means. The reader does not know these files.")
    if len(text.split()) > SUMMARY_MAX_WORDS:
        add("SUMMARY_TOO_LONG", f"The summary has {len(text.split())} words. One page is {SUMMARY_MAX_WORDS} at most.")
    return issues


def version(feature_dir):
    """A fingerprint of the files that a GO approves. A ticked box or a changed front matter does not count."""
    texts = [ch.read(p) if p.exists() else "" for p in (Path(feature_dir) / f"{name}.md" for name in APPROVED)]
    bodies = [re.sub(r"\A---\n.*?\n---\n", "", t, flags=re.S).lower().replace("[x]", "[ ]").split() for t in texts]
    return hashlib.sha256(repr(bodies).encode()).hexdigest()[:10]


def changed_after_go(feature_dir, gate):
    approved = ch.field(gate, "Decided by", "Approved version")
    return ch.decision_value(gate, "Decision") == "GO" and approved not in ("", version(feature_dir))


def check(feature_dir, docs, issues):
    def add_to(name):
        return lambda code, message: issues.append(ch.Issue(code, f"{name}.md", message))

    limits = check_evidence(docs["evidence-pack"], feature_dir, add_to("evidence-pack")) if "evidence-pack" in docs else {}
    if "evidence-pack" in docs:
        pack, add = docs["evidence-pack"], add_to("evidence-pack")
        fresh = "outcome-contract" not in docs  # later, a new input is for the next cycle
        if fresh:
            check_inputs(pack, feature_dir, add)
        check_competitors(pack, fresh and re.search(r"^Inputs:.*\bthe web\b", pack, re.M), add)
    if "outcome-contract" in docs:
        check_contract(docs["outcome-contract"], docs, limits, add_to("outcome-contract"))
    if "option-assessment" in docs:
        check_options(docs["option-assessment"], docs, feature_dir, add_to("option-assessment"))
    if "product-slice" in docs:
        check_slice(docs["product-slice"], docs, add_to("product-slice"))
        check_short_path(docs["product-slice"], docs, feature_dir, add_to("product-slice"))
    gate = docs.get("gate-a-decision", "")
    if changed_after_go(feature_dir, gate):
        add_to("gate-a-decision")("CHANGED_AFTER_GO", "The contract, the option or the slice changed after GO. The Product Lead decides again.")
    elif ch.decision_value(gate, "Decision") == "GO" and not ch.field(gate, "Decided by", "Approved version"):
        add_to("gate-a-decision")("NO_APPROVED_VERSION", f"A GO needs the line '- Approved version: {version(feature_dir)}' under 'Decided by'.")
