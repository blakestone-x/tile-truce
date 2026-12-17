# Tile Truce

One letter kit, several signs. Plan them together so the first sign doesn't
take the last E.

Tile Truce picks one of your approved phrases for each board. All boards are
on display at the same time, and they share one box of interchangeable
physical tiles. The result doubles as a pull list for whoever is setting up.

## Try it in your browser

Download [`demo.html`](demo.html) and open it in a modern browser, even
offline. The book-fair demo starts with five Es. Try four to see the
shortage or six to give all three boards their first choice. It does not
upload anything or accept your own inventory. Use the CLI below for that.

The three demo outcomes come from the same Python solver as the CLI.
To regenerate the standalone HTML from the checked-in example:

```sh
python3 build_demo.py > demo.html
```

## Try the book fair in the CLI

From the project folder, with Python 3.10+ and no dependencies:

```sh
python3 tile_truce.py examples/book-fair.json
```

```text
READY | 2 of 3 boards get first choice
entrance: BOOKS  (choice 2)
  pick: B×1  K×1  O×2  S×1
seed-table: SEED SWAP  (choice 1)
  pick: A×1  D×1  E×2  P×1  S×2  W×1
reading-table: READ HERE  (choice 1)
  pick: A×1  D×1  E×3  H×1  R×2
Total pick: A×2  B×1  D×2  E×5  H×1  K×1  O×2  P×1  R×2  S×3  W×1
```

Each first-choice phrase fits **on its own**. Together they need six E
tiles, but the kit has five. `BOOKS` frees an E for the reading table
without changing either of the other boards. Try `examples/short-one-e.json`
to see the tool report exactly one missing E and exit 1.

## Use your own kit

Save a UTF-8 JSON file like this:

```json
{
  "tiles": {"N": 1, "O": 2},
  "boards": [
    {"id": "example-board", "options": ["ON", "NO"]}
  ]
}
```

- List the count of each **available** tile (whole numbers from 0 to 480).
  Unlisted tiles count as zero.
  Use uppercase ASCII letters, digits or any of `& ! ? ' . : -` as keys.
- List up to six boards, with one to four approved options per board.
  Order options from most to least preferred. Use one option if a board's
  wording is fixed. Use distinct lowercase board IDs.
- Phrases may contain up to 80 characters. The tool uppercases ASCII letters,
  collapses spaces and charges one tile per visible character, including
  punctuation. No other characters are accepted. It never invents wording.

The tool tries every valid combination, at most 4,096. It first minimizes
additional tiles required. It then maximizes the number of first choices,
then minimizes the sum of option ranks. For an exact tie, the earlier
board in the input gets its preferred option first. The minimum additions
shown for a short kit are for the displayed combination; other combinations
may require equally few but different tiles.

| Exit | Meaning |
| --- | --- |
| 0 | Buildable with the listed tiles. |
| 1 | No approved combination fits the kit. The closest combination and its minimum additions are shown. |
| 2 | Invalid, unreadable or out-of-scope input; no feasibility decision. |

This is not a sign layout or reservation system. Confirm the wording and
whether it physically fits each board first. Don't combine tile kits with
different fonts, colors, sizes, or fittings unless they're interchangeable
for these boards. The tool does not measure space, add new spellings, or
know whether your stock count is current.

## Tests

```sh
python3 -m unittest -v
```

All fixtures are fictional. MIT licensed.
