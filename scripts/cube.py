"""Sticker simulation in integer coordinates, independent of the search tables."""

import re

order = "URFDLB"
colors = "WRGYOB"
normal = dict(
    zip(order, ((0, 1, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0), (-1, 0, 0), (0, 0, -1)))
)
normal.update({m: normal[f] for m, f in zip("xyz", "RUF")})


def add(*v):
    return tuple(map(sum, zip(*v)))


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def times(a, s):
    return tuple(x * s for x in a)


def vector(a, b):
    return tuple(a[i - 2] * b[i - 1] - a[i - 1] * b[i - 2] for i in range(3))


def rot(v, n):
    return add(times(n, dot(v, n)), vector(v, n))


def plane(f):
    n = normal[f]
    u = normal[{"U": "B", "D": "F"}.get(f, "U")]
    r = vector(u, n)
    return [
        (add(n, times(u, i), times(r, j)), n) for i in (1, 0, -1) for j in (-1, 0, 1)
    ]


solved = {p: c for f, c in zip(order, colors) for p in plane(f)}


def parse(raw, allowed="URFDLB"):
    raw = raw.translate(
        str.maketrans({"’": "'", "‘": "'", "′": "'", "＇": "'", "２": "2"})
    )
    raw = raw.replace("Rw", "r")
    raw = re.sub(r"2'", "2", raw)
    tokens = re.findall(r"[A-Za-z][2']?", raw)
    if "".join(tokens) != "".join(raw.split()) or any(
        t[0] not in allowed for t in tokens
    ):
        raise ValueError(
            f"Chuỗi nước xoay không hợp lệ. Các ký hiệu được hỗ trợ gồm {allowed}, dấu nháy và 2."
        )
    return " ".join(tokens)


def apply(seq, cube=solved):
    for m in seq.split():
        f = m[0]
        n = normal["R" if f == "r" else f]

        def changed(p, f=f, n=n):
            return f in "xyz" or dot(p, n) >= (0 if f == "r" else 1)

        for _ in range({"": 1, "2": 2, "'": 3}[m[1:]]):
            cube = {
                (rot(p, n), rot(o, n)) if changed(p) else (p, o): c
                for (p, o), c in cube.items()
            }
    return cube


def faces(cube):
    return {f: "".join(cube[p] for p in plane(f)) for f in order}


def centers(cube):
    return {f: cube[normal[f], normal[f]] for f in "UFRDLB"}


def inspect(cube):
    center = centers(cube)

    def ok(piece):
        p = add(*(normal[f] for f in piece))
        return all(cube[p, normal[f]] == center[f] for f in piece)

    return (
        [side for side in "FRBL" if ok("D" + side)],
        [slot for slot in ("FL", "FR", "BL", "BR") if ok(slot) and ok("D" + slot)],
    )


# Inspection first puts the requested color on D, then rotates around U
# and pitches around R. The solver tracks every subsequent wide turn.
def inspection(col, yaw, pitch):
    turns = [("x", 2 if col == "W" else 0), ("y", yaw), ("x", pitch)]
    if not yaw:
        turns = [("x", (turns[0][1] + pitch) % 4)]
    if col == "W" and yaw == 2:
        turns = [("z", 2), ("x", pitch)]
    return " ".join(f + ["", "", "2", "'"][t] for f, t in turns if t)
