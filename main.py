import os
import sys

# Grid byte values: '#' wall, '.' unvisited open, 1 = visited from S,
# 2 = visited from E.  Marking visited cells in the grid itself means a
# neighbour check is a single bytearray lookup; one shared dist list
# records the BFS distance of every visited cell for meeting totals.
#
# Algorithm: bidirectional BFS, one whole level at a time.  The first
# 16 levels of each side are expanded in forced alternation (so a
# 1-wide corridor on one side cannot starve the other side before we
# know what its frontier looks like); after that the smaller frontier
# is expanded.  Exactness of meeting: when expanding a level, every
# generated cell already visited by the other side gives a candidate
# total (level+1) + dist[cell]; the minimum over the whole level is
# the true distance.  (Any shorter path would contain a cell at this
# side's distance level+1 whose other-side distance is at most the
# other side's current level, so it would have been generated here
# with a smaller total; and a meeting total never exceeds
# level+1+other_level, so no shorter path can hide beyond the other
# frontier either.)  Returning the first meeting instead of the level
# minimum would be wrong when the sides are at unequal depths.
#
# Corridor switch: if both sides have expanded >= 16 levels and both
# frontiers are <= 4 cells, the maze is corridor/tree-like, where
# bidirectional bookkeeping costs more per cell than it saves.  We
# then finish with plain unidirectional BFS from the more advanced
# side's frontier: its visited set is exactly the cells within that
# side's current level, the other side's marks are translated back to
# '.' (traversable, target included), so the continuation is an exact
# BFS and the first generation of the target gives the distance.
# Requiring both sides to have expanded first prevents a false switch
# when one side is still sitting unexpanded in an open room.
_UNMARK = {1: bytes.maketrans(b"\x02", b"."), 2: bytes.maketrans(b"\x01", b".")}


def _finish_plain(grid, width, front, level, target, own):
    """Plain level BFS continuation; grid[target] must be '.'."""
    queue = list(front)
    append = queue.append
    head = 0
    while head < len(queue):
        end = len(queue)
        cand = level + 1
        while head < end:
            cell = queue[head]
            head += 1
            nb = cell - 1
            if grid[nb] == 46:
                if nb == target:
                    return cand
                grid[nb] = own
                append(nb)
            nb = cell + 1
            if grid[nb] == 46:
                if nb == target:
                    return cand
                grid[nb] = own
                append(nb)
            nb = cell - width
            if grid[nb] == 46:
                if nb == target:
                    return cand
                grid[nb] = own
                append(nb)
            nb = cell + width
            if grid[nb] == 46:
                if nb == target:
                    return cand
                grid[nb] = own
                append(nb)
        level = cand
    return -1


def _solve_one(block):
    nl = block.find(b"\n")
    cols = nl if nl != -1 else len(block)
    width = cols + 3
    # Padded grid built at C speed: every row segment is
    # '#' + row + '#\n' (width cols+3, the '\n' column is flanked by
    # '#' on both sides and is never a neighbour of an open cell),
    # with a wall border row above and below, so neighbour indices
    # cell-1/cell+1/cell-width/cell+width never need bounds checks
    # and never wrap to another row.
    border = b"#" * (cols + 2) + b"\n"
    grid = bytearray(
        border + b"#" + block.replace(b"\n", b"#\n#") + b"#\n" + border
    )
    start = grid.find(83)  # 'S'
    exit_ = grid.find(69)  # 'E'
    if start < 0 or exit_ < 0:
        return -1

    dist = [0] * len(grid)
    grid[start] = 1
    grid[exit_] = 2
    front_f = [start]
    front_b = [exit_]
    level_f = 0
    level_b = 0

    while front_f and front_b:
        if (
            level_f >= 16
            and level_b >= 16
            and len(front_f) <= 4
            and len(front_b) <= 4
        ):
            if level_f >= level_b:
                return _finish_plain(
                    grid.translate(_UNMARK[1]), width, front_f, level_f, exit_, 1
                )
            return _finish_plain(
                grid.translate(_UNMARK[2]), width, front_b, level_b, start, 2
            )
        if level_f < 16 and level_b < 16:
            forward = level_f <= level_b
        elif level_f < 16:
            forward = True
        elif level_b < 16:
            forward = False
        else:
            forward = len(front_f) <= len(front_b)
        if forward:
            front, own, other, level = front_f, 1, 2, level_f
            level_f += 1
        else:
            front, own, other, level = front_b, 2, 1, level_b
            level_b += 1

        nxt = []
        append = nxt.append
        cand = level + 1
        best = None
        for cell in front:
            nb = cell - 1
            g = grid[nb]
            if g == 46:
                grid[nb] = own
                dist[nb] = cand
                append(nb)
            elif g == other:
                total = cand + dist[nb]
                if best is None or total < best:
                    best = total
            nb = cell + 1
            g = grid[nb]
            if g == 46:
                grid[nb] = own
                dist[nb] = cand
                append(nb)
            elif g == other:
                total = cand + dist[nb]
                if best is None or total < best:
                    best = total
            nb = cell - width
            g = grid[nb]
            if g == 46:
                grid[nb] = own
                dist[nb] = cand
                append(nb)
            elif g == other:
                total = cand + dist[nb]
                if best is None or total < best:
                    best = total
            nb = cell + width
            g = grid[nb]
            if g == 46:
                grid[nb] = own
                dist[nb] = cand
                append(nb)
            elif g == other:
                total = cand + dist[nb]
                if best is None or total < best:
                    best = total
        if best is not None:
            return best
        if forward:
            front_f = nxt
        else:
            front_b = nxt
    return -1


def solve(data):
    if b"\r" in data:
        data = data.replace(b"\r\n", b"\n")
    data = data.strip(b"\n")
    if not data:
        return b""
    answers = [_solve_one(block) for block in data.split(b"\n\n")]
    return b"\n".join(str(a).encode() for a in answers) + b"\n"


def main():
    try:
        names = os.listdir("/input")
    except OSError:
        names = []
    if names:
        name = names[0]
        with open(os.path.join("/input", name), "rb") as fh:
            data = fh.read()
        stem = name[:-3] if name.endswith(".in") else os.path.splitext(name)[0]
        os.makedirs("/output", exist_ok=True)
        with open(os.path.join("/output", stem + ".out"), "wb") as fh:
            fh.write(solve(data))
    else:
        sys.stdout.buffer.write(solve(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()
