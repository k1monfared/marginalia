#!/usr/bin/env python3
"""Deterministic import: /home/k1/public/improv/exercises.log -> skills/improv/ skeletons.

Produces one SKILL.md per exercise plus _process/ logs. No merging, no
interpretation: merging and enrichment are later passes documented in
skills/improv/_process/conversion.log.

Outputs:
  skills/improv/<slug>/SKILL.md          (skeleton with TODO-A markers)
  skills/improv/_process/conversion.log  (mapping decisions)
  skills/improv/_process/merge-map.log   (merge candidates for the merge pass)
  skills/improv/_process/graph-candidates.log (edge candidates for the graph pass)
  skills/improv/_process/theme-index.log (theme clusters from the compendium index)
"""

import re
import sys
from pathlib import Path

import yaml

SRC = Path("/home/k1/public/improv/exercises.log")
ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills" / "improv"
PROC = SKILLS / "_process"

INDENT = 4

CORE_FIELDS = {"players", "setup", "goal", "rules"}

FIELD_LABELS = {
    "players", "setup", "goal", "rules", "source", "from", "format", "context",
    "notes", "coaching", "variations", "variants", "variation", "progressions",
    "example", "examples", "key concept", "pitfalls", "watch for",
    "teaching stages", "servant rules", "master rules",
    "improvements to reject", "escape hatches", "background theory",
    "his examples", "his framing", "see also",
}

PROVENANCE = {
    "cig": "Canadian Improv Games exercise library (improv.ca)",
    "ucalgary": "Act Your Science workshops, University of Calgary with Loose Moose Theatre",
    "teambuilding": "teambuilding.com improv games list",
    "archive": "classroom tradition via improvarchive.org",
    "book:impro": "Keith Johnstone, Impro (1979)",
    "book:storytellers": "Keith Johnstone, Impro for Storytellers (1999)",
}

# fields that carry the game procedure -> The move
MOVE_FIELDS = {"players", "setup", "rules", "format", "variations", "variants",
               "progressions", "teaching stages", "servant rules", "master rules",
               "improvements to reject", "escape hatches"}
# fields that are coach commentary -> parked under Coaching notes in The move
COACH_FIELDS = {"coaching", "notes", "key concept", "pitfalls", "watch for",
                "background theory", "his framing", "context"}
# fields holding examples -> Worked micro-example
EXAMPLE_FIELDS = {"his examples", "example", "examples"}
# provenance fields -> Source section
SOURCE_FIELDS = {"source", "from"}
# cross references -> Related skills
RELATED_FIELDS = {"see also"}

GRAPH_PATTERNS = [
    ("requires", r"[Pp]lay ([A-Z][\w'\-!,]+(?: [A-Z]?[\w'\-!,]+){0,5}) first"),
    ("requires", r"after ([^.]+?(?:version|form|game)[^.]*?) (?:is|are) mastered"),
    ("requires", r"[Ff]ollow-?on drill from ([A-Z][\w'\-!,]+(?: [A-Z]?[\w'\-!,]+){0,5})"),
    ("requires", r"[Ww]arm-?up for ([A-Z][\w'\-!,]+(?: [A-Z]?[\w'\-!,]+){0,5})"),
    ("requires", r"[Gg]ateway game to ([A-Z][\w'\-!,]+(?: [A-Z]?[\w'\-!,]+){0,5})"),
    ("requires", r"Setup: ([^.\n]*\bfirst\b[^.\n]*)"),
    ("requires", r"must come first"),
    ("variant-of", r"[Vv]ariation of ([A-Z][\w'\-!,]+(?: [A-Z]?[\w'\-!,]+){0,5})"),
    ("variant-of", r"(?:direct )?precursor of (?:the )?([\w'\-!]+(?: [\w'\-!]+){0,5})"),
    ("variant-of", r"developed forms? of"),
    ("variant-of", r"founding (?:exercise|form|game)"),
    ("variant-of", r"[Ee]volution of ([A-Z][\w'\-!,]+(?: [A-Z]?[\w'\-!,]+){0,5})"),
    ("variant-of", r"[Ss]pin-?off of (?:the )?([\w'\-!]+(?: [\w'\-!]+){0,5})"),
    ("variant-of", r"the 1979 [\w-]* ?form of the game above"),
    ("variant-of", r"close twin of ([A-Z][\w'\-!,]+(?: [A-Z]?[\w'\-!,]+){0,5})"),
    ("variant-of", r"equals round \w+ of ([A-Z][\w'\-!,]+(?: [A-Z]?[\w'\-!,]+){0,5})"),
    ("variant-of", r"leads naturally to (?:the )?([\w'\-!]+(?: [\w'\-!]+){0,5})"),
    ("variant-of", r"[Ff]eeds? (?:directly )?into ([A-Z][\w'\-!,]+(?: [A-Z]?[\w'\-!,]+){0,5})"),
    ("variant-of", r"relocated beside"),
    ("variant-of", r"relocated to head this family"),
]

MERGE_PATTERNS = [
    r"[Vv]ariation of ([A-Z][\w'\-!,]+(?: [A-Z]?[\w'\-!,]+){0,5})(?: above| below)?",
    r"close twin of ([A-Z][\w'\-!,]+(?: [A-Z]?[\w'\-!,]+){0,5}) above",
    r"equals round \w+ of ([A-Z][\w'\-!,]+(?: [A-Z]?[\w'\-!,]+){0,5}) above",
    r"the (?:circle-drill|expert-interview|simple unison|modern performance line-up|modern circle|workshop adaptation) form",
    r"the 1979 [\w-]* ?form of the game above",
]


def parse_loglog(path):
    root = {"text": "(root)", "children": [], "line": 0}
    stack = [(-1, root)]
    for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not raw.strip():
            continue
        m = re.match(r"^(\s*)- (.*)$", raw)
        if not m:
            continue
        level = len(m.group(1)) // INDENT
        node = {"text": m.group(2).strip(), "children": [], "line": lineno}
        while len(stack) > 1 and stack[-1][0] >= level:
            stack.pop()
        stack[-1][1]["children"].append(node)
        stack.append((level, node))
    return root


def node_text(node):
    """Text without trailing #tags; returns (name, tags)."""
    tags = re.findall(r"#\S+", node["text"])
    name = re.sub(r"\s*(?:#\S+\s*)+$", "", node["text"]).strip()
    return name, tags


def label_of(text):
    """Best-effort field label for a line like 'Players: 2' or 'Rules, one minute limit per scene'."""
    m = re.match(r"^([A-Za-z][A-Za-z' \-]*?)\s*(?:,\s*[^:]+)?(?::|$)", text)
    if not m:
        return None, text
    cand = m.group(1).strip().lower().rstrip(" ,")
    # exact or prefix match against known labels
    if cand in FIELD_LABELS or cand in CORE_FIELDS:
        return cand, None
    for lab in sorted(FIELD_LABELS | CORE_FIELDS, key=len, reverse=True):
        if cand.startswith(lab) and len(cand) <= len(lab) + 2:
            return lab, None
    if ":" in text:
        return None, text  # unknown labeled line, keep verbatim
    return None, None  # plain bullet text


def split_field(node):
    """Return (label_or_None, value, is_field). Handles 'Label: v', 'Label (note): v',
    and colon-less field heads like 'Rules, one minute limit per scene'."""
    text = node["text"]
    m = re.match(
        r"^([A-Za-z][A-Za-z' \-]*?)\s*(?:\([^)]*\))?\s*(?:,\s*[^:]+)?:\s*(.*)$", text)
    if m:
        cand = m.group(1).strip().lower().rstrip(" ,")
        for lab in sorted(FIELD_LABELS | CORE_FIELDS, key=len, reverse=True):
            if cand == lab or (cand.startswith(lab) and len(cand) <= len(lab) + 2):
                return lab, m.group(2).strip(), True
    if ":" in text:
        return None, text, False
    # colon-less known field head with children, e.g. 'Rules, one minute limit per scene'
    for lab in sorted(FIELD_LABELS | CORE_FIELDS, key=len, reverse=True):
        if re.match(rf"^{lab}\b", text, re.IGNORECASE) and text[len(lab):len(lab)+2] in ("", ", ", " ("):
            return lab, text[len(lab):].strip(" ,"), True
    return None, text, False


def is_exercise(node):
    for child in node["children"]:
        lab, _, is_field = split_field(child)
        if is_field and lab in CORE_FIELDS:
            return True
    return False


def slugify(name):
    s = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return re.sub(r"-{2,}", "-", s)


def render_bullets(node, depth):
    out = ["  " * (depth - 1) + "- " + node["text"]]
    for c in node["children"]:
        out.extend(render_bullets(c, depth + 1))
    return out


def render_field(node):
    lab, value, _ = split_field(node)
    display = lab.replace("-", " ").title() if lab else None
    if display:
        head = f"**{display}:** {value}".rstrip()
    else:
        head = node["text"]
    out = [head]
    for c in node["children"]:
        out.extend(render_bullets(c, 1))
    return out


def flatten_text(node):
    lines = [(node["line"], node["text"])]
    for c in node["children"]:
        lines.extend(flatten_text(c))
    return lines


def trunc(s, n=320):
    s = re.sub(r"\s+", " ", s).strip()
    return s[: n - 1] + "…" if len(s) > n else s


def main():
    if SKILLS.exists() and any(SKILLS.iterdir()):
        print(f"Refusing to run: {SKILLS} already exists and is not empty.", file=sys.stderr)
        print("Merge/enrich passes may have modified it. Wipe manually to re-import.", file=sys.stderr)
        return 1

    tree = parse_loglog(SRC)

    # existing slugs across the library, for global uniqueness
    existing_names = set()
    for p in (ROOT / "skills").rglob("SKILL.md"):
        try:
            t = p.read_text(encoding="utf-8")
            if t.startswith("---\n"):
                fm = yaml.safe_load(t[4: t.find("\n---\n", 4)]) or {}
                if isinstance(fm.get("name"), str):
                    existing_names.add(fm["name"])
        except Exception:
            continue

    sections = []
    theme_index_node = None
    for child in tree["children"]:
        name, tags = node_text(child)
        if name == "Improv Exercise Compendium":
            continue
        if name == "Skill index":
            theme_index_node = child
        elif "#" in child["text"]:
            sections.append(child)

    exercises = []  # dicts with all metadata
    used_slugs = dict()  # slug -> count
    for section in sections:
        sec_name, _ = node_text(section)
        chapter_node = None
        if "JOHNSTONE" in sec_name.upper():
            for chapter in section["children"]:
                ch_name, ch_tags = node_text(chapter)
                for node in chapter["children"]:
                    if is_exercise(node):
                        exercises.append(
                            {"node": node, "section": sec_name, "chapter": ch_name,
                             "chapter_tags": ch_tags})
        else:
            for node in section["children"]:
                if is_exercise(node):
                    exercises.append({"node": node, "section": sec_name, "chapter": None,
                                      "chapter_tags": []})

    # assign unique slugs
    by_name = {}
    for ex in exercises:
        name, tags = node_text(ex["node"])
        ex["name"] = name
        ex["tags"] = tags
        base = slugify(name)
        slug = base
        n = 2
        while slug in existing_names or (slug in used_slugs and slug != base):
            slug = f"{base}-{n}"
            n += 1
        if base in used_slugs and slug == base:
            slug = f"{base}-2"
            while slug in existing_names or slug in used_slugs:
                n += 1
                slug = f"{base}-{n}"
        used_slugs[slug] = True
        ex["slug"] = slug
        by_name.setdefault((name, ex["section"], ex["chapter"]), []).append(ex)

    # ---------- write SKILL.md skeletons ----------
    SKILLS.mkdir(parents=True, exist_ok=True)
    for ex in exercises:
        node, sec, ch = ex["node"], ex["section"], ex["chapter"]
        name, tags = ex["name"], ex["tags"]

        move_blocks, coach_blocks, example_blocks, source_bits, see_also = [], [], [], [], []
        for child in node["children"]:
            lab, value, is_field = split_field(child)
            if not is_field:
                move_blocks.extend(render_bullets(child, 1))
            elif lab == "goal":
                continue  # goal feeds description + When to reach for this only
            elif lab in MOVE_FIELDS:
                move_blocks.extend(render_field(child))
            elif lab in COACH_FIELDS:
                coach_blocks.extend(render_field(child))
            elif lab in EXAMPLE_FIELDS:
                example_blocks.extend(render_field(child))
            elif lab in SOURCE_FIELDS:
                source_bits.extend(render_field(child))
            elif lab in RELATED_FIELDS:
                see_also.extend(render_field(child))
            else:
                move_blocks.extend(render_field(child))

        # sources frontmatter
        provs = [PROVENANCE[t] for t in tags if t in PROVENANCE]
        if ch:
            src_ch = ch
            if not provs:
                provs = [PROVENANCE.get("book:impro", "")
                         if "Impro 1979" in ch else PROVENANCE.get("book:storytellers", "")]
        else:
            src_ch = f"Compendium: {sec}"
        src_note = f"Exercise '{name}'"
        if provs:
            src_note += "; via " + "; ".join(p for p in provs if p)
        src_note += f"; compendium line {node['line']}"

        fm = {
            "name": ex["slug"],
            "description": "",
            "type": "atomic",
            "book": "improv",
            "sources": [{"chapter": src_ch, "note": src_note}],
            "tags": [],
            "related": [],
        }
        for child in node["children"]:
            lab, value, _ = split_field(child)
            if lab == "goal":
                fm["description"] = trunc(value or " ".join(
                    c["text"] for c in child["children"]))
                break
        if not fm["description"]:
            fm["description"] = trunc(name + " — " + (src_ch))

        body = []
        body.append("## When to reach for this")
        body.append("")
        body.append(f"TODO-A: rewrite the goal as a trigger scenario. Source goal: {fm['description']}")
        body.append("")
        body.append("## The move")
        body.append("")
        body.extend(move_blocks)
        body.append("")
        if coach_blocks:
            body.append("**Coaching notes (from source, to redistribute into Signal/Failure):**")
            body.append("")
            body.extend(coach_blocks)
            body.append("")
        body.append("## Signal it landed")
        body.append("")
        body.append("TODO-A: from the coaching notes above, what does success look like?")
        body.append("")
        body.append("## Probe before & after")
        body.append("")
        body.append("TODO-A: Before — readiness self-checks. After — did-it-land self-checks.")
        body.append("")
        body.append("## Failure mode this prevents")
        body.append("")
        body.append("TODO-A: the failure this exercise exists to catch.")
        body.append("")
        if example_blocks:
            body.append("## Worked micro-example")
            body.append("")
            body.extend(example_blocks)
            body.append("")
        body.append("## Source")
        body.append("")
        if source_bits:
            body.extend(source_bits)
            body.append("")
        body.append(f"- {src_note}")
        body.append("")
        body.append("## Related skills")
        body.append("")
        if see_also:
            body.extend(f"- (from compendium) {line.lstrip('- ').strip()}" if not line.startswith("- ") else f"- (from compendium) {line[2:]}" for line in see_also)
        else:
            body.append("- (none from the compendium; the graph pass may add)")

        skill_md = "---\n" + yaml.safe_dump(fm, allow_unicode=True, sort_keys=False, width=999) + "---\n\n" + "\n".join(body) + "\n"
        d = SKILLS / ex["slug"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "SKILL.md").write_text(skill_md, encoding="utf-8")

    # ---------- merge map ----------
    # Generous detection: every line that explicitly marks a duplicate/variation
    # relationship, plus same-name pairs. The merge pass adjudicates with judgment.
    merge_lines = [
        "- Merge Map (candidates detected from explicit markers; adjudicated by the merge pass)",
        "- Policy: merge only when the member says 'Variation of X' / 'form of the game above' /",
        "  is a same-name pair; related-but-distinct games stay separate and become graph edges.",
        "",
    ]
    n_merge = 0
    by_simple_name = {}
    for ex in exercises:
        by_simple_name.setdefault(ex["name"], []).append(ex)
    for name, group in sorted(by_simple_name.items()):
        if len(group) > 1:
            n_merge += 1
            merge_lines.append(f"    - SAME-NAME: '{name}' -> " + ", ".join(e["slug"] for e in group))
            for e in group:
                merge_lines.append(f"        - {e['slug']} (compendium line {e['node']['line']})")

    MERGE_LINE = re.compile(
        r"(?i)\bvariation\b|form of the (?:game|circle)|twin of|the 1979 \S* ?form|"
        r"relocated beside|relocated to head|companion (?:writing|form)|workshop adaptation")
    seen_merge = set()
    for ex in exercises:
        for ln, text in flatten_text(ex["node"]):
            if ln in seen_merge or not MERGE_LINE.search(text):
                continue
            seen_merge.add(ln)
            n_merge += 1
            m = re.search(
                r"(?:[Vv]ariation of|[Tt]win of|core of|equals round \w+ of|form of)\s+"
                r"([A-Z][\w'\-!:,\.]+(?: [\w'\-!:,\.]+){0,6}?)(?: above| below)?\b",
                text)
            target = m.group(1).strip(" ,.") if m else "(same family, see quote)"
            merge_lines.append(
                f"    - MARKED: {ex['slug']} -> '{target}' — \"{trunc(text, 200)}\" (line {ln})")

    # ---------- graph candidates ----------
    graph_lines = ["- Graph Candidates (evidence extracted verbatim; adjudicated by the graph pass)", ""]
    n_cand = 0
    for ex in exercises:
        entries = []
        for ln, text in flatten_text(ex["node"]):
            if re.match(r"^see also", text, re.IGNORECASE):
                entries.append(f"        - see-also: \"{trunc(text, 200)}\" (line {ln})")
            for kind, pat in GRAPH_PATTERNS:
                m = re.search(pat, text)
                if m:
                    target = m.group(1).strip() if m.groups() else "(family)"
                    entries.append(f"        - {kind}: -> '{target}' — \"{trunc(text, 200)}\" (line {ln})")
                    break
        if entries:
            n_cand += len(entries)
            graph_lines.append(f"    - {ex['slug']} ({ex['name']})")
            graph_lines.extend(entries)

    # ---------- theme index ----------
    theme_lines = ["- Theme Index (from the compendium's own skill index; for tagging)", ""]
    if theme_index_node:
        for child in theme_index_node["children"]:
            text = child["text"]
            if ":" in text:
                theme, names = text.split(":", 1)
                theme_lines.append(f"    - {theme.strip()}: {names.strip()}")
    theme_lines.append("")
    theme_lines.append("    - Exercise-level #theme tags (from compendium):")
    for ex in exercises:
        themes = [t for t in ex["tags"] if t not in PROVENANCE]
        if themes:
            theme_lines.append(f"        - {ex['slug']}: {', '.join(themes)}")

    PROC.mkdir(parents=True, exist_ok=True)
    (PROC / "merge-map.log").write_text("\n".join(merge_lines) + "\n", encoding="utf-8")
    (PROC / "graph-candidates.log").write_text("\n".join(graph_lines) + "\n", encoding="utf-8")
    (PROC / "theme-index.log").write_text("\n".join(theme_lines) + "\n", encoding="utf-8")

    print(f"Sections: {len(sections)}")
    for s in sections:
        n, _ = node_text(s)
        print(f"  {n}")
    print(f"Exercises imported: {len(exercises)}")
    print(f"Same-name groups: {sum(1 for g in by_simple_name.values() if len(g) > 1)}")
    print(f"Merge candidates written: {n_merge}")
    print(f"Graph candidate lines: {n_cand}")
    print(f"Skills written to {SKILLS}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
