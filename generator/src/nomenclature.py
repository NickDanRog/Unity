"""Planet/moon display-name helpers.

Planets are named by their orbital order from the star, using Roman
numerals (I, II, III, ...) -- the classic astronomical convention (e.g.
"51 Pegasi b" uses lowercase letters, but Roman numerals are the older/more
traditional style and match what the user asked for here). Moons are named
relative to their parent planet using alphabetical designations (A, B, C,
...), ordered innermost-first (e.g. "II-A" is the closest moon of the
system's second planet).

These are purely cosmetic `name` fields -- the internal `id` fields (`p0`,
`m0`, ...) are unchanged and keep driving all cross-references.
"""
from __future__ import annotations

_ROMAN_NUMERALS = (
    (1000, "M"), (900, "CM"), (500, "D"), (400, "CD"),
    (100, "C"), (90, "XC"), (50, "L"), (40, "XL"),
    (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"),
)


def roman_numeral(n: int) -> str:
    """Convert a positive integer to a Roman numeral string."""
    if n <= 0:
        raise ValueError(f"roman_numeral requires a positive integer, got {n}")
    result = []
    remaining = n
    for value, symbol in _ROMAN_NUMERALS:
        count, remaining = divmod(remaining, value)
        result.append(symbol * count)
    return "".join(result)


def letter_designation(n: int) -> str:
    """Convert a zero-based index to a spreadsheet-style letter designation:
    0->A, 1->B, ..., 25->Z, 26->AA, 27->AB, ..."""
    if n < 0:
        raise ValueError(f"letter_designation requires a non-negative integer, got {n}")
    result = []
    remaining = n
    while True:
        remaining, rem = divmod(remaining, 26)
        result.append(chr(ord("A") + rem))
        if remaining == 0:
            break
        remaining -= 1
    return "".join(reversed(result))
