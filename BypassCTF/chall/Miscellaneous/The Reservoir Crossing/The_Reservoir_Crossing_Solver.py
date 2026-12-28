
#!/usr/bin/env python3
"""
The Reservoir Crossing — complete reproducer.

Usage:
    python solve.py The_Reservoir_Crossing.txt

The challenge file has a .txt extension but contains JSON.
"""

import base64
import hashlib
import hmac
import itertools
import json
import math
import struct
import sys
import zlib
from collections import Counter, defaultdict
from functools import lru_cache

import networkx as nx
import numpy as np
from scipy.optimize import linear_sum_assignment


def compact_json(value):
    return json.dumps(value, separators=(",", ":"), ensure_ascii=True)


def decrypt_page(page, previous_answer, salt):
    """Decrypt one chained notebook page and verify its SHA-256."""
    key = hashlib.sha256(previous_answer.encode("utf-8") + salt).digest()
    ciphertext = base64.b64decode(page["body"])
    stream = bytearray()
    counter = 0

    while len(stream) < len(ciphertext):
        message = struct.pack(">HI", page["number"], counter)
        stream.extend(hmac.new(key, message, hashlib.sha256).digest())
        counter += 1

    compressed = bytes(c ^ k for c, k in zip(ciphertext, stream))
    plaintext = zlib.decompress(compressed)
    actual_hash = hashlib.sha256(plaintext).hexdigest()
    assert actual_hash == page["sha256"], (
        f"Page {page['number']} failed its SHA-256 check: {actual_hash}"
    )
    return plaintext


# ---------------------------------------------------------------------------
# The three plaintext register calculations: these produce the first key.
# ---------------------------------------------------------------------------

def solve_fuel_route(reg):
    n = reg["nodes"]
    budget = reg["budget"]
    portals = set(reg["portals"])
    adjacency = [[] for _ in range(n)]

    for u, v, travel_time, fuel in reg["edges"]:
        adjacency[u].append((v, travel_time, fuel))

    # State: (node, portal_used, fuel_used). Time is the Dijkstra distance.
    import heapq

    queue = [(0, 0, 0, 0)]  # time, fuel, used-bit, node
    best = {}

    while queue:
        time, fuel, used, node = heapq.heappop(queue)
        state = (node, used, fuel)
        if state in best:
            continue
        best[state] = time

        for nxt, edge_time, edge_fuel in adjacency[node]:
            new_fuel = fuel + edge_fuel
            if new_fuel <= budget:
                heapq.heappush(
                    queue, (time + edge_time, new_fuel, used, nxt)
                )

        if not used and node in portals:
            for nxt in portals:
                if nxt != node:
                    heapq.heappush(queue, (time + 4, fuel, 1, nxt))

    answers = [
        (time, fuel, used)
        for (node, used, fuel), time in best.items()
        if node == n - 1
    ]
    return list(min(answers))


def solve_dispatch_jobs(jobs):
    durations = jobs["durations"]
    deadlines = jobs["deadlines"]
    profits = jobs["profits"]
    best = None

    for mask in range(1 << len(durations)):
        selected = [i for i in range(len(durations)) if mask & (1 << i)]
        selected.sort(key=lambda i: (deadlines[i], i))

        elapsed = 0
        feasible = True
        for i in selected:
            elapsed += durations[i]
            if elapsed > deadlines[i]:
                feasible = False
                break
        if not feasible:
            continue

        profit = sum(profits[i] for i in selected)
        candidate = (profit, elapsed, mask)
        if best is None or (-candidate[0], candidate[1], candidate[2]) < (
            -best[0], best[1], best[2]
        ):
            best = candidate

    return [best[0], best[1], best[2]]


def solve_relief_assignment(problem):
    costs = problem["costs"]
    groups = problem["groups"]
    quota = problem["quota"]
    best = None

    for assignment in itertools.permutations(range(len(costs))):
        group_zero_matches = sum(
            groups[i] == 0 and groups[j] == 0
            for i, j in enumerate(assignment)
        )
        if group_zero_matches != quota:
            continue

        total = sum(costs[i][j] for i, j in enumerate(assignment))
        candidate = (total, assignment)
        if best is None or candidate < best:
            best = candidate

    return [best[0], list(best[1])]


def recover_native_token(payload):
    fuel = solve_fuel_route(payload["register"][0])
    dispatch = solve_dispatch_jobs(payload["register"][1])
    relief = solve_relief_assignment(payload["register"][2])
    results = [fuel, dispatch, relief]
    token = hashlib.sha256(compact_json(results).encode("ascii")).hexdigest()

    print("[initial] fuel route:", fuel)
    print("[initial] dispatch jobs:", dispatch)
    print("[initial] relief assignment:", relief)
    print("[initial] native token:", token)
    return token


# ---------------------------------------------------------------------------
# Note 1 — time-window route with resources, colors and one voucher.
# ---------------------------------------------------------------------------

def solve_note_1(note):
    net = note["evidence"][0]["json"]
    n = len(net["nodes"])
    adjacency = [[] for _ in range(n)]
    for edge in net["edges"]:
        adjacency[int(edge[1][1:])].append(edge)

    colors = sorted({edge[7] for edge in net["edges"]})
    all_color_mask = sum(1 << c for c in colors)
    checkpoints = net["checkpoints"]
    groups = [defaultdict(list) for _ in range(n)]

    # Label: cost, arrival, energy, risk, node-path, voucher-edge-id.
    groups[0][(0, 0, 0, -1)].append(
        (0, 0, 0, 0, ("N00",), None)
    )

    def dominates(a, b):
        # Same node/stage/color state. Earlier arrival and no greater resource
        # use can reproduce every future continuation. If costs tie, preserve
        # the lexicographically better path/voucher tie-break.
        if a[0] > b[0] or a[1] > b[1] or a[2] > b[2] or a[3] > b[3]:
            return False
        if a[0] < b[0]:
            return True
        return (a[4], a[5] or "") <= (b[4], b[5] or "")

    # All links in this register go from a lower node number to a higher one,
    # so node number is a valid topological order.
    for node in range(n):
        for group_key, labels in list(groups[node].items()):
            stage, used, color_mask, last_color = group_key

            for label in labels:
                cost, arrival, energy, risk, path, voucher_id = label

                for edge in adjacency[node]:
                    (edge_id, _from, to_name, toll, duration, edge_energy,
                     edge_risk, color, period, phase, open_span) = edge
                    nxt = int(to_name[1:])

                    new_energy = energy + edge_energy
                    new_risk = risk + edge_risk
                    if new_energy > net["energy"] or new_risk > net["risk"]:
                        continue

                    residue = (arrival - phase) % period
                    wait = 0 if residue < open_span else period - residue
                    new_arrival = arrival + wait + duration
                    if new_arrival > net["deadline"]:
                        continue

                    new_stage = stage
                    if stage == 0 and to_name == checkpoints[0]:
                        new_stage = 1
                    elif stage == 1 and to_name == checkpoints[1]:
                        new_stage = 2

                    may_use_voucher = (
                        not used and stage >= 1 and color == net["permit_color"]
                    )
                    choices = (False, True) if may_use_voucher else (False,)

                    for use_voucher in choices:
                        new_used = int(bool(used or use_voucher))
                        new_voucher_id = edge_id if use_voucher else voucher_id
                        paid_toll = (
                            max(0, toll - net["permit_discount"])
                            if use_voucher else toll
                        )
                        transfer_fee = (
                            net["change_fee"]
                            if last_color != -1 and last_color != color else 0
                        )
                        new_cost = cost + paid_toll + transfer_fee
                        new_mask = color_mask | (1 << color)
                        new_key = (new_stage, new_used, new_mask, color)
                        candidate = (
                            new_cost, new_arrival, new_energy, new_risk,
                            path + (to_name,), new_voucher_id
                        )

                        labels_at_next = groups[nxt][new_key]
                        if any(dominates(old, candidate) for old in labels_at_next):
                            continue
                        labels_at_next[:] = [
                            old for old in labels_at_next
                            if not dominates(candidate, old)
                        ]
                        labels_at_next.append(candidate)

    final_labels = []
    for key, labels in groups[n - 1].items():
        stage, used, color_mask, _last_color = key
        if stage == 2 and used == 1 and color_mask == all_color_mask:
            final_labels.extend(labels)

    best = min(final_labels, key=lambda x: (x[0], x[1], x[4], x[5] or ""))
    cost, arrival, _energy, _risk, path, voucher_id = best
    return ">".join(path) + f"|{voucher_id}|{cost}|{arrival}"


# ---------------------------------------------------------------------------
# Note 2 — recover a fixed-point instrument and identify six false readings.
# ---------------------------------------------------------------------------

def solve_note_2(note):
    sensor = note["evidence"][0]["json"]
    impulses = sensor["impulses"]
    x_lo, x_hi = sensor["initial_x_bounds"]
    v_lo, v_hi = sensor["initial_v_bounds"]
    d_lo, d_hi = sensor["divisors"]

    # Vectorize all possible initial (x, v) pairs for each divisor.
    x0_values = np.repeat(np.arange(x_lo, x_hi + 1, dtype=np.int64),
                          v_hi - v_lo + 1)
    v0_values = np.tile(np.arange(v_lo, v_hi + 1, dtype=np.int64),
                        x_hi - x_lo + 1)

    candidates = []
    for divisor in range(d_lo, d_hi + 1):
        x = x0_values.copy()
        v = v0_values.copy()
        positions = []

        for impulse in impulses:
            v = v + impulse - (x // divisor)
            x = x + v
            positions.append(x.copy())

        valid = np.where(
            (x == sensor["final_position"]) &
            (v >= sensor["final_velocity_bounds"][0]) &
            (v <= sensor["final_velocity_bounds"][1])
        )[0]

        for idx in valid:
            trajectory = [int(row[idx]) for row in positions]
            candidates.append((
                int(x0_values[idx]), int(v0_values[idx]), divisor,
                int(v[idx]), trajectory
            ))

    readings = sensor["readings"]
    needed_matches = len(readings) - sensor["corrupt_count"]
    k_lo, k_hi = sensor["clock_shifts"]
    gain_options = sensor["gain_options"]
    bias_lo, bias_hi = sensor["bias_bounds"]
    solutions = []

    # Position array index zero is the result of the first update. The
    # recorded tick is therefore looked up at index (recorded_tick + k).
    for x0, v0, divisor, final_v, positions in candidates:
        for shift in range(k_lo, k_hi + 1):
            if any(r["tick"] + shift < 0 or
                   r["tick"] + shift >= len(positions) for r in readings):
                continue

            for gain in gain_options:
                residuals = [
                    r["sensor"] - gain * positions[r["tick"] + shift]
                    for r in readings
                ]
                counts = Counter(residuals)

                for bias, matches in counts.items():
                    if matches != needed_matches or not bias_lo <= bias <= bias_hi:
                        continue

                    bad_ticks = sorted(
                        r["tick"] for r in readings
                        if r["sensor"] !=
                        gain * positions[r["tick"] + shift] + bias
                    )
                    if len(bad_ticks) == sensor["corrupt_count"]:
                        solutions.append((
                            x0, v0, divisor, final_v, shift,
                            gain, bias, bad_ticks
                        ))

    assert len(solutions) == 1, f"Expected one instrument solution, got {len(solutions)}"
    x0, v0, divisor, final_v, shift, gain, bias, bad_ticks = solutions[0]
    return (
        f"{x0},{v0},{divisor},{final_v},{shift},{gain},{bias}|"
        + ",".join(map(str, bad_ticks))
    )


# ---------------------------------------------------------------------------
# Note 3 — nonogram with erased run lengths and global count checks.
# ---------------------------------------------------------------------------

def positive_compositions(total, parts):
    if parts == 0:
        return [()] if total == 0 else []
    if total < parts:
        return []
    if parts == 1:
        return [(total,)]
    result = []
    for first in range(1, total - parts + 2):
        for rest in positive_compositions(total - first, parts - 1):
            result.append((first,) + rest)
    return result


def possible_run_lists(clue):
    runs = clue["runs"]
    missing = [i for i, value in enumerate(runs) if value is None]
    remainder = clue["total"] - sum(v for v in runs if v is not None)

    if not missing:
        return [tuple(runs)] if remainder == 0 else []

    result = []
    for values in positive_compositions(remainder, len(missing)):
        completed = list(runs)
        for i, value in zip(missing, values):
            completed[i] = value
        result.append(tuple(completed))
    return result


def line_patterns(length, runs):
    runs = tuple(runs)
    count = len(runs)
    result = []

    def place(run_index, earliest, mask):
        if run_index == count:
            result.append(mask)
            return

        remaining = sum(runs[run_index:]) + max(0, count - run_index - 1)
        latest_start = length - remaining
        for start in range(earliest, latest_start + 1):
            run_mask = ((1 << runs[run_index]) - 1) << start
            place(run_index + 1, start + runs[run_index] + 1,
                  mask | run_mask)

    place(0, 0, 0)
    return result


def make_support(patterns, length):
    all_mask = (1 << len(patterns)) - 1
    support = []
    for position in range(length):
        mask = 0
        bit = 1 << position
        for index, pattern in enumerate(patterns):
            if pattern & bit:
                mask |= 1 << index
        support.append(mask)
    return all_mask, support


def solve_note_3(note):
    puzzle = note["evidence"][0]["json"]
    size = puzzle["size"]
    row_patterns = [
        sorted(set(
            pattern
            for runs in possible_run_lists(clue)
            for pattern in line_patterns(size, runs)
        ))
        for clue in puzzle["rows"]
    ]
    col_patterns = [
        sorted(set(
            pattern
            for runs in possible_run_lists(clue)
            for pattern in line_patterns(size, runs)
        ))
        for clue in puzzle["columns"]
    ]

    row_info = [make_support(p, size) for p in row_patterns]
    col_info = [make_support(p, size) for p in col_patterns]
    row_all = [x[0] for x in row_info]
    row_support = [x[1] for x in row_info]
    col_all = [x[0] for x in col_info]
    col_support = [x[1] for x in col_info]

    def propagate(row_domains, col_domains):
        changed = True
        while changed:
            changed = False

            for r in range(size):
                row_domain = row_domains[r]
                for c in range(size):
                    col_domain = col_domains[c]
                    row_one = bool(row_domain & row_support[r][c])
                    row_zero = bool(row_domain & (row_all[r] ^ row_support[r][c]))
                    col_one = bool(col_domain & col_support[c][r])
                    col_zero = bool(col_domain & (col_all[c] ^ col_support[c][r]))

                    can_one = row_one and col_one
                    can_zero = row_zero and col_zero
                    if not can_one and not can_zero:
                        return False

                    if can_one and not can_zero:
                        new_row = row_domain & row_support[r][c]
                        new_col = col_domain & col_support[c][r]
                    elif can_zero and not can_one:
                        new_row = row_domain & (row_all[r] ^ row_support[r][c])
                        new_col = col_domain & (col_all[c] ^ col_support[c][r])
                    else:
                        continue

                    if not new_row or not new_col:
                        return False
                    if new_row != row_domain:
                        row_domains[r] = new_row
                        row_domain = new_row
                        changed = True
                    if new_col != col_domain:
                        col_domains[c] = new_col
                        changed = True

            # Safe lower/upper bounds for the four quadrants and two diagonals.
            forced_one = [[False] * size for _ in range(size)]
            forced_zero = [[False] * size for _ in range(size)]
            for r in range(size):
                for c in range(size):
                    r1 = bool(row_domains[r] & row_support[r][c])
                    r0 = bool(row_domains[r] & (row_all[r] ^ row_support[r][c]))
                    c1 = bool(col_domains[c] & col_support[c][r])
                    c0 = bool(col_domains[c] & (col_all[c] ^ col_support[c][r]))
                    can_one = r1 and c1
                    can_zero = r0 and c0
                    if not can_one and not can_zero:
                        return False
                    forced_one[r][c] = can_one and not can_zero
                    forced_zero[r][c] = can_zero and not can_one

            quadrants = [
                (0, size // 2, 0, size // 2),
                (0, size // 2, size // 2, size),
                (size // 2, size, 0, size // 2),
                (size // 2, size, size // 2, size),
            ]
            for target, (r0, r1, c0, c1) in zip(puzzle["quadrants"], quadrants):
                minimum = sum(
                    forced_one[r][c]
                    for r in range(r0, r1) for c in range(c0, c1)
                )
                maximum = sum(
                    not forced_zero[r][c]
                    for r in range(r0, r1) for c in range(c0, c1)
                )
                if not minimum <= target <= maximum:
                    return False

            main_min = sum(forced_one[i][i] for i in range(size))
            main_max = sum(not forced_zero[i][i] for i in range(size))
            anti_min = sum(forced_one[i][size - 1 - i] for i in range(size))
            anti_max = sum(not forced_zero[i][size - 1 - i] for i in range(size))
            if not main_min <= puzzle["diagonals"][0] <= main_max:
                return False
            if not anti_min <= puzzle["diagonals"][1] <= anti_max:
                return False

        return True

    solutions = []

    def search(row_domains, col_domains):
        if not propagate(row_domains, col_domains):
            return

        choice = None
        for i, domain in enumerate(row_domains):
            count = domain.bit_count()
            if count > 1 and (choice is None or count < choice[0]):
                choice = (count, "row", i, domain)
        for i, domain in enumerate(col_domains):
            count = domain.bit_count()
            if count > 1 and (choice is None or count < choice[0]):
                choice = (count, "col", i, domain)

        if choice is None:
            board = []
            for r, domain in enumerate(row_domains):
                index = (domain & -domain).bit_length() - 1
                pattern = row_patterns[r][index]
                board.append([1 if pattern & (1 << c) else 0
                              for c in range(size)])
            solutions.append(board)
            return

        _count, kind, index, domain = choice
        remaining = domain
        while remaining:
            bit = remaining & -remaining
            remaining ^= bit
            next_rows = row_domains.copy()
            next_cols = col_domains.copy()
            if kind == "row":
                next_rows[index] = bit
            else:
                next_cols[index] = bit
            search(next_rows, next_cols)
            if len(solutions) > 1:
                return

    search(row_all.copy(), col_all.copy())
    assert len(solutions) == 1, f"Expected one nonogram solution, got {len(solutions)}"
    return "".join(str(bit) for row in solutions[0] for bit in row)


# ---------------------------------------------------------------------------
# Note 4 — assign two ordered jobs to each crew, with shared equipment.
# ---------------------------------------------------------------------------

def solve_note_4(note):
    problem = note["evidence"][0]["json"]
    jobs = problem["jobs"]
    crews = problem["crews"]
    options = []

    for crew_index, crew in enumerate(crews):
        crew_options = []
        for first in range(len(jobs)):
            for second in range(len(jobs)):
                if first == second:
                    continue

                fee1 = problem["fees"][crew_index][first]
                fee2 = problem["fees"][crew_index][second]
                if fee1 is None or fee2 is None:
                    continue

                travel = problem["initial_travel"][crew_index][first]
                start1 = max(jobs[first]["earliest"], crew["ready"] + travel)
                finish1 = start1 + jobs[first]["duration"]
                if finish1 > jobs[first]["latest_finish"]:
                    continue

                transfer = problem["transfer_time"][first][second]
                start2 = max(jobs[second]["earliest"], finish1 + transfer)
                finish2 = start2 + jobs[second]["duration"]
                if finish2 > jobs[second]["latest_finish"]:
                    continue

                intervals = []
                if jobs[first]["equipment"]:
                    intervals.append((start1, finish1))
                if jobs[second]["equipment"]:
                    intervals.append((start2, finish2))

                cost = (
                    fee1 + fee2 + problem["transfer_fee"][first][second]
                    + travel * problem["travel_charge"]
                )
                crew_options.append({
                    "first": first,
                    "second": second,
                    "cost": cost,
                    "intervals": intervals,
                })
        options.append(crew_options)

    min_cost = [min(o["cost"] for o in group) for group in options]
    best = None
    full_mask = (1 << len(jobs)) - 1

    def overlaps(a, b):
        return max(a[0], b[0]) < min(a[1], b[1])

    def search(crew_index, used_jobs, rig_intervals, cost, chosen):
        nonlocal best

        if crew_index == len(crews):
            if used_jobs == full_mask:
                vector = tuple(
                    (o["first"], o["second"]) for o in chosen
                )
                candidate = (cost, vector)
                if best is None or candidate < best:
                    best = candidate
            return

        if best is not None and cost + sum(min_cost[crew_index:]) > best[0]:
            return

        for option in sorted(
            options[crew_index],
            key=lambda o: (o["cost"], o["first"], o["second"])
        ):
            first = option["first"]
            second = option["second"]
            mask = (1 << first) | (1 << second)
            if used_jobs & mask:
                continue

            if any(
                overlaps(new_interval, old_interval)
                for new_interval in option["intervals"]
                for old_interval in rig_intervals
            ):
                continue

            search(
                crew_index + 1,
                used_jobs | mask,
                rig_intervals + option["intervals"],
                cost + option["cost"],
                chosen + [option],
            )

    search(0, 0, [], 0, [])
    cost, vector = best
    parts = [
        f"C{i:02d}:J{a:02d}>J{b:02d}"
        for i, (a, b) in enumerate(vector)
    ]
    return "|".join(parts) + f"|{cost}"


# ---------------------------------------------------------------------------
# Note 5 — 8x8 Latin grid with sum cages.
# ---------------------------------------------------------------------------

def solve_note_5(note):
    puzzle = note["evidence"][0]["json"]
    givens = dict(puzzle["givens"])
    cages = puzzle["cages"]
    cell_to_cage = {}
    for cage_index, cage in enumerate(cages):
        for cell in cage["cells"]:
            cell_to_cage[cell] = cage_index

    cage_cells = [c["cells"] for c in cages]
    targets = [c["sum"] for c in cages]

    row_candidates = []
    for r in range(8):
        fixed = {
            c: givens[r * 8 + c]
            for c in range(8) if r * 8 + c in givens
        }
        row_candidates.append([
            perm for perm in itertools.permutations(range(1, 9))
            if all(perm[c] == value for c, value in fixed.items())
        ])

    row_order = sorted(range(8), key=lambda r: len(row_candidates[r]))
    grid = [None] * 8
    solutions = []

    def search(depth, column_masks, sums, counts):
        if depth == 8:
            if sums == targets:
                solutions.append([list(row) for row in grid])
            return

        row = row_order[depth]
        for permutation in row_candidates[row]:
            new_masks = column_masks.copy()
            valid = True

            for c, value in enumerate(permutation):
                bit = 1 << value
                if new_masks[c] & bit:
                    valid = False
                    break
                new_masks[c] |= bit
            if not valid:
                continue

            new_sums = sums.copy()
            new_counts = counts.copy()
            for c, value in enumerate(permutation):
                cage_index = cell_to_cage[row * 8 + c]
                new_sums[cage_index] += value
                new_counts[cage_index] += 1
                remaining = (
                    len(cage_cells[cage_index]) - new_counts[cage_index]
                )
                target = targets[cage_index]
                if (
                    new_sums[cage_index] > target
                    or new_sums[cage_index] + 8 * remaining < target
                    or new_sums[cage_index] + remaining > target
                ):
                    valid = False
                    break
            if not valid:
                continue

            grid[row] = permutation
            search(depth + 1, new_masks, new_sums, new_counts)
            grid[row] = None
            if len(solutions) > 1:
                return

    search(0, [0] * 8, [0] * len(cages), [0] * len(cages))
    assert len(solutions) == 1, f"Expected one Latin-grid solution, got {len(solutions)}"
    return "".join(str(v) for row in solutions[0] for v in row)


# ---------------------------------------------------------------------------
# Note 6 — robust pair distances and a binary ultrametric hierarchy.
# ---------------------------------------------------------------------------

def solve_note_6(note):
    data = note["evidence"][0]["json"]
    replicates = defaultdict(list)

    for a, b, value in data["replicates"]:
        replicates[tuple(sorted((a, b)))].append(value)

    distances = {}
    for pair, values in replicates.items():
        value, count = Counter(values).most_common(1)[0]
        assert count == 5, f"Pair {pair} did not have a five-vote majority"
        distances[pair] = value

    clusters = {leaf: {leaf} for leaf in data["leaves"]}
    leaf_cluster = {leaf: leaf for leaf in data["leaves"]}
    merges = []

    for height in sorted(set(distances.values())):
        cluster_pairs = set()
        for (a, b), value in distances.items():
            if value != height:
                continue
            ca, cb = leaf_cluster[a], leaf_cluster[b]
            if ca != cb:
                cluster_pairs.add(tuple(sorted((ca, cb))))

        assert len(cluster_pairs) == 1, (
            f"Height {height} did not identify exactly one binary merge"
        )
        ca, cb = next(iter(cluster_pairs))
        merged = clusters.pop(ca) | clusters.pop(cb)
        merges.append((height, sorted(merged)))

        new_id = f"@{len(merges)}"
        clusters[new_id] = merged
        for leaf in merged:
            leaf_cluster[leaf] = new_id

    assert len(clusters) == 1
    return ";".join(
        f"{height}:{','.join(leaves)}" for height, leaves in merges
    )


# ---------------------------------------------------------------------------
# Note 7 — integral minimum-cost flow.
# ---------------------------------------------------------------------------

def solve_note_7(note):
    data = note["evidence"][0]["json"]
    graph = nx.DiGraph()
    sink = data["nodes"] - 1

    for node in range(data["nodes"]):
        demand = -data["demand"] if node == 0 else (
            data["demand"] if node == sink else 0
        )
        graph.add_node(node, demand=demand)

    for edge_id, u, v, capacity, unit_cost in data["edges"]:
        graph.add_edge(
            u, v, capacity=capacity, weight=unit_cost, edge_id=edge_id
        )

    total_cost, flow = nx.network_simplex(graph)
    positive = sorted(
        (graph[u][v]["edge_id"], amount)
        for u, outgoing in flow.items()
        for v, amount in outgoing.items()
        if amount > 0
    )
    return str(total_cost) + "|" + ",".join(
        f"{edge_id}:{amount}" for edge_id, amount in positive
    )


# ---------------------------------------------------------------------------
# Note 8 — exact multidimensional subset selection with class quotas.
# ---------------------------------------------------------------------------

def solve_note_8(note):
    data = note["evidence"][0]["json"]
    items = data["items"]
    by_class = {
        cls: [item for item in items if item["class"] == cls]
        for cls in range(len(data["class_counts"]))
    }

    choices = [
        list(itertools.combinations(
            by_class[cls], data["class_counts"][cls]
        ))
        for cls in range(len(data["class_counts"]))
    ]

    answers = []
    for class_selection in itertools.product(*choices):
        selected = [
            item for group in class_selection for item in group
        ]
        if sum(item["mass"] for item in selected) != data["total_mass"]:
            continue
        if sum(item["flux"] for item in selected) != data["total_flux"]:
            continue
        answers.append(sorted(item["id"] for item in selected))

    assert len(answers) == 1, f"Expected one inventory subset, got {len(answers)}"
    return ",".join(answers[0])


# ---------------------------------------------------------------------------
# Note 9 — recover a signed permutation/offset transform and match records.
# ---------------------------------------------------------------------------

def solve_note_9(note):
    left = note["evidence"][0]["json"]["records"]
    right_data = note["evidence"][1]["json"]
    right = right_data["records"]
    calibration = right_data["calibration"]

    left_cal = np.array([pair[0] for pair in calibration], dtype=int)
    right_cal = np.array([pair[1] for pair in calibration], dtype=int)

    permutation = []
    signs = []
    offsets = []

    for output_axis in range(5):
        candidates = []
        for input_axis in range(5):
            for sign in (-1, 1):
                differences = (
                    right_cal[:, output_axis] -
                    sign * left_cal[:, input_axis]
                )
                offset, votes = Counter(differences.tolist()).most_common(1)[0]
                candidates.append((votes, input_axis, sign, int(offset)))

        votes, input_axis, sign, offset = max(candidates)
        assert votes >= len(calibration) - right_data["calibration_faults"]
        permutation.append(input_axis)
        signs.append(sign)
        offsets.append(offset)

    assert len(set(permutation)) == 5

    transformed = {}
    for record in left:
        transformed[record["id"]] = [
            signs[j] * record["signature"][permutation[j]] + offsets[j]
            for j in range(5)
        ]

    pairs = []
    for record in right:
        matches = []
        for left_id, signature in transformed.items():
            agreement = sum(
                a == b for a, b in zip(signature, record["signature"])
            )
            if agreement >= 5 - right_data["record_faults_per_signature"]:
                matches.append((left_id, agreement))
        assert len(matches) == 1, (
            f"Right record {record['id']} has {len(matches)} possible matches"
        )
        pairs.append((matches[0][0], record["id"]))

    assert len({left_id for left_id, _ in pairs}) == len(left)
    assert len({right_id for _, right_id in pairs}) == len(right)
    return ",".join(
        f"{left_id}:{right_id}" for left_id, right_id in sorted(pairs)
    )


# ---------------------------------------------------------------------------
# Note 10 — quadratic assignment with a branch-and-bound lower bound.
# ---------------------------------------------------------------------------

def solve_note_10(note):
    data = note["evidence"][0]["json"]
    n = len(data["placement"])
    placement = data["placement"]
    interaction = data["interaction"]
    distance = data["distance"]
    big = 10**12

    assert all(
        interaction[i][j] >= 0
        for i in range(n) for j in range(n)
    ), "This lower bound assumes nonnegative interaction costs"

    def lower_bound(assignment, used_sites, partial_cost):
        remaining = [i for i, site in enumerate(assignment) if site < 0]
        available = [s for s in range(n) if not (used_sites & (1 << s))]
        if not remaining:
            return partial_cost

        matrix = np.full((len(remaining), len(available)), big, dtype=np.int64)
        for ri, instrument in enumerate(remaining):
            for si, site in enumerate(available):
                base = placement[instrument][site]
                if base is None:
                    continue
                extra = sum(
                    interaction[instrument][j] * distance[site][assigned_site]
                    for j, assigned_site in enumerate(assignment)
                    if assigned_site >= 0
                )
                matrix[ri, si] = base + extra

        rows, cols = linear_sum_assignment(matrix)
        selected = matrix[rows, cols]
        if np.any(selected >= big // 2):
            return math.inf
        return partial_cost + int(selected.sum())

    best = None

    def search(assignment, used_sites, partial_cost):
        nonlocal best

        bound = lower_bound(assignment, used_sites, partial_cost)
        if best is not None and bound > best[0]:
            return

        if all(site >= 0 for site in assignment):
            candidate = (partial_cost, tuple(assignment))
            if best is None or candidate < best:
                best = candidate
            return

        remaining = [i for i, site in enumerate(assignment) if site < 0]
        available = [s for s in range(n) if not (used_sites & (1 << s))]

        def allowed_sites(instrument):
            return [
                site for site in available
                if placement[instrument][site] is not None
            ]

        instrument = min(
            remaining,
            key=lambda i: (
                len(allowed_sites(i)),
                -sum(interaction[i][j] for j in remaining if j != i),
                i,
            ),
        )

        candidates = []
        for site in allowed_sites(instrument):
            added = placement[instrument][site] + sum(
                interaction[instrument][j] * distance[site][assignment[j]]
                for j in range(n) if assignment[j] >= 0
            )
            candidates.append((added, site))

        for added, site in sorted(candidates):
            assignment[instrument] = site
            search(
                assignment,
                used_sites | (1 << site),
                partial_cost + added,
            )
            assignment[instrument] = -1

    search([-1] * n, 0, 0)
    cost, assignment = best
    return ",".join(map(str, assignment)) + f"|{cost}"


# ---------------------------------------------------------------------------
# Note 11 — minimum bin packing with incompatibility constraints.
# ---------------------------------------------------------------------------

def solve_note_11(note):
    data = note["evidence"][0]["json"]
    weights = data["weights"]
    capacity = data["capacity"]
    n = len(weights)
    incompatible = {
        tuple(sorted(pair)) for pair in data["incompatibilities"]
    }

    by_first = {i: [] for i in range(n)}
    for mask in range(1, 1 << n):
        indices = tuple(i for i in range(n) if mask & (1 << i))
        if sum(weights[i] for i in indices) > capacity:
            continue
        if any(
            (a, b) in incompatible
            for pos, a in enumerate(indices)
            for b in indices[pos + 1:]
        ):
            continue
        by_first[indices[0]].append((mask, indices))

    for options in by_first.values():
        options.sort(key=lambda item: item[1])

    full_mask = (1 << n) - 1

    @lru_cache(None)
    def minimum_bins(remaining):
        if remaining == 0:
            return 0
        first = (remaining & -remaining).bit_length() - 1
        best_count = n + 1
        for mask, _indices in by_first[first]:
            if mask & remaining == mask:
                best_count = min(
                    best_count, 1 + minimum_bins(remaining ^ mask)
                )
        return best_count

    groups = []
    remaining = full_mask
    while remaining:
        first = (remaining & -remaining).bit_length() - 1
        choices = [
            (mask, indices)
            for mask, indices in by_first[first]
            if mask & remaining == mask
            and 1 + minimum_bins(remaining ^ mask) == minimum_bins(remaining)
        ]
        mask, indices = choices[0]
        groups.append(indices)
        remaining ^= mask

    return str(len(groups)) + "|" + ";".join(
        ",".join(map(str, group)) for group in groups
    )


# ---------------------------------------------------------------------------
# Note 12 — exact balanced graph cut with overlapping group quotas.
# ---------------------------------------------------------------------------

def solve_note_12(note):
    data = note["evidence"][0]["json"]
    n = data["vertices"]
    left_size = data["left_size"]
    best = None

    for rest in itertools.combinations(range(1, n), left_size - 1):
        left = (0,) + rest
        left_set = set(left)

        if any(
            sum(vertex in left_set for vertex in quota["vertices"])
            != quota["left_count"]
            for quota in data["quotas"]
        ):
            continue

        cut_cost = sum(
            weight for a, b, weight in data["edges"]
            if (a in left_set) != (b in left_set)
        )
        candidate = (cut_cost, left)
        if best is None or candidate < best:
            best = candidate

    cost, left = best
    return str(cost) + "|" + ",".join(map(str, left))


# ---------------------------------------------------------------------------
# Note 13 — minimum-weight triangulation of a convex polygon.
# ---------------------------------------------------------------------------

def solve_note_13(note):
    data = note["evidence"][0]["json"]
    n = data["vertices"]
    weights = data["diagonal_cost"]
    dp = [[None] * n for _ in range(n)]

    for i in range(n - 1):
        dp[i][i + 1] = (0, ())

    def is_boundary(a, b):
        return abs(a - b) == 1 or (a == 0 and b == n - 1)

    for gap in range(2, n):
        for i in range(n - gap):
            j = i + gap
            best = None

            for k in range(i + 1, j):
                left_cost, left_diagonals = dp[i][k]
                right_cost, right_diagonals = dp[k][j]
                added = []
                added_cost = 0

                for a, b in ((i, k), (k, j)):
                    if not is_boundary(a, b):
                        edge = tuple(sorted((a, b)))
                        added.append(edge)
                        added_cost += weights[edge[0]][edge[1]]

                diagonals = tuple(sorted(
                    left_diagonals + right_diagonals + tuple(added)
                ))
                candidate = (
                    left_cost + right_cost + added_cost,
                    diagonals,
                )
                if best is None or candidate < best:
                    best = candidate

            dp[i][j] = best

    cost, diagonals = dp[0][n - 1]
    return str(cost) + "|" + ",".join(
        f"{a}-{b}" for a, b in diagonals
    )


# ---------------------------------------------------------------------------
# Note 14 — weighted CYK parsing with lexicographic tree tie-breaking.
# ---------------------------------------------------------------------------

def solve_note_14(note):
    data = note["evidence"][0]["json"]
    symbols = data["symbols"]
    terminals = data["terminals"]
    leaf_costs = data["leaf_costs"]
    rules_by_parent = defaultdict(list)

    for parent, left, right, cost in data["rules"]:
        rules_by_parent[parent].append((left, right, cost))

    length = len(terminals)
    dp = {}

    for i, terminal in enumerate(terminals):
        for symbol in symbols:
            dp[(i, i + 1, symbol)] = (
                leaf_costs[symbol][terminal],
                f"{symbol}({terminal})",
            )

    for span in range(2, length + 1):
        for start in range(length - span + 1):
            end = start + span
            for parent in symbols:
                best = None
                for left_symbol, right_symbol, rule_cost in rules_by_parent[parent]:
                    for split in range(start + 1, end):
                        left = dp.get((start, split, left_symbol))
                        right = dp.get((split, end, right_symbol))
                        if left is None or right is None:
                            continue
                        candidate = (
                            left[0] + right[0] + rule_cost,
                            f"{parent}({left[1]},{right[1]})",
                        )
                        if best is None or candidate < best:
                            best = candidate
                if best is not None:
                    dp[(start, end, parent)] = best

    cost, tree = dp[(0, length, data["root"])]
    return str(cost) + "|" + tree


# ---------------------------------------------------------------------------
# Note 15 — three-dimensional 0/1 knapsack by meet-in-the-middle.
# ---------------------------------------------------------------------------

def solve_note_15(note):
    data = note["evidence"][0]["json"]
    items = data["items"]
    budgets = data["budgets"]
    assert [x["id"] for x in items] == sorted(x["id"] for x in items)

    def enumerate_half(subset, offset):
        result = []
        for mask in range(1 << len(subset)):
            costs = [0, 0, 0]
            value = 0
            indices = []
            for i, item in enumerate(subset):
                if mask & (1 << i):
                    for axis in range(3):
                        costs[axis] += item["costs"][axis]
                    value += item["value"]
                    indices.append(offset + i)
            result.append((tuple(costs), value, tuple(indices)))
        return result

    middle = len(items) // 2
    left = enumerate_half(items[:middle], 0)
    right = enumerate_half(items[middle:], middle)

    best = None
    for left_costs, left_value, left_ids in left:
        if any(left_costs[i] > budgets[i] for i in range(3)):
            continue
        remaining = [budgets[i] - left_costs[i] for i in range(3)]

        for right_costs, right_value, right_ids in right:
            if all(right_costs[i] <= remaining[i] for i in range(3)):
                indices = left_ids + right_ids
                candidate = (left_value + right_value, indices)
                if (
                    best is None
                    or candidate[0] > best[0]
                    or (candidate[0] == best[0] and candidate[1] < best[1])
                ):
                    best = candidate

    value, indices = best
    selected_ids = [items[i]["id"] for i in indices]
    return str(value) + "|" + ",".join(selected_ids)


# ---------------------------------------------------------------------------
# Note 16 — recover an unknown permutation of mixed-radix digits.
# ---------------------------------------------------------------------------

def mixed_radix_digits(value, bases):
    digits = []
    for base in bases:
        digits.append(value % base)
        value //= base
    return digits


def solve_note_16(note):
    data = note["evidence"][0]["json"]
    bases = data["bases"]
    probes = data["probes"]

    true_digits = np.array([
        mixed_radix_digits(number, bases) for number, _exported in probes
    ], dtype=int)
    exported_digits = np.array([
        exported for _number, exported in probes
    ], dtype=int)

    permutation = []
    for output_slot in range(len(bases)):
        matches = [
            canonical_index
            for canonical_index in range(len(bases))
            if np.array_equal(
                exported_digits[:, output_slot],
                true_digits[:, canonical_index],
            )
        ]
        assert len(matches) == 1
        permutation.append(matches[0])

    assert len(set(permutation)) == len(bases)

    canonical_target = [None] * len(bases)
    for output_slot, canonical_index in enumerate(permutation):
        canonical_target[canonical_index] = data["target"][output_slot]

    value = 0
    multiplier = 1
    for digit, base in zip(canonical_target, bases):
        value += digit * multiplier
        multiplier *= base

    digest = hashlib.sha256(str(value).encode("ascii")).hexdigest()
    assert digest == data["answer_sha256"]
    return str(value)


# ---------------------------------------------------------------------------
# Note 17 — infer a reversible bytecode VM and undo its main program.
# ---------------------------------------------------------------------------

VM_OPERATIONS = ("XOR", "ADD", "ROL", "SWAP", "MIX", "MUL", "XORMIX")


def apply_vm_instruction(registers, instruction, operation):
    _opcode, a, b = instruction

    if operation == "XOR":
        registers[a] ^= b
    elif operation == "ADD":
        registers[a] = (registers[a] + b) & 0xFF
    elif operation == "ROL":
        value = registers[a]
        shift = b % 8
        registers[a] = ((value << shift) | (value >> (8 - shift if shift else 8))) & 0xFF
    elif operation == "SWAP":
        registers[a], registers[b] = registers[b], registers[a]
    elif operation == "MIX":
        registers[a] = (registers[a] + registers[b]) & 0xFF
    elif operation == "MUL":
        registers[a] = (registers[a] * (b | 1)) & 0xFF
    elif operation == "XORMIX":
        registers[a] ^= registers[b]
    else:
        raise ValueError(operation)


def invert_vm_instruction(registers, instruction, operation):
    _opcode, a, b = instruction

    if operation == "XOR":
        registers[a] ^= b
    elif operation == "ADD":
        registers[a] = (registers[a] - b) & 0xFF
    elif operation == "ROL":
        value = registers[a]
        shift = b % 8
        registers[a] = ((value >> shift) | (value << (8 - shift if shift else 8))) & 0xFF
    elif operation == "SWAP":
        registers[a], registers[b] = registers[b], registers[a]
    elif operation == "MIX":
        registers[a] = (registers[a] - registers[b]) & 0xFF
    elif operation == "MUL":
        registers[a] = (registers[a] * pow(b | 1, -1, 256)) & 0xFF
    elif operation == "XORMIX":
        registers[a] ^= registers[b]
    else:
        raise ValueError(operation)


def solve_note_17(note):
    calibration = note["evidence"][0]["json"]
    program = note["evidence"][1]["json"]
    traces = calibration["compound_traces"]
    opcodes = sorted({
        instruction[0]
        for trace in traces
        for instruction in trace["instructions"]
    } | {instruction[0] for instruction in program["instructions"]})

    exported_after = np.array([
        list(bytes.fromhex(trace["exported_after"])) for trace in traces
    ], dtype=np.uint8)

    solutions = []
    for operation_order in itertools.permutations(VM_OPERATIONS):
        mapping = dict(zip(opcodes, operation_order))
        simulated = []

        for trace in traces:
            registers = list(bytes.fromhex(trace["before"]))
            for instruction in trace["instructions"]:
                apply_vm_instruction(
                    registers, instruction, mapping[instruction[0]]
                )
            simulated.append(registers)

        simulated = np.array(simulated, dtype=np.uint8)
        export_permutation = []
        valid = True

        for slot in range(20):
            candidates = [
                index for index in range(20)
                if simulated[0, index] == exported_after[0, slot]
                and np.array_equal(simulated[:, index], exported_after[:, slot])
            ]
            if len(candidates) != 1:
                valid = False
                break
            export_permutation.append(candidates[0])

        if valid and len(set(export_permutation)) == 20:
            solutions.append((mapping, export_permutation))

    assert len(solutions) == 1, f"Expected one VM mapping, got {len(solutions)}"
    mapping, export_permutation = solutions[0]

    exported_terminal = bytes.fromhex(program["exported_terminal"])
    registers = [0] * 20
    for slot, canonical_index in enumerate(export_permutation):
        registers[canonical_index] = exported_terminal[slot]

    for instruction in reversed(program["instructions"]):
        invert_vm_instruction(
            registers, instruction, mapping[instruction[0]]
        )

    initial_hex = bytes(registers).hex()

    # Forward replay is a useful independent check on the inverse.
    check = list(bytes.fromhex(initial_hex))
    for instruction in program["instructions"]:
        apply_vm_instruction(check, instruction, mapping[instruction[0]])
    exported_check = bytes(check[index] for index in export_permutation)
    assert exported_check.hex() == program["exported_terminal"]

    permutation_text = ",".join(map(str, export_permutation))
    mapping_text = ",".join(
        f"{opcode}:{mapping[opcode]}" for opcode in opcodes
    )
    return initial_hex + "|" + permutation_text + "|" + mapping_text


# ---------------------------------------------------------------------------
# Note 18 — robustly identify a causal filter, undo its circular output.
# ---------------------------------------------------------------------------

def solve_note_18(note):
    calibration = note["evidence"][0]["json"]
    ring = note["evidence"][1]["json"]
    trials = calibration["trials"]

    # The newest coefficient is fixed at one. The remaining eight
    # coefficients plus the bias are nine unknowns, so nine clean trials
    # determine them. RANSAC rejects the nine altered readings.
    matrix = np.array([
        [*stimulus[1:], 1] for stimulus, _reading in trials
    ], dtype=float)
    target = np.array([
        reading - stimulus[0] for stimulus, reading in trials
    ], dtype=float)

    rng = np.random.default_rng(12345)
    model = None

    for _ in range(10000):
        sample = rng.choice(len(trials), 9, replace=False)
        sample_matrix = matrix[sample]
        if abs(np.linalg.det(sample_matrix)) < 1e-6:
            continue

        estimate = np.linalg.solve(sample_matrix, target[sample])
        rounded = np.rint(estimate).astype(int)
        if np.max(np.abs(estimate - rounded)) > 1e-6:
            continue

        coefficients = [1] + rounded[:8].tolist()
        bias = int(rounded[8])
        c_lo, c_hi = calibration["coefficient_range"]
        b_lo, b_hi = calibration["bias_range"]
        if any(c < c_lo or c > c_hi for c in coefficients):
            continue
        if not b_lo <= bias <= b_hi:
            continue

        errors = [
            sum(coefficients[i] * stimulus[i] for i in range(9))
            + bias - reading
            for stimulus, reading in trials
        ]
        if sum(error != 0 for error in errors) == calibration["faults"]:
            model = (coefficients, bias)
            break

    assert model is not None, "Could not recover the filter from calibration"
    coefficients, bias = model

    history = ring["history_oldest_first"]
    samples = ring["samples"]
    message = None

    for rotation in range(len(samples)):
        chronological = samples[rotation:] + samples[:rotation]
        decoded = []
        valid = True

        for i, output in enumerate(chronological):
            previous = history + decoded
            value = output - bias - sum(
                coefficients[k] * previous[len(history) + i - k]
                for k in range(1, 9)
            )
            if not 0 <= value <= 255:
                valid = False
                break
            decoded.append(value)

        if not valid:
            continue

        candidate = bytes(decoded)
        if (zlib.crc32(candidate) & 0xFFFFFFFF) == ring["message_crc32"]:
            message = candidate.decode("ascii")
            break

    assert message is not None, "No circular rotation passed the message CRC"
    return message + "|" + ",".join(map(str, coefficients + [bias]))


# ---------------------------------------------------------------------------
# Note 19 — find the one constant-acceleration trajectory seen in every frame.
# ---------------------------------------------------------------------------

def solve_note_19(note):
    data = note["evidence"][0]["json"]
    x0, y0 = data["anchored_position"]
    ticks = [frame["tick"] for frame in data["frames"]]
    point_sets = [set(map(tuple, frame["points"])) for frame in data["frames"]]
    v_lo, v_hi = data["velocity_bounds"]
    a_lo, a_hi = data["acceleration_bounds"]

    axis_parameters = [
        (velocity, acceleration)
        for velocity in range(v_lo, v_hi + 1)
        for acceleration in range(a_lo, a_hi + 1)
    ]

    solutions = []
    for vx, ax in axis_parameters:
        xs = [
            x0 + vx * t + ax * t * (t - 1) // 2
            for t in ticks
        ]
        for vy, ay in axis_parameters:
            ys = [
                y0 + vy * t + ay * t * (t - 1) // 2
                for t in ticks
            ]
            if all(
                (xs[i], ys[i]) in point_sets[i]
                for i in range(len(ticks))
            ):
                solutions.append((vx, vy, ax, ay, list(zip(xs, ys))))

    assert len(solutions) == 1, f"Expected one trajectory, got {len(solutions)}"
    vx, vy, ax, ay, coordinates = solutions[0]
    parameters = [x0, y0, vx, vy, ax, ay]
    return (
        ",".join(map(str, parameters)) + "|"
        + ";".join(f"{x},{y}" for x, y in coordinates)
    )


# ---------------------------------------------------------------------------
# Note 20 — exact job-shop dispatch search with a safe makespan bound.
# ---------------------------------------------------------------------------

def solve_note_20(note):
    data = note["evidence"][0]["json"]
    jobs = data["jobs"]
    machine_count = data["machines"]
    job_count = len(jobs)

    machines = [[op[0] for op in job] for job in jobs]
    durations = [[op[1] for op in job] for job in jobs]
    remaining_job = [
        [sum(durations[j][k:]) for k in range(4)]
        for j in range(job_count)
    ]

    best = None
    visited = set()

    def search(done, job_ready, machine_ready, path):
        nonlocal best

        state = (done, job_ready, machine_ready)
        if state in visited:
            return
        visited.add(state)

        if sum(done) == sum(len(job) for job in jobs):
            makespan = max(max(job_ready), max(machine_ready))
            if best is None or makespan < best[0]:
                # Choices are explored in ascending job order, so the first
                # sequence with a given makespan is its lexicographically
                # smallest representative.
                best = (makespan, tuple(path))
            return

        if best is not None:
            lower_bound = max(max(machine_ready), max(
                job_ready[j] + remaining_job[j][done[j]]
                for j in range(job_count)
            ))

            remaining_machine_work = [0] * machine_count
            for j in range(job_count):
                for k in range(done[j], len(jobs[j])):
                    remaining_machine_work[machines[j][k]] += durations[j][k]

            lower_bound = max(
                lower_bound,
                *(
                    machine_ready[m] + remaining_machine_work[m]
                    for m in range(machine_count)
                )
            )

            if lower_bound >= best[0]:
                return

        for job_index in range(job_count):
            operation_index = done[job_index]
            if operation_index >= len(jobs[job_index]):
                continue

            machine = machines[job_index][operation_index]
            duration = durations[job_index][operation_index]
            finish = max(
                job_ready[job_index], machine_ready[machine]
            ) + duration

            next_done = list(done)
            next_done[job_index] += 1
            next_job_ready = list(job_ready)
            next_job_ready[job_index] = finish
            next_machine_ready = list(machine_ready)
            next_machine_ready[machine] = finish

            search(
                tuple(next_done),
                tuple(next_job_ready),
                tuple(next_machine_ready),
                path + [job_index],
            )

    search(
        (0,) * job_count,
        (0,) * job_count,
        (0,) * machine_count,
        [],
    )
    makespan, sequence = best
    return str(makespan) + "|" + ",".join(map(str, sequence))


SOLVERS = {
    1: solve_note_1,
    2: solve_note_2,
    3: solve_note_3,
    4: solve_note_4,
    5: solve_note_5,
    6: solve_note_6,
    7: solve_note_7,
    8: solve_note_8,
    9: solve_note_9,
    10: solve_note_10,
    11: solve_note_11,
    12: solve_note_12,
    13: solve_note_13,
    14: solve_note_14,
    15: solve_note_15,
    16: solve_note_16,
    17: solve_note_17,
    18: solve_note_18,
    19: solve_note_19,
    20: solve_note_20,
}


def main(filename="The_Reservoir_Crossing.txt"):
    with open(filename, "r", encoding="utf-8") as handle:
        payload = json.load(handle)

    previous_answer = recover_native_token(payload)
    salt = bytes.fromhex(payload["notebook"]["salt"])
    pages = payload["notebook"]["pages"]

    assert len(pages) == 21
    for number in range(1, 21):
        plaintext = decrypt_page(pages[number - 1], previous_answer, salt)
        note = json.loads(plaintext)
        answer = SOLVERS[number](note)
        print(f"[page {number:02d}] {answer}")
        previous_answer = answer

    final_plaintext = decrypt_page(pages[20], previous_answer, salt)
    flag = final_plaintext.decode("utf-8")
    print("\nRecovered flag:", flag)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "The_Reservoir_Crossing.txt")
