"""The project index: the CLAUDE.md tables that say where projects and reports live.

One place reads and parses it. Each table fails on its own, so a broken report table never hides the projects.
"""
import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

HOLDING_FOLDERS = {"to build"}
PROJECTS_HEADING = "Where things are"
REPORTS_HEADING = "Where each routine leaves its report"


class _Unusable(Exception):
    """A table that is missing or empty. Never leaves this module."""


class ProjectFolders(list):
    """The project folders the index lists. When there are none, problem says why in plain words."""

    def __init__(self, folders=(), problem=None):
        super().__init__(folders)
        self.problem = problem


@dataclass(frozen=True)
class Index:
    projects: list
    reports: list
    projects_problem: str | None = None
    reports_problem: str | None = None
    file_problem: str | None = None

    def problems(self):
        """The reasons to show on the page: the file one alone, or one per table that failed."""
        if self.file_problem:
            return [self.file_problem]
        return [problem for problem in (self.projects_problem, self.reports_problem) if problem]

    def find_project(self, wanted_id):
        """(label, folder) for the project with this id, or None."""
        return next(((label, path) for label, path in self.projects if project_id(label, path) == wanted_id), None)

    def project_folders(self):
        return ProjectFolders([path for _, path in self.projects], self.projects_problem)


def project_id(label, path):
    return hashlib.sha256(f"{label}\0{path}".encode("utf-8")).hexdigest()[:12]


def read(index_dir):
    """The index in index_dir/CLAUDE.md. Never raises: a file that cannot be read is a problem on the result."""
    path = Path(index_dir) / "CLAUDE.md"
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as error:
        problem = f"{path} could not be read: {error}"
        return Index([], [], problem, problem, problem)
    return parse(text)


def parse(text):
    projects, projects_problem = _tried(_projects, text)
    reports, reports_problem = _tried(_reports, text)
    return Index(projects, reports, projects_problem, reports_problem)


def _tried(parser, text):
    try:
        return parser(text), None
    except _Unusable as error:
        return [], str(error)


def _section_lines(text, heading):
    """The lines under '## heading' up to the next '## ' heading, or None if the heading is absent."""
    lines = text.splitlines()
    start = next((i for i, line in enumerate(lines) if line.strip() == f"## {heading}"), None)
    if start is None:
        return None
    body = []
    for line in lines[start + 1:]:
        if line.startswith("## "):
            break
        body.append(line)
    return body


def _table_rows(lines):
    """Cell lists for each data row of the markdown table in lines, without its header row."""
    rows = []
    for line in lines:
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells):
            continue
        rows.append(cells)
    return rows[1:]


def _first_path(cell):
    found = re.search(r"`([^`]+)`", cell)
    return Path(found.group(1)) if found else None


def _projects(text):
    lines = _section_lines(text, PROJECTS_HEADING)
    if lines is None:
        raise _Unusable(f"the index has no '{PROJECTS_HEADING}' heading")
    projects = []
    for cells in _table_rows(lines):
        path = _first_path(cells[-1])
        if path is None or path.name.lower() in HOLDING_FOLDERS or path.is_file():
            continue
        projects.append((cells[0], path))
    if not projects:
        raise _Unusable(f"the '{PROJECTS_HEADING}' table has no project rows")
    return projects


def _reports(text):
    lines = _section_lines(text, REPORTS_HEADING)
    if lines is None:
        raise _Unusable(f"the index has no '{REPORTS_HEADING}' heading")
    reports = []
    for cells in _table_rows(lines):
        path = _first_path(cells[-1])
        if path is None:
            continue
        if "YYYY-MM-DD" in path.name:
            reports.append((cells[0], path.parent, False, path.name.replace("YYYY-MM-DD", "*")))
        else:
            reports.append((cells[0], path, True, None))
    if not reports:
        raise _Unusable("the report table has no rows")
    return reports
