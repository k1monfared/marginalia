"""Tests for the skill validator."""
from pathlib import Path

import pytest

from tools.validate_skills import (
    SkillValidationError,
    load_skill,
    validate_body,
    validate_book_matches_parent,
    validate_frontmatter,
    validate_related_references,
    validate_tree,
)

FIXTURES = Path(__file__).parent / "fixtures"


def test_load_skill_parses_valid_frontmatter():
    skill_path = (
        FIXTURES
        / "valid"
        / "skills"
        / "example"
        / "example-skill"
        / "SKILL.md"
    )
    skill = load_skill(skill_path)
    assert skill.frontmatter["name"] == "example-skill"
    assert skill.frontmatter["type"] == "atomic"
    assert skill.frontmatter["book"] == "example"


def test_load_skill_raises_on_missing_frontmatter():
    skill_path = (
        FIXTURES
        / "missing_frontmatter"
        / "skills"
        / "example"
        / "bad-skill"
        / "SKILL.md"
    )
    with pytest.raises(SkillValidationError, match="no frontmatter"):
        load_skill(skill_path)


def test_validate_frontmatter_accepts_valid():
    skill_path = (
        FIXTURES
        / "valid"
        / "skills"
        / "example"
        / "example-skill"
        / "SKILL.md"
    )
    validate_frontmatter(load_skill(skill_path))


def test_validate_frontmatter_rejects_missing_description():
    skill_path = (
        FIXTURES
        / "missing_field"
        / "skills"
        / "example"
        / "bad-skill"
        / "SKILL.md"
    )
    skill = load_skill(skill_path)
    with pytest.raises(SkillValidationError, match="missing required field 'description'"):
        validate_frontmatter(skill)


def test_validate_frontmatter_rejects_invalid_type():
    skill_path = (
        FIXTURES
        / "valid"
        / "skills"
        / "example"
        / "example-skill"
        / "SKILL.md"
    )
    skill = load_skill(skill_path)
    skill.frontmatter["type"] = "compound"
    with pytest.raises(SkillValidationError, match="type 'compound' is not one of"):
        validate_frontmatter(skill)


def test_validate_body_accepts_valid():
    skill_path = (
        FIXTURES
        / "valid"
        / "skills"
        / "example"
        / "example-skill"
        / "SKILL.md"
    )
    validate_body(load_skill(skill_path))


def test_validate_body_rejects_missing_section():
    skill_path = (
        FIXTURES
        / "missing_section"
        / "skills"
        / "example"
        / "bad-skill"
        / "SKILL.md"
    )
    skill = load_skill(skill_path)
    with pytest.raises(SkillValidationError, match="missing required body section 'Signal it landed'"):
        validate_body(skill)


def test_validate_book_matches_parent_accepts_match():
    skill_path = (
        FIXTURES
        / "valid"
        / "skills"
        / "example"
        / "example-skill"
        / "SKILL.md"
    )
    validate_book_matches_parent(load_skill(skill_path))


def test_validate_book_matches_parent_rejects_mismatch():
    skill_path = (
        FIXTURES
        / "valid"
        / "skills"
        / "example"
        / "example-skill"
        / "SKILL.md"
    )
    skill = load_skill(skill_path)
    skill.frontmatter["book"] = "wrong-book"
    with pytest.raises(SkillValidationError, match="book 'wrong-book' does not match parent directory 'example'"):
        validate_book_matches_parent(skill)


def test_validate_book_matches_parent_allows_cross_book_in_recipes():
    skill_path = (
        FIXTURES
        / "valid"
        / "skills"
        / "example"
        / "example-skill"
        / "SKILL.md"
    )
    skill = load_skill(skill_path)
    skill.path = Path("skills/cross-book/some-recipe/SKILL.md")
    skill.frontmatter["book"] = "cross-book"
    skill.frontmatter["type"] = "composed"
    validate_book_matches_parent(skill)


def test_validate_related_references_accepts_existing_targets():
    skill_path = (
        FIXTURES
        / "valid"
        / "skills"
        / "example"
        / "example-skill"
        / "SKILL.md"
    )
    skill = load_skill(skill_path)
    skill.frontmatter["related"] = [{"extends": "example-skill"}]
    validate_related_references(skill, all_skill_slugs={"example-skill"})


def test_validate_related_references_rejects_missing_target():
    skill_path = (
        FIXTURES
        / "valid"
        / "skills"
        / "example"
        / "example-skill"
        / "SKILL.md"
    )
    skill = load_skill(skill_path)
    skill.frontmatter["related"] = [{"extends": "nonexistent-skill"}]
    with pytest.raises(SkillValidationError, match="related 'extends' points to unknown skill 'nonexistent-skill'"):
        validate_related_references(skill, all_skill_slugs={"example-skill"})


def test_validate_related_references_accepts_graph_verbs():
    skill_path = (
        FIXTURES
        / "valid"
        / "skills"
        / "example"
        / "example-skill"
        / "SKILL.md"
    )
    skill = load_skill(skill_path)
    skill.frontmatter["related"] = [
        {"requires": "warm-up-skill"},
        {"variant-of": "ancestor-skill"},
        {"mirrors": ["other-book-skill", "third-skill"]},
    ]
    validate_related_references(
        skill,
        all_skill_slugs={"example-skill", "warm-up-skill", "ancestor-skill",
                         "other-book-skill", "third-skill"},
    )


VALID_BODY = "\n".join(
    f"## {section}" for section in (
        "When to reach for this",
        "The move",
        "Signal it landed",
        "Probe before & after",
        "Failure mode this prevents",
        "Source",
        "Related skills",
    )
)


def make_skill(tmp_path, book, name, related=None):
    d = tmp_path / "skills" / book / name
    d.mkdir(parents=True, exist_ok=True)
    fm = {
        "name": name,
        "description": f"{name} description",
        "type": "atomic",
        "book": book,
        "sources": [{"chapter": "Ch 1"}],
        "tags": [],
    }
    if related:
        fm["related"] = related
    import yaml
    text = "---\n" + yaml.safe_dump(fm, sort_keys=False) + "---\n\n" + VALID_BODY + "\n"
    (d / "SKILL.md").write_text(text)
    return d


def test_validate_tree_rejects_duplicate_names(tmp_path):
    make_skill(tmp_path, "example", "same-skill")
    make_skill(tmp_path, "other", "same-skill")
    errors = validate_tree(tmp_path / "skills")
    assert any("duplicate skill name 'same-skill'" in e for e in errors)


def test_validate_tree_detects_requires_cycle(tmp_path):
    make_skill(tmp_path, "example", "skill-a",
               related=[{"requires": "skill-b"}])
    make_skill(tmp_path, "example", "skill-b",
               related=[{"requires": "skill-c"}])
    make_skill(tmp_path, "example", "skill-c",
               related=[{"requires": "skill-a"}])
    errors = validate_tree(tmp_path / "skills")
    assert any("'requires' cycle detected" in e for e in errors)
    assert any("skill-a -> skill-b -> skill-c -> skill-a" in e for e in errors)


def test_validate_tree_accepts_acyclic_requires(tmp_path):
    make_skill(tmp_path, "example", "skill-a",
               related=[{"requires": "skill-b"}, {"variant-of": "skill-c"}])
    make_skill(tmp_path, "example", "skill-b",
               related=[{"requires": "skill-c"}])
    make_skill(tmp_path, "example", "skill-c")
    errors = validate_tree(tmp_path / "skills")
    assert errors == []


def test_validate_tree_returns_zero_for_empty_root(tmp_path):
    (tmp_path / "skills").mkdir()
    errors = validate_tree(tmp_path / "skills")
    assert errors == []


def test_validate_tree_reports_errors_per_file(tmp_path):
    skill_dir = tmp_path / "skills" / "example" / "bad-skill"
    skill_dir.mkdir(parents=True)
    (skill_dir / "SKILL.md").write_text("# Bad\n\nNo frontmatter.\n")
    errors = validate_tree(tmp_path / "skills")
    assert len(errors) == 1
    assert "no frontmatter" in errors[0]
