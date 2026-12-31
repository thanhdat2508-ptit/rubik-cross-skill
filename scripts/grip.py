"""Plan thumb rests and wrist turns, with no claim about a person's joint limits.

A rest is (left thumb, right thumb). -1/0/+1 mean D/F/U, respectively.
A regrip changes a rest between turns. Brief lifts to flick a layer do not
change it. The score is only a tie-breaker between plans with equal resets.
"""

from functools import lru_cache
from itertools import product

RESTS = tuple(product((-1, 0, 1), repeat=2))
SIDE = ("trái", "phải")


def label(rest):
    return "".join("DFU"[v + 1] for v in rest)


@lru_cache(None)
def execute(m, rest, hand):
    """Return next rest, preference penalty, movement note and direction."""
    f = m[0]
    prime = m.endswith("'")
    double = m.endswith("2")
    pref = int(hand == "right")
    if f in "RrL":
        side = int(f != "L")
        sign = 1 if side else -1
        if double:
            if not rest[side]:
                return None
            delta = -2 * rest[side]
        else:
            delta = sign * (-1 if prime else 1)
        to = rest[side] + delta
        if abs(to) > 1:
            return None
        after = list(rest)
        after[side] = to
        direction = f + ("'" if delta * sign < 0 else "")
        layer = "hai lớp phải" if f == "r" else "một lớp"
        turn = "180° theo chiều " + direction if double else m
        note = f"Cổ tay {SIDE[side]} · {layer} · {turn}"
        if double:
            note += " · ngón cái đi qua mặt trước"
        return tuple(after), abs(to) + abs(rest[side]), note, direction

    if f in "UD":
        # Choose between pull and push. At least one thumb must be off
        # the moving layer to stabilize the cube. Prefer a neutral wrist.
        blocked = 1 if f == "U" else -1
        choices = []
        pulling = int((f == "U") != prime)
        for side in (0, 1):
            if rest[side] == blocked:
                continue
            cost = abs(rest[side]) * 3 + int(side != pref)
            if double:
                digits = "Trỏ rồi giữa" if f == "U" else "Áp út rồi út"
                direction = f + ("'" if (f == "U") != bool(side) else "")
                note = f"{digits} {SIDE[side]} · gạt hai lần theo chiều {direction}"
            else:
                digits = "Trỏ" if f == "U" else "Áp út"
                direction = m
                cost += 3 * int(side != pulling)
                action = (
                    "kéo từ sau ra trước" if side == pulling else "đẩy từ trước ra sau"
                )
                note = f"{digits} {SIDE[side]} · {action}"
            if rest[1 - side] == blocked:
                cost += 2
                note += f" · nhấc nhẹ ngón cái {SIDE[1 - side]} rồi đặt lại"
            choices.append((cost, note, direction))
        if not choices:
            return None
        cost, note, direction = min(choices)
        return rest, cost, note, direction

    # Index pressing down at the upper corner or thumb pushing up from
    # the lower corner. Require a neutral hand for a front double flick.
    if f != "F":
        raise ValueError(m)
    if double:
        choices = [s for s in (pref, 1 - pref) if rest[s] == 0]
        if not choices:
            return None
        side = choices[0]
        direction = "F" if side else "F'"
        note = f"Trỏ rồi giữa {SIDE[side]} · gạt hai lần theo chiều {direction}"
        return rest, 4, note, direction
    index = int(not prime)
    thumb = 1 - index
    if rest[index] != -1:
        note = f"Trỏ {SIDE[index]} · ấn góc trên {SIDE[index]} mặt trước xuống"
    elif rest[thumb] != 1:
        note = f"Ngón cái {SIDE[thumb]} · đẩy mép {SIDE[thumb]} mặt trước lên"
    else:
        return None
    return rest, 2, note, m


@lru_cache(None)
def options(m, hand):
    return [(r, act) for r in RESTS if (act := execute(m, r, hand))]


@lru_cache(None)
def reset_cost(a, b):
    return sum(x != y for x, y in zip(a, b)), sum(abs(x - y) for x, y in zip(a, b)) * 2


@lru_cache(maxsize=8192)
def plan(moves, hand="right", initial=None):
    """Exact minimum resets for this sequence within the discrete rest model."""
    # Initial hand placement is free in inspection. If specified, enforce it.
    states = {
        r: (0, 2 * sum(map(abs, r)), r, ())
        for r in RESTS
        if initial in (None, label(r))
    }
    for i, m in enumerate(moves):
        new = {}
        for before, (after, cost, note, direction) in options(m, hand):
            best = None
            for old, (n, penalty, origin, path) in states.items():
                if not i and old != before:
                    continue
                add, distance = reset_cost(old, before)
                key = (n + add, penalty + distance + cost)
                if best is None or key < best[0]:
                    best = (key, old, origin, path)
            if not best:
                continue
            (n, penalty), old, origin, path = best
            if after not in new or (n, penalty) < new[after][:2]:
                new[after] = (
                    n,
                    penalty,
                    origin,
                    path + ((old, before, after, note, direction),),
                )
        states = new
        if not states:
            return None
    end = min(states, key=lambda s: (states[s][0], states[s][1] + sum(map(abs, s)) * 3))
    n, penalty, origin, path = states[end]
    steps = []
    for m, (old, before, after, note, direction) in zip(moves, path):
        resets = [
            f"cái {SIDE[j]} {label(old)[j]}→{label(before)[j]}"
            for j in (0, 1)
            if old[j] != before[j]
        ]
        steps.append(
            {
                "move": m,
                "before": label(before),
                "after": label(after),
                "reset": resets,
                "cue": note,
                "direction": direction,
            }
        )
    return {
        "initial": label(origin),
        "finish": label(end),
        "regrips": n,
        "penalty": penalty + 3 * sum(map(abs, end)),
        "steps": steps,
    }
