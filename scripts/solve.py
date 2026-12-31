#!/usr/bin/env python3
"""Search canonical CFOP openings, rank grips, then replay physical moves."""

import argparse
import itertools
import json
import os
import shutil
import subprocess
import sys
import tempfile
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

sys.dont_write_bytecode = True
from cube import apply, centers, faces, inspect, inspection, parse
from grip import plan

ALLOWED = "RLUFDr"
HERE = Path(__file__).resolve().parent
NAMES = {
    "W": "trắng",
    "Y": "vàng",
    "R": "đỏ",
    "O": "cam",
    "B": "xanh dương",
    "G": "xanh lá",
}
GOALS = ["Cross", "X-cross", "XX-cross", "XXX-cross"]
# Relative preferences are a ranking heuristic, never timings.
WEIGHT = {"R": 1, "U": 0.96, "F": 1.68, "L": 1.28, "D": 1.21, "r": 1.13}


@lru_cache(None)
def weight(m, hand):
    f = m[0]
    if hand == "left":
        f = {"R": "L", "L": "R"}.get(f, f)
    cost = WEIGHT[f] + (0.17 if hand == "left" and f == "r" else 0)
    if m.endswith("2"):
        cost += 0.31 if f in "UD" else 0.9 if f == "F" else 0.56
    if m == "r2":
        cost += 0.37
    return cost


def rank(seq, hand, pitch):
    cost = sum(weight(m, hand) for m in seq)
    if pitch == 0:
        cost -= 0.23
    if seq and seq[0][0] in "LRr":
        cost -= 0.25
    if seq and seq[0][0] in "LRr" and seq[0].endswith("2"):
        cost -= 0.38
    for i in range(len(seq) - 1):
        a, b = seq[i : i + 2]
        x, y = a[0], b[0]
        if x in "RrL" and y in "RrL":
            cost += 0.86 if x.upper() == y.upper() else 0.34
        if x in "UD" and y in "UD":
            cost -= 0.25
        if a == "R'" and b == "F" or a == "L" and b == "F'":
            cost -= 0.24
        if x in "RrL" and y in "UD" and i + 2 < len(seq):
            c = seq[i + 2]
            if c[0].upper() == x.upper() and a.endswith("'") != c.endswith("'"):
                cost -= 0.7 if x.upper() == ("L" if hand == "left" else "R") else 0.4
    if len(seq) >= 7 and seq[:3] == seq[-3:]:
        cost -= 0.7
    return round(cost, 4)


def replay(initial, grip, alg):
    before = apply(grip, initial)
    after = apply(alg, before)
    cross, slots = inspect(after)
    ms = alg.split()
    return {
        "grip": grip,
        "start": centers(before),
        "alg": alg,
        "end": centers(after),
        "htm": len(ms),
        "cross": cross,
        "slots": slots,
    }


def commuting_variants(seq):
    # Include the reverse order of UD and all arrangements of R/L/r blocks.
    groups = []
    for _, block in itertools.groupby(
        seq, key=lambda t: 0 if t[0] in "UD" else 1 if t[0] in "RLr" else 2
    ):
        items = tuple(block)
        groups.append(
            tuple(itertools.permutations(items)) if len(items) <= 3 else (items,)
        )
    for blocks in itertools.islice(itertools.product(*groups), 24):
        yield tuple(itertools.chain.from_iterable(blocks))


def choose(rows, initial, col, k, args):
    if not rows:
        return []
    pool = {}
    for yaw, pitch, moves in rows:
        for seq in commuting_variants(moves):
            key = (yaw, pitch, seq)
            if key in pool:
                continue
            pose = plan(seq, args.hand, args.thumbs)
            if pose is None or (args.zero_regrip and pose["regrips"]):
                continue
            cost = rank(seq, args.hand, pitch) + pose["penalty"] * 0.03
            pool[key] = (pose["regrips"], len(seq), cost)
    if not pool:
        return []
    ranked = sorted(pool, key=lambda r: (pool[r], r))
    selected = [ranked[0]]
    shortest = min(ranked, key=lambda r: len(r[2]))
    if shortest != selected[0]:
        selected.append(shortest)
    # Keep alternatives with and without a wide turn.
    for wide in (True, False):
        if any(any(t[0] == "r" for t in row[2]) == wide for row in selected):
            continue
        candidate = next(
            (row for row in ranked if any(t[0] == "r" for t in row[2]) == wide), None
        )
        if candidate:
            selected.append(candidate)
    for row in ranked:
        if len(selected) >= args.top:
            break
        if not any(item[2] == row[2] for item in selected):
            selected.append(row)
    results = []
    for yaw, pitch, ms in selected[: args.top]:
        grip = inspection(col, yaw, pitch)
        alg = parse(" ".join(ms), args.allowed)
        sol = replay(initial, grip, alg)
        if sol["end"]["D"] != col or len(sol["cross"]) != 4 or len(sol["slots"]) < k:
            raise RuntimeError(f"Kiểm tra thất bại với {grip} / {alg}")
        sol["hands"] = plan(ms, args.hand, args.thumbs)
        results.append(sol)
    return results


def search(args, scr, initial):
    compiler = (
        os.environ.get("CXX")
        or shutil.which("c++")
        or shutil.which("clang++")
        or shutil.which("g++")
    )
    if not compiler:
        raise RuntimeError(
            "Cần trình biên dịch C++17 để tìm lời giải. Chế độ --check chỉ cần Python."
        )
    groups = defaultdict(list)
    limited = set()
    warnings = []
    with tempfile.TemporaryDirectory(prefix="rubik-cross-") as tmp:
        exe = str(Path(tmp) / "search")
        subprocess.run(
            [compiler, "-std=c++17", "-O3", str(HERE / "search.cpp"), "-o", exe],
            check=True,
            timeout=90,
        )
        cmd = [
            exe,
            scr,
            args.colors,
            "".join(map(str, args.pairs)),
            str(len(args.allowed)),
            str(0 if args.shortest else 2 if args.deep or args.zero_regrip else 1),
        ]
        data = subprocess.run(
            cmd, check=True, text=True, capture_output=True, timeout=180
        ).stdout
        for line in data.splitlines():
            if line.startswith("LIMIT "):
                _, col, k, depth = line.split()
                limited.add((col, int(k)))
                warnings.append(
                    f"{col} {GOALS[int(k)]} · Chạm giới hạn tìm kiếm ở độ sâu {depth}. Chưa xác định độ dài tối thiểu."
                )
                continue
            col, k, depth, yaw, pitch, *ms = line.split()
            groups[col, int(k)].append((int(yaw), int(pitch), tuple(ms)))
    solutions = []
    for col in args.colors:
        for k in args.pairs:
            sols = choose(groups[col, k], initial, col, k, args)
            if not sols and groups[col, k]:
                warnings.append(
                    f"{col} {GOALS[k]} · Chưa tìm được cách cầm khớp yêu cầu trong tập ứng viên."
                )
            solutions.append(
                {
                    "color": col,
                    "goal": GOALS[k],
                    "minimum": min(len(row[2]) for row in groups[col, k])
                    if groups[col, k] and (col, k) not in limited
                    else None,
                    "solutions": sols,
                }
            )
    return solutions, warnings


def summary(report, detail):
    if report["groups"]:
        print("Grip ước tính theo vị trí cổ tay · F trước · U trên · D dưới")

    print("Scramble", report["scramble"])
    print("U trắng · F xanh lá · R đỏ")
    print("  ".join(f"{k} {v}" for k, v in report["faces"].items()))
    for group in report["groups"]:
        floor = group["minimum"]
        print(
            "\n" + group["goal"],
            NAMES[group["color"]],
            f"· Tối thiểu {floor} nước" if floor is not None else "",
        )
        for v in group["solutions"]:
            show = lambda state, keys: " · ".join(
                k + " " + NAMES[state[k]] for k in keys
            )
            print(f"  {show(v['start'], 'UFR')}  →  {v['alg'] or 'Không xoay thêm'}")
            print(
                f"    {v['htm']} nước · {show(v['end'], 'DF')} · {len(v['cross'])}/4 cạnh · F2L {' '.join(v['slots']) or '—'}"
            )
            pose = v["hands"]
            t = pose["initial"]
            print(
                f"    Ngón cái trái {t[0]} · phải {t[1]} · {pose['regrips']} regrip ước tính"
            )
            for idx, st in enumerate(pose["steps"], 1):
                change = ", ".join(st["reset"])
                if change:
                    print(f"    Trước nước {idx} · chỉnh {change}")
                if detail or st["move"].endswith("2"):
                    print(
                        f"    {idx}. {st['move']} · {st['cue']} · {st['before']} → {st['after']}"
                    )
    for w in report["warnings"]:
        print(w)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scramble", help="Standard outer-face 3x3 scramble, quoted")
    parser.add_argument("--colors", choices=["W", "Y", "WY", "YW"], default="WY")
    parser.add_argument(
        "--pairs", nargs="+", choices=[0, 1, 2, 3], type=int, default=[0, 1, 2, 3]
    )
    parser.add_argument(
        "--shortest", action="store_true", help="Only shortest solutions"
    )
    parser.add_argument("--hand", choices=["right", "left"], default="right")
    parser.add_argument("--top", type=int, choices=range(1, 11), default=4)
    parser.add_argument(
        "--zero-regrip",
        action="store_true",
        help="Only estimated zero wrist resets during search",
    )
    parser.add_argument(
        "--thumbs",
        choices=[a + b for a in "FUD" for b in "FUD"],
        help="Starting thumb rests, left then right",
    )
    parser.add_argument(
        "--detail", action="store_true", help="Finger cues for every turn"
    )
    parser.add_argument(
        "--deep",
        action="store_true",
        help="Also search one move longer for difficult XXX-cross cases",
    )
    parser.add_argument("--no-wide", action="store_true")
    parser.add_argument(
        "--check", metavar="ALG", help="Replay a given solution instead of searching"
    )
    parser.add_argument(
        "--grip", default="", help="Initial x/y/z rotations for --check"
    )
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--html", type=Path, help="Write an offline interactive player")
    args = parser.parse_args()
    args.allowed = ALLOWED if not args.no_wide else ALLOWED[:-1]
    args.pairs = list(dict.fromkeys(args.pairs))
    if args.grip and args.check is None:
        parser.error("--grip requires --check")
    try:
        scr = parse(args.scramble)
        if not scr:
            parser.error("Thiếu scramble.")
        initial = apply(scr)
        if args.check is not None:
            sol = replay(
                initial, parse(args.grip, "xyz"), parse(args.check, args.allowed)
            )
            pose = plan(tuple(sol["alg"].split()), args.hand, args.thumbs)
            if pose is None:
                parser.error(
                    "Không thể bắt đầu với vị trí ngón cái đã chọn theo mô hình. Hãy bỏ --thumbs để tìm grip phù hợp."
                )
            sol["hands"] = pose
            groups = [
                {
                    "color": sol["end"]["D"],
                    "goal": "Kiểm tra cross",
                    "minimum": None,
                    "solutions": [sol],
                }
            ]
            warnings = [] if len(sol["cross"]) == 4 else ["Cross chưa hoàn tất."]
            if args.zero_regrip and pose["regrips"]:
                warnings.append("Chuỗi cần chỉnh grip theo mô hình.")
        else:
            groups, warnings = search(args, scr, initial)
        report = {
            "scramble": scr,
            "faces": faces(initial),
            "hand": args.hand,
            "allowed": args.allowed,
            "groups": groups,
            "warnings": warnings,
        }
        if args.html:
            if not any(g["solutions"] for g in groups):
                raise ValueError("Chưa có lời giải để mô phỏng. " + " ".join(warnings))
            template = (HERE.parent / "assets" / "player.html").read_text(
                encoding="utf-8"
            )
            with args.html.open("x", encoding="utf-8") as out:
                out.write(
                    template.replace(
                        "__CUBE_DATA__",
                        json.dumps(report, ensure_ascii=False).replace("<", r"\u003c"),
                    )
                )
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            summary(report, args.detail)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
