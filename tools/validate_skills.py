"""Validator for SKILL.md files in the Marginalia library."""
from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from pathlib import Path

import yaml


class SkillValidationError(Exception):
    """Raised when a SKILL.md file fails validation."""


@dataclass
class Skill:
    path: Path
    frontmatter: dict
    body: str


def load_skill(path: Path) -> Skill:
    """Parse a SKILL.md file into frontmatter + body. Raises on malformed input."""
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise SkillValidationError(f"{path}: no frontmatter (file does not start with '---')")
    rest = text[4:]
    end_marker = rest.find("\n---\n")
    if end_marker == -1:
        raise SkillValidationError(f"{path}: no frontmatter terminator (missing closing '---')")
    fm_text = rest[:end_marker]
    body = rest[end_marker + 5 :]
    try:
        frontmatter = yaml.safe_load(fm_text) or {}
    except yaml.YAMLError as exc:
        raise SkillValidationError(f"{path}: frontmatter YAML invalid: {exc}") from exc
    if not isinstance(frontmatter, dict):
        raise SkillValidationError(f"{path}: frontmatter is not a mapping")
    return Skill(path=path, frontmatter=frontmatter, body=body)


REQUIRED_FRONTMATTER_FIELDS = ("name", "description", "type", "book", "sources", "tags")
VALID_TYPES = ("atomic", "composed")


def validate_frontmatter(skill: Skill) -> None:
    """Validate required frontmatter fields are present and have valid values."""
    fm = skill.frontmatter
    for field in REQUIRED_FRONTMATTER_FIELDS:
        if field not in fm:
            raise SkillValidationError(
                f"{skill.path}: missing required field '{field}' in frontmatter"
            )
    if fm["type"] not in VALID_TYPES:
        raise SkillValidationError(
            f"{skill.path}: type '{fm['type']}' is not one of {VALID_TYPES}"
        )
    if not isinstance(fm["sources"], list):
        raise SkillValidationError(
            f"{skill.path}: 'sources' must be a list, got {type(fm['sources']).__name__}"
        )
    if not isinstance(fm["tags"], list):
        raise SkillValidationError(
            f"{skill.path}: 'tags' must be a list, got {type(fm['tags']).__name__}"
        )


REQUIRED_BODY_SECTIONS = (
    "When to reach for this",
    "The move",
    "Signal it landed",
    "Probe before & after",
    "Failure mode this prevents",
    "Source",
    "Related skills",
)


def validate_body(skill: Skill) -> None:
    """Validate the SKILL.md body has all required H2 sections."""
    headings = set(re.findall(r"^##\s+(.+?)\s*$", skill.body, flags=re.MULTILINE))
    for section in REQUIRED_BODY_SECTIONS:
        if section not in headings:
            raise SkillValidationError(
                f"{skill.path}: missing required body section '{section}'"
            )


def validate_book_matches_parent(skill: Skill) -> None:
    """Frontmatter 'book' must match the directory under skills/.

    For skills under skills/<book>/<slug>/SKILL.md, book == <book>.
    For skills under skills/<book>/recipes/<slug>/SKILL.md, book == <book>.
    For skills under skills/cross-book/<slug>/SKILL.md, book == 'cross-book'.
    """
    parts = skill.path.parts
    try:
        skills_idx = parts.index("skills")
    except ValueError as exc:
        raise SkillValidationError(
            f"{skill.path}: not under a 'skills/' directory"
        ) from exc
    if skills_idx + 1 >= len(parts):
        raise SkillValidationError(f"{skill.path}: cannot determine book from path")
    parent_book = parts[skills_idx + 1]
    declared_book = skill.frontmatter["book"]
    if declared_book != parent_book:
        raise SkillValidationError(
            f"{skill.path}: book '{declared_book}' does not match parent directory '{parent_book}'"
        )


RELATED_VERBS = ("extends", "refines", "contrasts", "composed-of",
                 "requires", "variant-of", "mirrors")


def validate_related_references(skill: Skill, all_skill_slugs: set[str]) -> None:
    """Every slug referenced in related: must exist in the library."""
    related = skill.frontmatter.get("related", [])
    if not related:
        return
    if not isinstance(related, list):
        raise SkillValidationError(
            f"{skill.path}: 'related' must be a list, got {type(related).__name__}"
        )
    for entry in related:
        if not isinstance(entry, dict):
            raise SkillValidationError(
                f"{skill.path}: each 'related' entry must be a mapping"
            )
        for verb, target in entry.items():
            if verb not in RELATED_VERBS:
                raise SkillValidationError(
                    f"{skill.path}: related verb '{verb}' is not one of {RELATED_VERBS}"
                )
            targets = target if isinstance(target, list) else [target]
            for slug in targets:
                if slug not in all_skill_slugs:
                    raise SkillValidationError(
                        f"{skill.path}: related '{verb}' points to unknown skill '{slug}'"
                    )


def validate_tree(skills_root: Path) -> list[str]:
    """Validate every SKILL.md under skills_root. Return list of error messages."""
    errors: list[str] = []
    skill_files = sorted(skills_root.rglob("SKILL.md"))

    loaded: list[Skill] = []
    all_slugs: set[str] = set()
    slug_owner: dict[str, Path] = {}
    for skill_path in skill_files:
        try:
            skill = load_skill(skill_path)
        except SkillValidationError as exc:
            errors.append(str(exc))
            continue
        loaded.append(skill)
        name = skill.frontmatter.get("name")
        if isinstance(name, str):
            if name in all_slugs:
                first = slug_owner[name]
                errors.append(
                    f"{skill_path}: duplicate skill name '{name}' "
                    f"(already used by {first})"
                )
            else:
                all_slugs.add(name)
                slug_owner[name] = skill_path

    for skill in loaded:
        for check in (validate_frontmatter, validate_body, validate_book_matches_parent):
            try:
                check(skill)
            except SkillValidationError as exc:
                errors.append(str(exc))
        try:
            validate_related_references(skill, all_slugs)
        except SkillValidationError as exc:
            errors.append(str(exc))

    errors.extend(validate_requires_acyclic(loaded))
    return errors


def validate_requires_acyclic(loaded: list[Skill]) -> list[str]:
    """The union of 'requires' edges across the library must form a DAG."""
    requires: dict[str, list[tuple[str, Path]]] = {}
    for skill in loaded:
        name = skill.frontmatter.get("name")
        if not isinstance(name, str):
            continue
        for entry in skill.frontmatter.get("related", []) or []:
            if not isinstance(entry, dict):
                continue
            targets = entry.get("requires", [])
            targets = targets if isinstance(targets, list) else [targets]
            for slug in targets:
                requires.setdefault(name, []).append((slug, skill.path))

    errors: list[str] = []
    WHITE, GRAY, BLACK = 0, 1, 2
    color: dict[str, int] = {}
    stack: list[tuple[str, list[tuple[str, Path]], int]] = []

    def visit(start: str) -> None:
        color[start] = GRAY
        stack.append((start, list(requires.get(start, [])), 0))
        while stack:
            node, edges, idx = stack[-1]
            if idx >= len(edges):
                color[node] = BLACK
                stack.pop()
                continue
            stack[-1] = (node, edges, idx + 1)
            nxt, src = edges[idx]
            c = color.get(nxt, WHITE)
            if c == GRAY:
                path = [n for n, _, _ in stack]
                cycle = (path[path.index(nxt):] if nxt in path else path) + [nxt]
                errors.append(
                    f"{src}: 'requires' cycle detected: {' -> '.join(cycle)}"
                )
            elif c == WHITE:
                color[nxt] = GRAY
                stack.append((nxt, list(requires.get(nxt, [])), 0))

    for node in sorted(requires):
        if color.get(node, WHITE) == WHITE:
            visit(node)
    return errors


def main() -> int:
    project_root = Path(__file__).resolve().parent.parent
    skills_root = project_root / "skills"
    if not skills_root.exists():
        print(f"No skills/ directory at {skills_root}", file=sys.stderr)
        return 1
    errors = validate_tree(skills_root)
    if errors:
        for err in errors:
            print(err, file=sys.stderr)
        print(f"\n{len(errors)} error(s).", file=sys.stderr)
        return 1
    skill_count = sum(1 for _ in skills_root.rglob("SKILL.md"))
    print(f"OK — {skill_count} SKILL.md file(s) validated.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
