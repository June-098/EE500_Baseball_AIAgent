#!/usr/bin/env python3
"""Chunk the baseball knowledge Markdown files for RAG.

Reads every ``*.md`` file in ``RAG Resources/`` and writes ``chunks.json`` with
three linked lists:

* ``documents``: one record per source file (title, language, frontmatter,
  video references, warnings about the file).
* ``parents``: one record per heading section (H1/H2). The full section text is
  stored so a retriever can hand the whole section to the LLM after a child
  matches.
* ``children``: focused passages inside a parent, sized for embedding
  (~150-350 words). A drill (its setup, steps, equipment and safety lines) is
  kept in one child unless it is longer than ``DRILL_MAX_WORDS``.

Every child has a stable ID, its parent ID, its heading path and the 1-based,
inclusive line range it came from. Metadata the source does not state is
stored as ``null`` and named in ``missing_metadata``; nothing is guessed.

Usage::

    python src/RAG_chunk.py
    python src/RAG_chunk.py --input "RAG Resources" --output chunks.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_INPUT = PROJECT_ROOT / "RAG Resources"
DEFAULT_OUTPUT = PROJECT_ROOT / "chunks.json"

SCHEMA_VERSION = "1.0"
TARGET_MIN_WORDS = 150
TARGET_MAX_WORDS = 350
DRILL_MAX_WORDS = 800

# Fields listed in a child's ``missing_metadata`` when neither the passage nor
# the document states them.
TRACKED_FIELDS = (
    "players",
    "source_title",
    "source_name",
    "urls",
    "timestamps",
    "level",
    "equipment",
)

LANGUAGE_HEADINGS = {"english": "English", "korean": "Korean", "한국어": "Korean", "영어": "English"}

# --------------------------------------------------------------------------
# Player registry
# --------------------------------------------------------------------------
# Canonical name -> aliases. Every name and alias is matched case-sensitively
# as a whole word. Add nicknames, spellings or Korean names here.
PLAYERS: dict[str, list[str]] = {
    # Subjects of a "<type> Hitter - <name>.md" file
    "Aaron Judge": ["Judge"],
    "Cody Bellinger": ["Bellinger"],
    "Corey Seager": ["Seager"],
    "Elly De La Cruz": ["De La Cruz", "Elly"],
    "Giancarlo Stanton": ["Stanton"],
    "Gunnar Henderson": ["Gunner Henderson"],
    "Jung-Hoo Lee": ["Lee Jung-hoo", "Jung Hoo Lee", "Grandson of the Wind"],
    "Kyle Schwarber": ["Schwarber"],
    "Luis Arraez": ["Arraez"],
    "Masataka Yoshida": ["Yoshida"],
    "Max Muncy": ["Muncy"],
    "Mike Trout": ["Trout", "Millville Meteor"],
    "Pete Crow-Armstrong": ["PCA", "Crow-Armstrong"],
    "Ronald Acuña Jr.": [
        "Ronald Acuña Jr", "Ronald Acuna Jr", "Ronald Acuna Junior",
        "Ronald Acuña", "Ronald Acuna", "Acuña", "Acuna", "El Abusador",
    ],
    "Seiya Suzuki": [],
    "Shohei Ohtani": ["Ohtani", "Shotime"],
    # Mentioned in passing
    "Alex Bregman": ["Bregman"],
    "Alex Rodriguez": [],
    "Alfonso Soriano": [],
    "Anthony Rizzo": ["Rizzo"],
    "Babe Ruth": [],
    "Barry Bonds": [],
    "Bobby Witt Jr.": ["Bobby Witt Jr", "Witt Jr."],
    "Bryce Harper": ["Harper"],
    "Christian Walker": ["Walker"],
    "Corbin Carroll": [],
    "David Ortiz": ["Ortiz", "Big Papi"],
    "Eric Thames": [],
    "Freddie Freeman": ["Freeman"],
    "Gabriel Moreno": [],
    "Hank Aaron": [],
    "Hideki Matsui": [],
    "Ichiro Suzuki": ["Ichiro"],
    "Jackson Holliday": [],
    "Joey Votto": [],
    "Jose Canseco": [],
    "Jose Ramirez": [],
    "Juan Soto": ["Soto"],
    "Ketel Marte": [],
    "Kevin Kiermaier": [],
    "Lou Gehrig": ["Gehrig"],
    "Manny Ramirez": ["Manny"],
    "Matt McLain": [],
    "Mickey Mantle": [],
    "Nathan Eovaldi": ["Eovaldi"],
    "Nelson Cruz": [],
    "Pete Alonso": [],
    "Pete Rose": [],
    "Rickey Henderson": [],
    "Rogers Hornsby": [],
    "Shota Imanaga": [],
    "Ted Williams": [],
    "Tony Gwynn": [],
    "Willy Adames": ["Adames"],
    "Yang Joon-hyuk": [],
    "Yordan Alvarez": ["Alvarez"],
    "Yoshinobu Yamamoto": [],
}

# Short aliases that would be ambiguous across the corpus (two Hendersons, two
# Suzukis, ...). They are matched only inside that player's own file.
SUBJECT_ONLY_ALIASES: dict[str, list[str]] = {
    "Gunnar Henderson": ["Henderson", "Gunnar", "Gunner"],
    "Seiya Suzuki": ["Suzuki", "Seiya"],
    "Jung-Hoo Lee": ["Lee", "Jung-Hoo"],
}

# --------------------------------------------------------------------------
# Equipment, safety and source patterns
# --------------------------------------------------------------------------
EQUIPMENT_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("batting tee", re.compile(r"\b(?:batting\s+)?tees?\b", re.I)),
    ("hitting net", re.compile(r"\b(?:hitting\s+)?nets?\b", re.I)),
    ("PVC pipe", re.compile(r"\bPVC\b|\bpipe\b", re.I)),
    ("tennis ball", re.compile(r"\btennis\s+balls?\b", re.I)),
    ("basketball", re.compile(r"\bbasketball\b", re.I)),
    ("BOSU ball", re.compile(r"\bbosu\b", re.I)),
    ("soft training ball", re.compile(r"\bsoft\s+training\s+ball", re.I)),
    ("mirror", re.compile(r"\bmirror\b", re.I)),
    ("baseball", re.compile(r"\bhold(?:ing)?\s+a\s+baseball\b", re.I)),
]
# "bat" is in nearly every passage, so it only counts as equipment inside a
# drill, and not when the text says to work *without* one.
BAT_PATTERN = re.compile(
    r"(?<!without )(?<!without using )\b(?:a|the|regular|your)\s+bat\b|\bdrop-bat\b", re.I
)
SAFETY_PATTERN = re.compile(
    r"\bsafe(?:ly|ty)?\b|\barea is clear\b|\bclear (?:the|of)\b|\bdo not use regulation\b"
    r"|\bonly lightweight\b|\binjur",
    re.I,
)

URL_RE = re.compile(r"https?://[^\s)<>\]\"']+")
TIME_RE = re.compile(r"(?<![\d:.])(\d{1,2}):([0-5]\d)(?![\d:])")
INLINE_SOURCE_RE = re.compile(r"\bSource\s*:\s*(?P<name>[^.\n*\"]+)", re.I)
# A line that *starts* with "Source:" credits the whole document, e.g.
#   *Source: "Video title," Channel. Transcript at ...*
DOC_SOURCE_RE = re.compile(
    r'^[*_\s]*Source\s*:\s*(?:"(?P<title>[^"]+?)[,.]?"\s*,?\s*)?(?P<name>[^.*\n]+)', re.I
)
SOURCE_NAMES = {"gradumgswing": "Gradum G-Swing"}

# --------------------------------------------------------------------------
# Markdown structure
# --------------------------------------------------------------------------
NOISE_LINE = re.compile(r"^\s*([-*_])\1*\s*$")  # "---", "***", a stray "*"
WORD_RE = re.compile(r"[^\W_]+(?:['’.\-][^\W_]+)*")
HEADING_RE = re.compile(r"^([^\s#])?(#{1,6})\s+(.*?)\s*#*\s*$")
FENCE_RE = re.compile(r"^\s*(```|~~~)")
TODO_RE = re.compile(r"\bTODO\b")

DRILL_RE = re.compile(r"\bdrills?\b|\bprogression\b", re.I)
DRILL_CONTAINER_RE = re.compile(r"\bdrills\b|\bdrill progression\b", re.I)
GENERIC_DRILL_PART_RE = re.compile(r"^(?:purpose|goal|benefits?|pros|cons|importance)\b", re.I)


@dataclass
class Config:
    min_words: int = TARGET_MIN_WORDS
    max_words: int = TARGET_MAX_WORDS
    drill_max: int = DRILL_MAX_WORDS


@dataclass
class Heading:
    line: int
    level: int
    text: str
    language: str | None = None  # set for "# English"-style markers


@dataclass
class Doc:
    path: Path
    lines: list[str]
    frontmatter: dict
    body_start: int
    headings: list[Heading]
    warnings: list[str]
    heading_paths: dict[int, list[str]] = field(default_factory=dict)
    containers: set[str] = field(default_factory=set)


@dataclass
class ParentSection:
    heading: str | None
    level: int
    start: int
    end: int
    path: list[str]
    language: str | None


@dataclass
class Node:
    heading: str | None
    level: int
    start: int
    end: int
    path: list[str]
    children: list["Node"] = field(default_factory=list)


@dataclass
class Unit:
    """A run of lines that packing treats as one piece."""

    start: int
    end: int
    atomic: bool  # a drill piece: only merged with small or same-drill pieces
    drill: bool
    paths: list[list[str]]


# --------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------
def is_noise(line: str) -> bool:
    return bool(NOISE_LINE.match(line))


def is_blank(line: str) -> bool:
    return not line.strip() or is_noise(line)


def count_words(doc: Doc, start: int, end: int) -> int:
    return sum(
        len(WORD_RE.findall(doc.lines[n - 1]))
        for n in range(start, end + 1)
        if not is_noise(doc.lines[n - 1])
    )


def trim(doc: Doc, start: int, end: int) -> tuple[int, int]:
    while start < end and is_blank(doc.lines[start - 1]):
        start += 1
    while end > start and is_blank(doc.lines[end - 1]):
        end -= 1
    return start, end


def clean_text(doc: Doc, start: int, end: int) -> str:
    out: list[str] = []
    for n in range(start, end + 1):
        line = doc.lines[n - 1].rstrip()
        if is_noise(line):
            line = ""
        if not line.strip():
            if out and out[-1] != "":
                out.append("")
            continue
        out.append(line)
    while out and out[-1] == "":
        out.pop()
    return "\n".join(out)


def slugify(text: str, limit: int = 48) -> str:
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")
    if len(slug) > limit:
        slug = slug[:limit].rsplit("-", 1)[0]
    return slug or "section"


def name_key(text: str) -> str:
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", ascii_text.lower())


def unique(items):
    seen, out = set(), []
    for item in items:
        key = json.dumps(item, sort_keys=True) if isinstance(item, dict) else item
        if key not in seen:
            seen.add(key)
            out.append(item)
    return out


def common_prefix(paths: list[list[str]]) -> list[str]:
    prefix = list(paths[0])
    for path in paths[1:]:
        i = 0
        while i < min(len(prefix), len(path)) and prefix[i] == path[i]:
            i += 1
        prefix = prefix[:i]
    return prefix


def normalize_source_name(name: str) -> str:
    cleaned = name.strip(" .,:;*_")
    return SOURCE_NAMES.get(name_key(cleaned), cleaned)


def as_list(value) -> list[str] | None:
    if value is None:
        return None
    if isinstance(value, list):
        return [str(v) for v in value if str(v).strip()] or None
    parts = [p.strip() for p in str(value).split(",")]
    return [p for p in parts if p] or None


# --------------------------------------------------------------------------
# Reading a file
# --------------------------------------------------------------------------
def unquote(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def parse_simple_yaml(block: list[str], warnings: list[str]) -> dict:
    """Enough YAML for Obsidian frontmatter: scalars, block lists, [a, b] lists."""
    data: dict = {}
    key = None
    for raw in block:
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        item = re.match(r"^\s*-\s+(.*)$", raw)
        if item and key:
            if not isinstance(data.get(key), list):
                data[key] = []
            data[key].append(unquote(item.group(1)))
            continue
        pair = re.match(r"^([A-Za-z0-9_\- ]+):\s*(.*)$", raw)
        if not pair:
            warnings.append(f"frontmatter line not understood: {raw.strip()!r}")
            continue
        key = pair.group(1).strip().lower()
        value = pair.group(2).strip()
        if value.startswith("[") and value.endswith("]"):
            data[key] = [unquote(v) for v in value[1:-1].split(",") if v.strip()]
        else:
            data[key] = unquote(value) if value else None
    return data


def parse_frontmatter(lines: list[str], warnings: list[str]) -> tuple[dict, int]:
    """Return (frontmatter, first body line). Frontmatter must open on line 1."""
    if not lines or lines[0].strip() != "---":
        return {}, 1
    for i in range(1, len(lines)):
        if lines[i].strip() in ("---", "..."):
            return parse_simple_yaml(lines[1:i], warnings), i + 2
    return {}, 1


def read_doc(path: Path) -> Doc:
    text = path.read_text(encoding="utf-8-sig")
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    warnings: list[str] = []
    frontmatter, body_start = parse_frontmatter(lines, warnings)

    headings: list[Heading] = []
    in_code = False
    for n in range(body_start, len(lines) + 1):
        line = lines[n - 1]
        if FENCE_RE.match(line):
            in_code = not in_code
            continue
        if in_code:
            continue
        match = HEADING_RE.match(line)
        if not match:
            continue
        stray, hashes, title = match.groups()
        language = LANGUAGE_HEADINGS.get(title.strip().lower()) if len(hashes) == 1 else None
        if stray:
            how = "read as a language heading" if language else "kept as plain text"
            warnings.append(f"line {n}: stray {stray!r} before heading {line.strip()!r}; {how}")
            if not language:
                continue
        if title:
            headings.append(Heading(n, len(hashes), title, language))

    if not any(h.language for h in headings):
        warnings.append("no language heading such as '# English'; language is null")
    for n, line in enumerate(lines, 1):
        if TODO_RE.search(line):
            warnings.append(f"line {n}: TODO note in source text")
    return Doc(path, lines, frontmatter, body_start, headings, warnings)


# --------------------------------------------------------------------------
# Parents and section trees
# --------------------------------------------------------------------------
def build_parents(doc: Doc, title: str) -> list[ParentSection]:
    """Split the file at H1/H2 headings (deeper if a file has no H2)."""
    content = [h for h in doc.headings if not h.language]
    parent_level = max(2, min((h.level for h in content), default=2))
    parents: list[ParentSection] = []
    stack: list[Heading] = []
    language = None
    current = {"heading": None, "level": 0, "start": doc.body_start, "path": [], "language": None}

    def close(section: dict, end: int) -> None:
        first = section["start"] + (1 if section["heading"] else 0)
        if end < section["start"] or count_words(doc, first, end) == 0:
            return
        start, end = trim(doc, section["start"], end)
        parents.append(
            ParentSection(section["heading"], section["level"], start, end,
                          [title] + section["path"], section["language"])
        )

    for h in doc.headings:
        if h.language:
            close(current, h.line - 1)
            language, stack = h.language, []
            current = {"heading": None, "level": 0, "start": h.line + 1, "path": [], "language": language}
            continue
        while stack and stack[-1].level >= h.level:
            stack.pop()
        stack.append(h)
        if h.level <= parent_level:
            close(current, h.line - 1)
            current = {"heading": h.text, "level": h.level, "start": h.line,
                       "path": [x.text for x in stack], "language": language}
    close(current, len(doc.lines))
    return parents


def build_tree(doc: Doc, parent: ParentSection) -> Node:
    root = Node(parent.heading, parent.level, parent.start, parent.end, parent.path)
    if parent.heading:
        doc.heading_paths[parent.start] = parent.path
    first = parent.start + 1 if parent.heading else parent.start
    stack = [root]
    for h in doc.headings:
        if h.language or not first <= h.line <= parent.end:
            continue
        while len(stack) > 1 and stack[-1].level >= h.level:
            stack.pop()
        node = Node(h.text, h.level, h.line, parent.end, stack[-1].path + [h.text])
        doc.heading_paths[h.line] = node.path
        stack[-1].children.append(node)
        stack.append(node)
    set_ends(root)
    return root


def set_ends(node: Node) -> None:
    for i, child in enumerate(node.children):
        child.end = node.children[i + 1].start - 1 if i + 1 < len(node.children) else node.end
        set_ends(child)


def blocks(doc: Doc, start: int, end: int) -> list[tuple[int, int]]:
    """Runs of non-blank lines, so a list stays with the line introducing it."""
    out, block_start = [], None
    for n in range(start, end + 1):
        if is_blank(doc.lines[n - 1]):
            if block_start is not None:
                out.append((block_start, n - 1))
                block_start = None
        elif block_start is None:
            block_start = n
    if block_start is not None:
        out.append((block_start, end))
    return out


# --------------------------------------------------------------------------
# Drill naming
# --------------------------------------------------------------------------
def clean_heading(text: str) -> str:
    text = re.sub(r"^\s*\d+\s*[.,)]*\s*", "", text)
    text = re.split(r"\s+-\s+|\s+\(", text)[0]
    return text.strip(" :.")


def title_word(word: str) -> str:
    return "-".join(p[:1].upper() + p[1:] for p in word.split("-"))


def drill_name_from_heading(text: str | None) -> str | None:
    """'Step-by-Step Explanation on Roll Drill' -> 'Roll Drill'."""
    if not text:
        return None
    cleaned = clean_heading(text)
    if GENERIC_DRILL_PART_RE.match(cleaned) or DRILL_CONTAINER_RE.search(cleaned):
        return None
    match = re.search(r"^(.*?\bdrill)\b", cleaned, re.I)
    if match:
        words = match.group(1).split()
        name = [words[-1]]
        for word in reversed(words[:-1]):
            if len(name) >= 4 or not word[:1].isupper() or word.lower() in {"the", "a", "an"}:
                break
            name.insert(0, word)
        return " ".join(title_word(w) for w in name)
    if re.search(r"\bprogression\b", cleaned, re.I):
        return cleaned
    return None


def drill_name_for_path(doc: Doc, path: list[str]) -> str | None:
    heads = path[1:]  # path[0] is the document title
    for i in range(len(heads) - 1, -1, -1):
        if heads[i] in doc.containers or DRILL_CONTAINER_RE.search(heads[i]):
            return clean_heading(heads[i + 1]) if i + 1 < len(heads) else None
        name = drill_name_from_heading(heads[i])
        if name:
            return name
    return None


def unit_drill_names(doc: Doc, unit: Unit) -> list[str]:
    names = [drill_name_for_path(doc, p) for p in unit.paths] if unit.drill else []
    for line, path in doc.heading_paths.items():
        if unit.start <= line <= unit.end and path[-1] not in doc.containers:
            names.append(drill_name_for_path(doc, path))
    return unique(n for n in names if n)


# --------------------------------------------------------------------------
# Units and packing
# --------------------------------------------------------------------------
def split_block(doc: Doc, start: int, end: int, path: list[str], drill: bool, cfg: Config) -> list[Unit]:
    """Split an oversized block between lines (never inside an indented item)."""
    limit = cfg.drill_max if drill else cfg.max_words
    if count_words(doc, start, end) <= limit:
        return [Unit(start, end, drill, drill, [path])]
    units, group_start, group_words = [], start, 0
    for n in range(start, end + 1):
        words = count_words(doc, n, n)
        continuation = doc.lines[n - 1][:1].isspace()
        if group_words and group_words + words > limit and not continuation:
            units.append(Unit(group_start, n - 1, drill, drill, [path]))
            group_start, group_words = n, 0
        group_words += words
    units.append(Unit(group_start, end, drill, drill, [path]))
    return units


def make_units(doc: Doc, node: Node, in_drill: bool, cfg: Config) -> list[Unit]:
    drill = in_drill or bool(node.heading and DRILL_RE.search(node.heading))
    total = count_words(doc, node.start, node.end)
    if total == 0:
        return []

    # A node whose children are separate drills ("Drill progression", or a
    # heading with two named drills under it) is split per drill once it is
    # bigger than a normal chunk. Steps of one drill are not split this way.
    named_children = sum(1 for c in node.children if drill_name_from_heading(c.heading))
    container = drill and (bool(node.heading and DRILL_CONTAINER_RE.search(node.heading))
                           or named_children >= 2)
    if container and node.heading:
        doc.containers.add(node.heading)

    if drill and total <= cfg.drill_max and not (container and total > cfg.max_words):
        return [Unit(node.start, node.end, True, True, [node.path])]
    if not drill and total <= cfg.max_words:
        return [Unit(node.start, node.end, False, False, [node.path])]

    units: list[Unit] = []
    body_start = node.start + 1 if node.heading else node.start
    body_end = node.children[0].start - 1 if node.children else node.end
    own = blocks(doc, body_start, body_end)
    if own:
        intro_words = count_words(doc, own[0][0], own[-1][1])
        if drill and node.children and intro_words <= cfg.drill_max:
            # Purpose / setup / safety / video link before the steps: keep together.
            units.append(Unit(own[0][0], own[-1][1], True, True, [node.path]))
        else:
            for s, e in own:
                units.extend(split_block(doc, s, e, node.path, drill, cfg))
    for child in node.children:
        units.extend(make_units(doc, child, drill, cfg))
    if node.heading and units:
        units[0].start = node.start  # the heading travels with its first piece
    return units


def merge(a: Unit, b: Unit) -> Unit:
    return Unit(a.start, b.end, a.atomic or b.atomic, a.drill or b.drill, a.paths + b.paths)


def names_compatible(doc: Doc, a: Unit, b: Unit) -> bool:
    names_a, names_b = set(unit_drill_names(doc, a)), set(unit_drill_names(doc, b))
    return not names_a or not names_b or bool(names_a & names_b)


def pack(doc: Doc, units: list[Unit], cfg: Config) -> list[Unit]:
    chunks: list[Unit] = []
    for unit in units:
        if chunks:
            current = chunks[-1]
            both_atomic = current.atomic and unit.atomic
            limit = cfg.drill_max if both_atomic else cfg.max_words
            fits = count_words(doc, current.start, unit.end) <= limit
            if current.atomic or unit.atomic:
                # Drill pieces stay focused: only a small piece is folded in.
                wanted = count_words(doc, current.start, current.end) < cfg.min_words
            else:
                wanted = True
            if fits and wanted and names_compatible(doc, current, unit):
                chunks[-1] = merge(current, unit)
                continue
        chunks.append(unit)

    # Fold a short trailing piece of plain text back into the previous chunk.
    if len(chunks) > 1:
        prev, last = chunks[-2], chunks[-1]
        same_kind = prev.atomic == last.atomic
        limit = cfg.drill_max if prev.atomic else cfg.max_words
        if (same_kind and count_words(doc, last.start, last.end) < cfg.min_words
                and count_words(doc, prev.start, last.end) <= limit
                and names_compatible(doc, prev, last)):
            chunks[-2:] = [merge(prev, last)]
    return chunks


# --------------------------------------------------------------------------
# Metadata extraction
# --------------------------------------------------------------------------
def player_patterns(subject: str | None) -> list[tuple[str, str, re.Pattern[str]]]:
    pairs = []
    for canon, aliases in PLAYERS.items():
        for alias in [canon, *aliases]:
            pairs.append((alias, canon))
    if subject:
        for alias in SUBJECT_ONLY_ALIASES.get(subject, []):
            pairs.append((alias, subject))
    pairs.sort(key=lambda p: -len(p[0]))  # longest first: "Rickey Henderson" beats "Henderson"
    return [(a, c, re.compile(r"(?<!\w)" + re.escape(a) + r"(?!\w)")) for a, c in pairs]


def player_record(name: str, role: str) -> dict:
    aliases = PLAYERS.get(name, []) + SUBJECT_ONLY_ALIASES.get(name, [])
    return {"name": name, "aliases": aliases, "role": role}


def find_players(text: str, patterns) -> list[str]:
    taken: list[tuple[int, int]] = []
    hits: list[tuple[int, str]] = []
    for _alias, canon, regex in patterns:
        for m in regex.finditer(text):
            if any(m.start() < b and a < m.end() for a, b in taken):
                continue
            taken.append((m.start(), m.end()))
            hits.append((m.start(), canon))
    return unique(canon for _pos, canon in sorted(hits))


def subject_from_filename(stem: str, warnings: list[str]) -> tuple[str | None, str | None]:
    match = re.match(r"^(?P<type>.+?\bHitter)\s+-\s+(?P<name>.+)$", stem)
    if not match:
        return None, None
    hitter_type, raw_name = match.group("type").strip(), match.group("name").strip()
    wanted = name_key(raw_name)
    for canon, aliases in PLAYERS.items():
        if wanted in {name_key(canon), *(name_key(a) for a in aliases)}:
            return canon, hitter_type
    warnings.append(f"player {raw_name!r} from the filename is not in PLAYERS; add aliases there")
    PLAYERS[raw_name] = []
    return raw_name, hitter_type


def at_time(url: str, seconds: int) -> str | None:
    if "youtube.com/watch" in url:
        return f"{url}&t={seconds}s"
    if "youtu.be/" in url:
        return f"{url}{'&' if '?' in url else '?'}t={seconds}s"
    return None


def video_refs(doc: Doc, start: int, end: int) -> list[dict]:
    refs = []
    for n in range(start, end + 1):
        line = doc.lines[n - 1]
        source = INLINE_SOURCE_RE.search(line)
        for m in URL_RE.finditer(line):
            url = m.group(0).rstrip(".,;")
            time = TIME_RE.search(line, m.end())
            ref = {"url": url, "time": None, "seconds": None, "url_at_time": None, "line": n,
                   "source_name": normalize_source_name(source.group("name")) if source else None}
            if time:
                seconds = int(time.group(1)) * 60 + int(time.group(2))
                ref.update(time=time.group(0), seconds=seconds, url_at_time=at_time(url, seconds))
            refs.append(ref)
    return refs


def doc_level_source(doc: Doc, start: int, end: int) -> tuple[str | None, str | None]:
    for n in range(start, end + 1):
        m = DOC_SOURCE_RE.match(doc.lines[n - 1])
        if m:
            title = m.group("title").strip() if m.group("title") else None
            return title, normalize_source_name(m.group("name"))
    return None, None


# "After learning the movement with the PVC pipe, repeat it with a bat and tee"
# names the previous drill's gear, not this drill's.
PRIOR_STEP_SENTENCE = re.compile(
    r"(?:^\s*(?:[-*+]\s+|\d+[.)]\s+)?|(?<=[.!?*]\s))after\b[^.!?\n]*[.!?]?", re.I | re.M
)


def find_equipment(text: str, is_drill: bool) -> list[str]:
    own = PRIOR_STEP_SENTENCE.sub(lambda m: " " * len(m.group(0)), text)
    found = [(m.start(), name) for name, rx in EQUIPMENT_PATTERNS for m in [rx.search(own)] if m]
    if is_drill:
        m = BAT_PATTERN.search(own)
        if m:
            found.append((m.start(), "bat"))
    return unique(name for _pos, name in sorted(found))


def find_safety(text: str) -> list[str]:
    notes = []
    for piece in re.split(r"(?<=[.!?])\s+|\n", text):
        piece = re.sub(r"^\s*(?:[-*+]|\d+[.)])\s+", "", piece).strip()
        if piece and SAFETY_PATTERN.search(piece):
            notes.append(piece)
    return unique(notes)


# --------------------------------------------------------------------------
# Assembly
# --------------------------------------------------------------------------
def chunk_document(path: Path, cfg: Config, root: Path) -> tuple[dict, list[dict], list[dict]]:
    doc = read_doc(path)
    title = path.stem
    doc_id = slugify(title, limit=64)
    fm = doc.frontmatter
    subject, hitter_type = subject_from_filename(title, doc.warnings)
    episode = re.match(r"^Episode\s+(\d+)", title, re.I)
    try:
        source_file = str(path.relative_to(root))
    except ValueError:
        source_file = str(path)

    # Document-level facts: frontmatter, or a "Source:" footer line.
    footer_title, footer_name = doc_level_source(doc, doc.body_start, len(doc.lines))
    doc_values = {
        "source_title": (fm.get("source_title"), "frontmatter") if fm.get("source_title")
        else (footer_title, "document"),
        "source_name": (fm.get("source") or fm.get("source_name") or fm.get("channel"), "frontmatter")
        if (fm.get("source") or fm.get("source_name") or fm.get("channel"))
        else (footer_name, "document"),
        "urls": (as_list(fm.get("url") or fm.get("source_url") or fm.get("link")), "frontmatter"),
        "timestamps": ([{"url": None, "time": str(fm["timestamp"]), "seconds": None, "url_at_time": None}]
                       if fm.get("timestamp") else None, "frontmatter"),
        "level": (fm.get("level"), "frontmatter"),
        "equipment": (as_list(fm.get("equipment")), "frontmatter"),
    }
    fm_players = as_list(fm.get("players") or fm.get("player")) or []
    tags = as_list(fm.get("tags"))
    patterns = player_patterns(subject)

    parents = build_parents(doc, title)
    trees = [build_tree(doc, p) for p in parents]
    unit_lists = [make_units(doc, t, False, cfg) for t in trees]
    named_drills = unique(
        n for path_ in doc.heading_paths.values()
        if path_[-1] not in doc.containers
        for n in [drill_name_for_path(doc, path_)] if n
    )

    parent_records, child_records = [], []
    used_ids: set[str] = set()
    drill_info: dict[str, dict] = {}

    for parent, units in zip(parents, unit_lists):
        heads = parent.path[1:]
        local = "/".join(slugify(h) for h in heads) if heads else "intro"
        parent_id = f"{doc_id}::{local}"
        n = 2
        while parent_id in used_ids:
            parent_id = f"{doc_id}::{local}-{n}"
            n += 1
        used_ids.add(parent_id)

        child_ids = []
        for i, unit in enumerate(pack(doc, units, cfg), 1):
            start, end = trim(doc, unit.start, unit.end)
            text = clean_text(doc, start, end)
            heading_path = common_prefix(unit.paths)
            in_range = [line for line in doc.heading_paths if start <= line <= end]
            subheadings = [doc.heading_paths[line][-1] for line in sorted(in_range) if line != parent.start]
            is_drill = unit.drill or any(DRILL_RE.search(doc.heading_paths[line][-1]) for line in in_range)
            drills = unit_drill_names(doc, unit)
            if is_drill and not drills and len(named_drills) == 1:
                drills = list(named_drills)  # e.g. "Goal of the Drill" in a one-drill file

            refs = video_refs(doc, start, end)
            chunk_title, chunk_source = doc_level_source(doc, start, end)
            inline_sources = unique(r["source_name"] for r in refs if r["source_name"])
            mentioned = find_players(text, patterns)
            players = [player_record(subject, "subject")] if subject else []
            players += [player_record(p, "frontmatter") for p in fm_players if p != subject]
            players += [player_record(p, "mentioned") for p in mentioned
                        if p != subject and p not in fm_players]
            equipment = find_equipment(text, is_drill)
            safety = find_safety(text) if is_drill else []

            chunk_values = {
                "players": players,
                "source_title": chunk_title,
                "source_name": chunk_source or (inline_sources[0] if inline_sources else None),
                "urls": unique(r["url"] for r in refs),
                "timestamps": [{k: r[k] for k in ("url", "time", "seconds", "url_at_time")}
                               for r in refs if r["time"]],
                "level": None,
                "equipment": equipment,
            }
            metadata, provenance, missing = {}, {}, []
            for key in TRACKED_FIELDS:
                value, origin = chunk_values.get(key), "chunk"
                if not value:
                    value, origin = doc_values.get(key, (None, None))
                if key == "players" and value:
                    origin = "+".join(unique(
                        (["filename"] if subject else [])
                        + (["frontmatter"] if fm_players else [])
                        + (["chunk"] if mentioned else [])))
                if value:
                    metadata[key] = value
                    provenance[key] = origin
                else:
                    metadata[key] = None
                    missing.append(key)

            child_id = f"{parent_id}::c{i:02d}"
            child_ids.append(child_id)
            child_records.append({
                "id": child_id,
                "parent_id": parent_id,
                "doc_id": doc_id,
                "chunk_type": "drill" if is_drill else "text",
                "heading_path": heading_path,
                "subheadings": subheadings,
                "line_start": start,
                "line_end": end,
                "word_count": count_words(doc, start, end),
                "text": text,
                "embedding_text": " > ".join(heading_path) + "\n\n" + text,
                "content_hash": hashlib.sha256(text.encode()).hexdigest()[:16],
                "metadata": {
                    "doc_title": title,
                    "source_file": source_file,
                    "language": parent.language,
                    "episode": int(episode.group(1)) if episode else None,
                    "hitter_type": hitter_type,
                    "tags": tags,
                    **metadata,
                    "safety_notes": safety or None,
                    "drills": drills or None,  # replaced by full drill records below
                    "needs_verification": bool(TODO_RE.search(text)),
                },
                "metadata_provenance": provenance,
                "missing_metadata": missing,
            })
            for name in drills:
                info = drill_info.setdefault(name_key(name), {"name": name, "equipment": [], "safety_notes": [],
                                                              "child_ids": []})
                info["equipment"] = unique(info["equipment"] + equipment)
                info["safety_notes"] = unique(info["safety_notes"] + safety)
                info["child_ids"].append(child_id)

        parent_records.append({
            "id": parent_id,
            "doc_id": doc_id,
            "heading": parent.heading,
            "heading_path": parent.path,
            "level": parent.level or None,
            "language": parent.language,
            "line_start": parent.start,
            "line_end": parent.end,
            "word_count": count_words(doc, parent.start, parent.end),
            "text": clean_text(doc, parent.start, parent.end),
            "child_ids": child_ids,
        })

    # A drill's equipment and safety notes can sit in a different section than
    # its steps (Episode 9: setup under "The Roll Drill", steps under
    # "Step-by-Step ..."), so every child of a drill carries the whole set.
    for child in child_records:
        names = child["metadata"]["drills"]
        if names:
            child["metadata"]["drills"] = [
                {k: drill_info[name_key(n)][k] or None for k in ("name", "equipment", "safety_notes")}
                for n in names
            ]

    all_refs = video_refs(doc, doc.body_start, len(doc.lines))
    document = {
        "doc_id": doc_id,
        "title": title,
        "source_file": source_file,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "line_count": len(doc.lines),
        "languages": unique(p.language for p in parents if p.language) or None,
        "episode": int(episode.group(1)) if episode else None,
        "hitter_type": hitter_type,
        "subject_player": subject,
        "tags": tags,
        "frontmatter": fm or None,
        "source_title": doc_values["source_title"][0],
        "source_name": doc_values["source_name"][0],
        "level": doc_values["level"][0],
        "video_refs": all_refs or None,
        "drills": [{k: v for k, v in d.items()} for d in drill_info.values()] or None,
        "parent_ids": [p["id"] for p in parent_records],
        "warnings": doc.warnings,
    }
    return document, parent_records, child_records


def build_player_index(documents: list[dict], children: list[dict]) -> dict:
    seen = unique(p["name"] for c in children for p in (c["metadata"]["players"] or []))
    subjects = {d["subject_player"]: d for d in documents if d["subject_player"]}
    return {
        name: {
            "aliases": PLAYERS.get(name, []) + SUBJECT_ONLY_ALIASES.get(name, []),
            "hitter_type": subjects[name]["hitter_type"] if name in subjects else None,
            "subject_doc_id": subjects[name]["doc_id"] if name in subjects else None,
        }
        for name in sorted(seen)
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--input", type=Path, default=DEFAULT_INPUT, help="folder of .md files")
    ap.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="where to write chunks.json")
    ap.add_argument("--min-words", type=int, default=TARGET_MIN_WORDS)
    ap.add_argument("--max-words", type=int, default=TARGET_MAX_WORDS)
    ap.add_argument("--drill-max-words", type=int, default=DRILL_MAX_WORDS)
    args = ap.parse_args(argv)

    cfg = Config(args.min_words, args.max_words, args.drill_max_words)
    files = sorted(args.input.glob("*.md"))
    if not files:
        print(f"No .md files found in {args.input}", file=sys.stderr)
        return 1

    documents, parents, children = [], [], []
    for path in files:
        document, doc_parents, doc_children = chunk_document(path, cfg, PROJECT_ROOT)
        documents.append(document)
        parents.extend(doc_parents)
        children.extend(doc_children)

    ids = [c["id"] for c in children] + [p["id"] for p in parents]
    duplicates = {i for i in ids if ids.count(i) > 1}
    if duplicates:
        print(f"Duplicate IDs: {sorted(duplicates)}", file=sys.stderr)
        return 1

    words = sorted(c["word_count"] for c in children)
    over = [c["id"] for c in children
            if c["word_count"] > (cfg.drill_max if c["chunk_type"] == "drill" else cfg.max_words)]
    stats = {
        "documents": len(documents),
        "parents": len(parents),
        "children": len(children),
        "drill_children": sum(c["chunk_type"] == "drill" for c in children),
        "child_words": {"min": words[0], "median": words[len(words) // 2], "max": words[-1]},
        "children_under_min_words": sum(w < cfg.min_words for w in words),
        "children_over_limit": over,
        "missing_metadata_counts": {
            f: sum(f in c["missing_metadata"] for c in children) for f in TRACKED_FIELDS
        },
    }
    output = {
        "schema_version": SCHEMA_VERSION,
        "config": {"source_dir": str(args.input), "min_words": cfg.min_words,
                   "max_words": cfg.max_words, "drill_max_words": cfg.drill_max},
        "stats": stats,
        "players": build_player_index(documents, children),
        "documents": documents,
        "parents": parents,
        "children": children,
    }
    args.output.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"Wrote {args.output}")
    print(f"  {stats['documents']} documents, {stats['parents']} parents, "
          f"{stats['children']} children ({stats['drill_children']} drill)")
    print(f"  child words: min {words[0]}, median {stats['child_words']['median']}, max {words[-1]}")
    if over:
        print(f"  over limit: {', '.join(over)}")
    for d in documents:
        for w in d["warnings"]:
            print(f"  warning [{d['title']}]: {w}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
