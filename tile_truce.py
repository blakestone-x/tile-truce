"""Choose compatible wording for several signs sharing one physical letter kit."""

import argparse
from collections import Counter
from itertools import product
import json
from pathlib import Path
import re


TILE = r"[A-Z0-9&!?'.:-]"
MESSAGE = r"[A-Za-z0-9&!?'.: -]{1,80}"
MAX_BOARDS = 6
MAX_OPTIONS = 4


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate JSON field")
    return result


def fields(value, *keys):
    if not isinstance(value, dict) or set(value) != set(keys):
        raise ValueError(f"expected object with fields: {', '.join(keys)}")


def read_plan(path):
    data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    fields(data, "tiles", "boards")
    stock = data["tiles"]
    if not isinstance(stock, dict):
        raise ValueError("tiles must be an object of uppercase tile symbols and counts")
    for glyph, count in stock.items():
        if not re.fullmatch(TILE, glyph):
            raise ValueError(f"unsupported tile symbol: {glyph!r}")
        if type(count) is not int or not 0 <= count <= 480:
            raise ValueError(f"count for {glyph} must be an integer from 0 to 480")
    boards = data["boards"]
    if not isinstance(boards, list) or not 1 <= len(boards) <= MAX_BOARDS:
        raise ValueError(f"expected 1 to {MAX_BOARDS} boards")
    seen = set()
    result = []
    for board in boards:
        fields(board, "id", "options")
        ident = board["id"]
        if not isinstance(ident, str) or not re.fullmatch(r"[a-z][a-z0-9-]{0,31}", ident):
            raise ValueError("board ids must be 1–32 lowercase letters, digits or hyphens; start with a letter")
        if ident in seen:
            raise ValueError(f"duplicate board id: {ident}")
        seen.add(ident)
        raw = board["options"]
        if not isinstance(raw, list) or not 1 <= len(raw) <= MAX_OPTIONS:
            raise ValueError(f"{ident}: expected 1 to {MAX_OPTIONS} approved phrases")
        options = []
        phrases = set()
        for phrase in raw:
            if not isinstance(phrase, str) or not re.fullmatch(MESSAGE, phrase) or not phrase.strip():
                raise ValueError(f"{ident}: unsupported or empty phrase")
            text = " ".join(phrase.upper().split())
            if text in phrases:
                raise ValueError(f"{ident}: duplicate phrase after normalization: {text}")
            phrases.add(text)
            options.append((text, Counter(text.replace(" ", ""))))
        result.append((ident, options))
    return Counter(stock), result


def choose(stock, boards):
    """Find the minimum-shortage set, then minimize preference loss."""
    options = [options for _, options in boards]
    best = None
    for ranks in product(*(range(len(values)) for values in options)):
        selected = [values[rank] for values, rank in zip(options, ranks)]
        total = Counter()
        for _, tiles in selected:
            total.update(tiles)
        needed = total - stock
        score = (sum(needed.values()), sum(rank != 0 for rank in ranks), sum(ranks), ranks)
        if best is None or score < best[0]:
            best = score, selected, total, needed
    return best


def format_tiles(tiles):
    return "  ".join(f"{glyph}×{tiles[glyph]}" for glyph in sorted(tiles)) or "none"


def render(boards, result):
    score, selected, total, needed = result
    shortage, substitutions, _, ranks = score
    if shortage:
        print(f"SHORT | need {shortage} additional tile{'s' if shortage != 1 else ''}")
        print(f"Minimum additions: {format_tiles(needed)}")
        print("Closest set below is not buildable with the current kit.")
    else:
        print(f"READY | {len(boards) - substitutions} of {len(boards)} boards get first choice")
    for (ident, _), rank, (phrase, tiles) in zip(boards, ranks, selected):
        print(f"{ident}: {phrase}  (choice {rank + 1})")
        print(f"  pick: {format_tiles(tiles)}")
    print(f"Total pick: {format_tiles(total)}")
    return int(shortage > 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("plan", type=Path, help="JSON file with tile counts and approved board phrases")
    args = parser.parse_args()
    try:
        stock, boards = read_plan(args.plan)
    except (OSError, ValueError, RecursionError) as exc:
        parser.exit(2, f"tile-truce: {exc}\n")
    return render(boards, choose(stock, boards))


if __name__ == "__main__":
    raise SystemExit(main())
