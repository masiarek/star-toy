"""A paper exercise with a separate worked answer. No fixture or input needed."""

from .election import plain_star


ELECTIONS = {
    "X": ((5, 4), (5, 4), (0, 3)),
    "Y": ((5, 5), (5, 5), (0, 1)),
}


def runoff_lesson(reveal=False):
    lines = [
        "Same totals, same winner?  |  Synthetic ballots",
        "Both elections have two candidates. Both advance to the runoff.",
        "A scored 10 points and B scored 11 in each election.",
        "Can you call either winner from those totals alone?",
        "",
        "Each voter gives one vote to the higher-rated finalist.",
        "Equal scores mean no preference. A large gap still counts just once.",
        "",
        "              X       Y",
        "             A  B    A  B",
    ]
    for i, rows in enumerate(zip(*ELECTIONS.values(), strict=True), 1):
        lines.append(f"Voter {i}      " + "    ".join(f"{a}  {b}" for a, b in rows))
    lines.append("")
    if not reveal:
        lines.extend([
            "For each election, write A, B or = beside each voter. Predict both winners.",
            "Check your prediction with the same command plus --reveal.",
        ])
    else:
        for name, rows in ELECTIONS.items():
            _, result = plain_star(rows, 2)
            votes = ["A" if a > b else "B" if b > a else "=" for a, b in rows]
            first, second = result["finalists"]
            counts = dict(zip((first, second), result["runoff"][:2]))
            winner = "AB"[result["winner"]]
            lines.append(f"{name}   {'  '.join(votes)}   A {counts[0]}, B {counts[1]}, "
                         f"no preference {result['runoff'][2]}. {winner} wins.")
        lines.extend([
            "",
            "In X, two narrow preferences outweigh one wide preference.",
            "In Y, only voter 3 distinguishes the finalists.",
            "Adding scores loses the information about who preferred whom.",
            "STAR Toy can count encrypted preferences for each possible pair",
            "before it knows the finalists. For the runoff it opens the two",
            "directional counts for the finalist pair.",
            "",
            "Try demo next. Which S2 voter gives both finalists the same score?",
        ])
    return "\n".join(lines)
