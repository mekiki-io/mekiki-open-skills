from pathlib import Path

import pytest
from hamcrest import assert_that, equal_to

from catalog.strict_category import StrictCategory
from tests.fakes import FakeCategory


def test_gives_document_of_origin_when_keys_are_unique(tmp_path: Path) -> None:
    path = tmp_path / "go.yaml"
    path.write_text(
        "name: Go\nskills:\n  goroutines:\n    name: Goroutines\n", encoding="utf-8"
    )
    assert_that(
        StrictCategory(FakeCategory("go", {"🦫": ["chan"]}), path).document(),
        equal_to({"🦫": ["chan"]}),
        "document must come from the origin category",
    )


def test_gives_id_of_origin(tmp_path: Path) -> None:
    assert_that(
        StrictCategory(FakeCategory("c-sharp", {}), tmp_path / "other.yaml").id(),
        equal_to("c-sharp"),
        "id must come from the origin category",
    )


def test_refuses_duplicate_skill_key(tmp_path: Path) -> None:
    path = tmp_path / "rust.yaml"
    path.write_text(
        "skills:\n  borrow:\n    name: A\n  borrow:\n    name: B\n", encoding="utf-8"
    )
    with pytest.raises(Exception, match=r"rust\.yaml: duplicate key 'borrow'"):
        StrictCategory(FakeCategory("rust", {}), path).document()


def test_refuses_duplicate_key_nested_in_list(tmp_path: Path) -> None:
    path = tmp_path / "zig.yaml"
    path.write_text("aliases:\n  - {x: 1, x: 2}\n", encoding="utf-8")
    with pytest.raises(Exception, match="duplicate key 'x'"):
        StrictCategory(FakeCategory("zig", {}), path).document()


def test_refuses_key_that_yaml_reads_as_boolean(tmp_path: Path) -> None:
    path = tmp_path / "elixir.yaml"
    path.write_text("skills:\n  on:\n    name: On\n", encoding="utf-8")
    with pytest.raises(
        Exception, match=r"elixir\.yaml: line 2: key 'on' is not a string"
    ):
        StrictCategory(FakeCategory("elixir", {}), path).document()


def test_refuses_broken_yaml_naming_the_file(tmp_path: Path) -> None:
    path = tmp_path / "kotlin.yaml"
    path.write_text("skills: {coroutines\n", encoding="utf-8")
    with pytest.raises(Exception, match=r"kotlin\.yaml"):
        StrictCategory(FakeCategory("kotlin", {}), path).document()


# TODO: Bug: file that is not UTF-8 gives error without file name, see https://github.com/mekiki-io/mekiki-open-skills/pull/43
@pytest.mark.skip(
    reason="Bug: file that is not UTF-8 gives error without file name, see https://github.com/mekiki-io/mekiki-open-skills/pull/43"
)
def test_refuses_file_that_is_not_utf8_naming_the_file(tmp_path: Path) -> None:
    path = tmp_path / "haskell.yaml"
    path.write_bytes(b"name: Monade\xe9\xff\n")
    with pytest.raises(Exception, match=r"haskell\.yaml"):
        StrictCategory(FakeCategory("haskell", {}), path).document()


def test_refuses_alias_that_contains_itself_naming_the_file(tmp_path: Path) -> None:
    path = tmp_path / "scala.yaml"
    path.write_text(
        "skills:\n  implicits:\n    aliases: &given [Ouroboros, *given]\n",
        encoding="utf-8",
    )
    with pytest.raises(Exception, match=r"scala\.yaml"):
        StrictCategory(FakeCategory("scala", {}), path).document()


def test_reports_the_anchor_line_for_an_indirect_cycle(tmp_path: Path) -> None:
    path = tmp_path / "lua.yaml"
    path.write_text(
        "skills:\n  tables: &table\n    aliases: [*table]\n", encoding="utf-8"
    )
    with pytest.raises(Exception, match=r"lua\.yaml: line 2: alias refers to itself"):
        StrictCategory(FakeCategory("lua", {}), path).document()


def test_accepts_an_alias_shared_by_sibling_skills(tmp_path: Path) -> None:
    path = tmp_path / "julia.yaml"
    path.write_text(
        "skills:\n  matrix: &shared {name: Matrix}\n  array: *shared\n",
        encoding="utf-8",
    )
    assert_that(
        StrictCategory(FakeCategory("julia", {"name": "Julia"}), path).document(),
        equal_to({"name": "Julia"}),
        "a shared alias must leave the origin document available",
    )
