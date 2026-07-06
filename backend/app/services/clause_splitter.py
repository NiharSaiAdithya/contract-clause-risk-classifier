import re
from dataclasses import dataclass

# A line that starts a new clause: numbered ("1.", "1.1 Body text...", "A."), or a short
# ALL-CAPS heading line on its own (e.g. "GOVERNING LAW").
NUMBERED_START_PATTERN = re.compile(r"^\d+(?:\.\d+)*\.?\s*\S")
HEADER_ONLY_PATTERN = re.compile(r"^(?:[A-Z]\.|[A-Z][A-Z \-/]{2,60})\.?$")

MIN_CLAUSE_LENGTH = 20


@dataclass
class SplitClause:
    text: str
    start_offset: int
    end_offset: int


def _is_clause_start(line: str) -> bool:
    stripped = line.strip()
    if not stripped:
        return False
    return bool(NUMBERED_START_PATTERN.match(stripped) or HEADER_ONLY_PATTERN.match(stripped))


def _lines_with_offsets(text: str) -> list[tuple[str, int, int]]:
    lines = []
    pos = 0
    for line in text.split("\n"):
        lines.append((line, pos, pos + len(line)))
        pos += len(line) + 1  # +1 accounts for the stripped "\n"
    return lines


def _trim(text: str, start: int, end: int) -> tuple[str, int, int]:
    raw = text[start:end]
    lstripped = raw.lstrip()
    lead = len(raw) - len(lstripped)
    trimmed = lstripped.rstrip()
    trail = len(lstripped) - len(trimmed)
    return trimmed, start + lead, end - trail


def split_clauses(text: str) -> list[SplitClause]:
    lines = _lines_with_offsets(text)
    has_headers = any(_is_clause_start(line) for line, _, _ in lines)

    segments: list[tuple[int, int]] = []

    if has_headers:
        current_start: int | None = None
        current_end: int | None = None
        for line, start, end in lines:
            if not line.strip():
                continue
            if _is_clause_start(line) and current_start is not None:
                segments.append((current_start, current_end))
                current_start = None
            if current_start is None:
                current_start = start
            current_end = end
        if current_start is not None:
            segments.append((current_start, current_end))
    else:
        # No numbering/heading scheme detected -- fall back to blank-line paragraph blocks.
        for match in re.finditer(r"[^\n]+(?:\n[^\n]+)*", text):
            if match.group().strip():
                segments.append((match.start(), match.end()))

    raw_clauses = [_trim(text, s, e) for s, e in segments]
    raw_clauses = [c for c in raw_clauses if c[0]]

    # Merge stray short fragments (page numbers, footers) into the following clause.
    clauses: list[tuple[str, int, int]] = []
    carry: tuple[str, int, int] | None = None
    for block_text, start, end in raw_clauses:
        if carry is not None:
            carry_text, carry_start, _ = carry
            block_text = f"{carry_text}\n{block_text}"
            start = carry_start
            carry = None

        if len(block_text) < MIN_CLAUSE_LENGTH:
            carry = (block_text, start, end)
            continue

        clauses.append((block_text, start, end))

    if carry is not None:
        clauses.append(carry)

    return [SplitClause(text=t, start_offset=s, end_offset=e) for t, s, e in clauses]
