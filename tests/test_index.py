import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import index
from test_build_dashboard import make_index, make_index_dir


def test_a_readable_index_gives_projects_and_reports_and_no_problems(tmp_path):
    text = make_index([("Atlas", tmp_path / "atlas")], [("Weekly", tmp_path / "reports" / "YYYY-MM-DD.md")])

    found = index.parse(text)

    assert found.projects == [("Atlas", tmp_path / "atlas")]
    assert found.reports == [("Weekly", tmp_path / "reports", False, "*.md")]
    assert found.problems() == []
    assert found.projects_problem is None and found.reports_problem is None


def test_holding_folders_and_plain_files_are_not_projects(tmp_path):
    real = tmp_path / "real"
    real.mkdir()
    holding = tmp_path / "To Build"
    holding.mkdir()
    notes = tmp_path / "notes.txt"
    notes.write_text("x", encoding="utf-8")

    found = index.parse(make_index([("Real", real), ("Ideas", holding), ("Inbox", notes)]))

    assert [label for label, _ in found.projects] == ["Real"]


def test_report_paths_become_a_folder_or_a_fixed_file(tmp_path):
    found = index.parse(make_index([("A", tmp_path)], [("Dated", tmp_path / "reports" / "YYYY-MM-DD.md"), ("Fixed", tmp_path / "Business" / "Updates.md")]))

    assert found.reports[0] == ("Dated", tmp_path / "reports", False, "*.md")
    assert found.reports[1] == ("Fixed", tmp_path / "Business" / "Updates.md", True, None)


def test_a_missing_projects_heading_says_so_and_leaves_the_reports_usable(tmp_path):
    text = "# Index\n\n## Where each routine leaves its report\n\n| Routine | When | Report |\n|---|---|---|\n| Weekly | Mondays | `" + str(tmp_path / "r.md") + "` |\n"

    found = index.parse(text)

    assert found.projects == []
    assert "no 'Where things are' heading" in found.projects_problem
    assert [label for label, *_ in found.reports] == ["Weekly"]
    assert found.reports_problem is None
    assert found.problems() == [found.projects_problem]


def test_empty_tables_are_a_problem_not_a_blank_section():
    found = index.parse(make_index([], []))

    assert "has no project rows" in found.projects_problem
    assert "report table has no rows" in found.reports_problem
    assert found.problems() == [found.projects_problem, found.reports_problem]


def test_an_index_with_no_headings_reports_both_sections():
    found = index.parse("# Index\n\nNothing useful.\n")

    assert found.projects == [] and found.reports == []
    assert len(found.problems()) == 2


def test_reading_a_folder_with_a_byte_order_mark_still_works(tmp_path):
    (tmp_path / "CLAUDE.md").write_bytes(b"\xef\xbb\xbf" + make_index([("Atlas", tmp_path)]).encode("utf-8"))

    assert [label for label, _ in index.read(tmp_path).projects] == ["Atlas"]


def test_a_file_that_is_not_utf8_or_is_missing_gives_one_message_and_never_raises(tmp_path):
    (tmp_path / "CLAUDE.md").write_bytes(b"## Where things are\n\xff\xfe\n")
    missing = tmp_path / "nothing-here"
    missing.mkdir()

    for folder in (tmp_path, missing):
        found = index.read(folder)

        assert found.projects == [] and found.reports == []
        assert len(found.problems()) == 1 and "could not be read" in found.problems()[0]
        assert found.projects_problem == found.problems()[0]


def test_find_project_matches_by_id_and_nothing_else(tmp_path):
    atlas = tmp_path / "atlas"
    atlas.mkdir()
    found = index.read(make_index_dir(tmp_path, [("Atlas", atlas)]))

    assert found.find_project(index.project_id("Atlas", atlas)) == ("Atlas", atlas)
    assert found.find_project(index.project_id("Atlas", tmp_path)) is None
    assert found.find_project("") is None


def test_project_folders_is_a_list_that_says_why_it_is_empty(tmp_path):
    atlas = tmp_path / "atlas"
    atlas.mkdir()

    good = index.parse(make_index([("Atlas", atlas)])).project_folders()
    bad = index.parse("# nothing\n").project_folders()

    assert list(good) == [atlas] and good.problem is None
    assert list(bad) == [] and "no 'Where things are' heading" in bad.problem


def test_the_project_id_depends_on_the_label_and_the_path(tmp_path):
    assert index.project_id("A", tmp_path) == index.project_id("A", tmp_path)
    assert index.project_id("A", tmp_path) != index.project_id("B", tmp_path)
    assert index.project_id("A", tmp_path) != index.project_id("A", tmp_path / "x")
    assert len(index.project_id("A", tmp_path)) == 12
