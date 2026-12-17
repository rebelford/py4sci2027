from pathlib import Path
import re
import json

# --------------------------------------------------
# Paths
# --------------------------------------------------
BOOK_ROOT = Path.cwd()
CONTENT = BOOK_ROOT / "content"
TOC = BOOK_ROOT / "_toc.yml"

# --------------------------------------------------
# Helpers
# --------------------------------------------------
def numeric_key(name: str):
    """
    Extract numeric components for safe hierarchical sorting.
    Examples:
      10_0_Intro.ipynb -> (10, 0)
      2_3_test.md     -> (2, 3)
    """
    nums = re.findall(r"\d+", name)
    return tuple(int(n) for n in nums) if nums else (9999,)


def collect_chapter(dir_path: Path):
    """
    Given a directory with README.md, return:
      - chapter file
      - list of section files
    """
    readme = dir_path / "README.md"
    if not readme.exists():
        return None

    sections = []
    for f in sorted(dir_path.iterdir(), key=lambda p: numeric_key(p.name)):
        if (
            f.is_file()
            and f.suffix in (".md", ".ipynb")
            and f.name != "README.md"
            and not f.name.startswith(".")
            and not f.name.startswith("wip_")
        ):
            sections.append(f.relative_to(BOOK_ROOT).with_suffix(""))

    return {
        "chapter": readme.relative_to(BOOK_ROOT).with_suffix(""),
        "sections": sections,
    }


def collect_part(base_dir: Path):
    """
    Collect chapters for a top-level directory
    (modules, appendices, or assignments).
    """
    chapters = []
    for d in sorted(base_dir.iterdir(), key=lambda p: numeric_key(p.name)):
        if d.is_dir() and not d.name.startswith((".", "wip_")):
            ch = collect_chapter(d)
            if ch:
                chapters.append(ch)
    return chapters


# --------------------------------------------------
# Build navigation
# --------------------------------------------------
# Each top-level directory has a clickable README landing page.
# Its subdirectories are the module, appendix, or assignment sets.
COURSE_SECTIONS = (
    ("modules", "Core Modules"),
    ("appendices", "Appendices"),
    ("assignments", "Assignments"),
)

lines = [
    "format: jb-book",
    "root: content/intro",
    "",
    "chapters:",
]


def yaml_path(path: Path):
    """Quote paths safely for YAML, including paths containing spaces."""
    return json.dumps(path.as_posix())


for directory, title in COURSE_SECTIONS:
    base_dir = CONTENT / directory
    if not base_dir.is_dir():
        continue

    landing_page = base_dir / "README.md"
    if not landing_page.is_file():
        raise SystemExit(
            f"Missing landing page: {landing_page.relative_to(BOOK_ROOT)}. "
            "Create it before regenerating the TOC. "
            "The existing _toc.yml has not been changed."
        )

    lines.append(f"  - file: {yaml_path(landing_page.relative_to(BOOK_ROOT).with_suffix(''))}")
    lines.append(f"    title: {title}")

    chapters = collect_part(base_dir)
    if chapters:
        lines.append("    sections:")
        for ch in chapters:
            lines.append(f"      - file: {yaml_path(ch['chapter'])}")
            if ch["sections"]:
                lines.append("        sections:")
                for sec in ch["sections"]:
                    lines.append(f"          - file: {yaml_path(sec)}")
    lines.append("")

if not any((CONTENT / directory).is_dir() for directory, _ in COURSE_SECTIONS):
    raise SystemExit("No course directories found. Run from the book root.")

# Write only after validating the landing pages.
TOC.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("✅ _toc.yml regenerated from directory structure.")
