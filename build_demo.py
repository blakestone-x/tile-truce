"""Render the checked-in offline demo using Tile Truce's actual solver."""

from html import escape
from pathlib import Path
import string
import sys

from tile_truce import choose, format_tiles, read_plan


HERE = Path(__file__).resolve().parent


def panel(scenario, stock, boards):
    score, selected, _, needed = choose(stock, boards)
    shortage, substitutions, _, ranks = score
    if shortage:
        status = f"Short · {shortage} additional tile" + ("s" if shortage != 1 else "")
        detail = f"Closest approved set; not buildable without {format_tiles(needed)}."
    else:
        status = f"Ready · {len(boards) - substitutions} of {len(boards)} first choices"
        detail = ("Every board gets its favorite phrase." if not substitutions else
                  "Use the approved alternate shown below to stay within the kit.")
    e_count = stock["E"]
    extra_e = needed["E"]
    rack = '<span class="tile">E</span>' * e_count
    rack += '<span class="tile missing">E</span>' * extra_e
    cards = []
    for (ident, options), (phrase, tiles), rank in zip(boards, selected, ranks):
        pick = "Needs" if shortage else "Pull"
        group = "First choice" if rank == 0 else f"Choice {rank + 1} · instead of {options[0][0]}"
        cards.append(f'<article class="card"><h3>{escape(ident.replace("-", " "))}</h3>'
                     f'<p class="phrase">{escape(phrase)}</p><p class="choice">{escape(group)}</p>'
                     f'<p class="pick">{pick}: {escape(format_tiles(tiles))}</p></article>')
    es = f"{e_count} Es in stock" + (f", {extra_e} more needed" if extra_e else "")
    return (f'<section class="result{" short" if shortage else ""}" id="result-{scenario}" '
            f'aria-labelledby="heading-{scenario}"><div class="summary">'
            f'<p class="eyebrow">Shared kit / {escape(es)}</p>'
            f'<h2 id="heading-{scenario}">{escape(status)}</h2><p>{escape(detail)}</p>'
            f'<div class="rack" aria-hidden="true">{rack}</div></div>'
            f'<div class="cards">{"".join(cards)}</div></section>')


def make_demo():
    stock, boards = read_plan(HERE / "examples" / "book-fair.json")
    scenarios = {"more": stock["E"] + 1, "usual": stock["E"], "less": stock["E"] - 1}
    parts = []
    for name, count in scenarios.items():
        trial = stock.copy()
        trial["E"] = count
        parts.append(panel(name, trial, boards))
    template = string.Template((HERE / "demo_template.html").read_text(encoding="utf-8"))
    return template.substitute(scenarios, panels="\n".join(parts))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    print(make_demo(), end="")
