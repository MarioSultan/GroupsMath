"""Hasse diagram (subgroup lattice) drawing for GroupsMath.

Layered (Sugiyama) method:
  1. One level for each subgroup order.
  2. Edges that skip levels go through dummy points that reserve room.
  3. Each level is reordered to reduce crossings (heuristic).
  4. x positions are chosen to keep the lines as vertical as possible.
"""
import random

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties

# Sizes in inches
_BOX_H = 0.46
_MIN_W = 0.62
_PAD_W = 0.26
_GAP_X = 0.28
_DUMMY_W = 0.04
_MARGIN = 0.35


def _cover_edges(sets):
    """Pairs (i, j) such that H_j covers H_i. `sets` must be sorted by size."""
    n = len(sets)
    above = [{j for j in range(n) if sets[i] < sets[j]} for i in range(n)]
    edges = []
    for i in range(n):
        indirect = set()
        for k in above[i]:
            indirect |= above[k]
        edges += [(i, j) for j in sorted(above[i] - indirect)]
    return edges


def _crossings(layers, down):
    """Total number of crossings between consecutive levels."""
    total = 0
    for low, high in zip(layers, layers[1:]):
        pos = {v: i for i, v in enumerate(low)}
        seen = []
        for v in high:
            ends = [pos[u] for u in down[v]]
            total += sum(1 for p in ends for q in seen if q > p)
            seen += ends
    return total


def _pair_cost(a, b, neigh, pos):
    """Crossings between the edges of a and b if a is left of b."""
    return sum(1 for p in neigh[a] for q in neigh[b] if pos[p] > pos[q])


def _transpose(layers, down, up):
    """Swaps neighbours as long as that removes crossings."""
    improved = True
    while improved:
        improved = False
        for level, layer in enumerate(layers):
            below = {v: i for i, v in enumerate(layers[level - 1])} if level else {}
            over = ({v: i for i, v in enumerate(layers[level + 1])}
                    if level + 1 < len(layers) else {})
            for k in range(len(layer) - 1):
                a, b = layer[k], layer[k + 1]
                now = _pair_cost(a, b, down, below) + _pair_cost(a, b, up, over)
                new = _pair_cost(b, a, down, below) + _pair_cost(b, a, up, over)
                if new < now:
                    layer[k], layer[k + 1] = b, a
                    improved = True


def _sweep(layers, neigh, levels):
    """Sorts each level by the barycentre of its neighbours in the previous one."""
    step = 1 if levels.step > 0 else -1
    for level in levels:
        ref = {v: i for i, v in enumerate(layers[level - step])}
        own = {v: i for i, v in enumerate(layers[level])}
        layers[level].sort(
            key=lambda v: sum(ref[u] for u in neigh[v]) / len(neigh[v])
            if neigh[v] else own[v])


def _orderings(layers, down, up, restarts, rng):
    """Returns the orderings found with the fewest crossings."""
    best, found = None, []
    for attempt in range(restarts):
        trial = [list(layer) for layer in layers]
        if attempt:
            for layer in trial:
                rng.shuffle(layer)
        for _ in range(8):
            _sweep(trial, down, range(1, len(trial)))
            _transpose(trial, down, up)
            _sweep(trial, up, range(len(trial) - 2, -1, -1))
            _transpose(trial, down, up)
            c = _crossings(trial, down)
            if best is None or c < best:
                best, found = c, []
            if c == best and len(found) < 25:
                found.append([list(layer) for layer in trial])
    return found


def _place(desired, weights, seps):
    """Positions closest to `desired` that keep the order and the minimum
    separations (isotonic regression, PAVA algorithm)."""
    offsets = [0.0]
    for s in seps:
        offsets.append(offsets[-1] + s)
    blocks = []  # [mean, weight, number of items]
    for d, w, o in zip(desired, weights, offsets):
        blocks.append([d - o, w, 1])
        while len(blocks) > 1 and blocks[-2][0] > blocks[-1][0]:
            m2, w2, n2 = blocks.pop()
            m1, w1, n1 = blocks.pop()
            blocks.append([(m1 * w1 + m2 * w2) / (w1 + w2), w1 + w2, n1 + n2])
    means = [m for m, _, n in blocks for _ in range(n)]
    return [m + o for m, o in zip(means, offsets)]


def _coordinates(layers, down, up, width, dummies, iterations=200):
    """x coordinate of every node."""
    x, seps = {}, []
    for layer in layers:
        s = [(width[a] + width[b]) / 2
             + (_GAP_X / 2 if a in dummies or b in dummies else _GAP_X)
             for a, b in zip(layer, layer[1:])]
        seps.append(s)
        pos = [0.0]
        for d in s:
            pos.append(pos[-1] + d)
        x.update({v: p - pos[-1] / 2 for v, p in zip(layer, pos)})

    order = list(range(len(layers)))
    for it in range(iterations):
        for level in (order if it % 2 == 0 else order[::-1]):
            layer = layers[level]
            desired, weights = [], []
            for v in layer:
                total = acc = 0.0
                for u in down[v] + up[v]:
                    # Segments between dummy points should stay straight
                    w = 8.0 if (u in dummies and v in dummies) else 1.0
                    acc += w * x[u]
                    total += w
                desired.append(acc / total if total else x[v])
                weights.append(total or 0.1)
            x.update(zip(layer, _place(desired, weights, seps[level])))
    return x


def _hits(p, q, box, pad=0.07):
    """Does segment p-q cross the box (x0, y0, x1, y1)? (Liang-Barsky)"""
    t0, t1 = 0.0, 1.0
    for axis in (0, 1):
        lo, hi = box[axis] - pad, box[axis + 2] + pad
        d = q[axis] - p[axis]
        if d == 0:
            if not lo < p[axis] < hi:
                return False
            continue
        a, b = sorted(((lo - p[axis]) / d, (hi - p[axis]) / d))
        t0, t1 = max(t0, a), min(t1, b)
    return t0 < t1


def _straighten(points, boxes):
    """Removes bends: joins each point to the farthest one with a clear view."""
    path, i = [points[0]], 0
    while i < len(points) - 1:
        j = len(points) - 1
        while j > i + 1 and any(_hits(points[i], points[j], b) for b in boxes):
            j -= 1
        path.append(points[j])
        i = j
    return path


def _text_width(label, size):
    """Text width in inches (supports mathtext between $...$)."""
    path = TextPath((0, 0), label, size=size, prop=FontProperties(size=size))
    return path.get_extents().width / 72


def draw_hasse(group, title="", color="#2A646E", fontsize=12,
               highlight_normal=True, restarts=40, max_size=(16, 10)):
    """Draws the Hasse diagram of the subgroups of `group` (CayleyGroup)."""
    from groupsmath.structure import structure_description

    # --- Subgroups (computed only once) ---
    unique = {frozenset(s._indices): s for s in group.subgroups()}
    sets = sorted(unique, key=lambda s: (len(s), sorted(s)))
    subs = [unique[s] for s in sets]
    n = len(subs)
    labels = [str(structure_description(s.subgroup)) for s in subs]

    # --- Levels and dummy points ---
    orders = sorted({len(s) for s in sets})
    level = {i: orders.index(len(sets[i])) for i in range(n)}
    layers = [[i for i in range(n) if level[i] == k] for k in range(len(orders))]

    down = {i: [] for i in range(n)}
    up = {i: [] for i in range(n)}
    chains, dummies, new_id = [], set(), n
    for i, j in _cover_edges(sets):
        chain = [i]
        for k in range(level[i] + 1, level[j]):
            layers[k].append(new_id)
            down[new_id], up[new_id] = [], []
            dummies.add(new_id)
            chain.append(new_id)
            new_id += 1
        chain.append(j)
        for a, b in zip(chain, chain[1:]):
            up[a].append(b)
            down[b].append(a)
        chains.append(chain)

    width = {i: max(_MIN_W, _text_width(labels[i], fontsize) + _PAD_W)
             for i in range(n)}
    width.update({d: _DUMMY_W for d in dummies})

    # --- Among the orderings with fewest crossings, the most vertical ---
    best = None
    for candidate in _orderings(layers, down, up, restarts, random.Random(0)):
        xs = _coordinates(candidate, down, up, width, dummies)
        slant = sum(abs(xs[a] - xs[b]) for a in up for b in up[a])
        if best is None or slant < best[0]:
            best = (slant, xs)
    x = best[1]

    # --- Vertical spacing: the wider the diagram, the more room ---
    left = min(x[v] - width[v] / 2 for v in x) - _MARGIN
    right = max(x[v] + width[v] / 2 for v in x) + _MARGIN
    total_w = right - left
    gap_y = min(1.8, max(0.75, 0.16 * total_w))
    y = {v: k * (_BOX_H + gap_y) for k, layer in enumerate(layers) for v in layer}
    bottom = -_BOX_H / 2 - _MARGIN
    top = max(y.values()) + _BOX_H / 2 + _MARGIN + (0.45 if title else 0)
    total_h = top - bottom

    # --- Drawing (1 unit = 1 inch before scaling) ---
    scale = min(1.0, max_size[0] / total_w, max_size[1] / total_h)
    fig = plt.figure(figsize=(total_w * scale, total_h * scale))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(left, right)
    ax.set_ylim(bottom, top)
    ax.set_aspect("equal")
    ax.axis("off")

    lines, patches, texts = [], [], []
    boxes = [(x[i] - width[i] / 2, y[i] - _BOX_H / 2,
              x[i] + width[i] / 2, y[i] + _BOX_H / 2) for i in range(n)]
    for chain in chains:
        points = [(x[chain[0]], y[chain[0]] + _BOX_H / 2)]
        for d in chain[1:-1]:   # reserved gap when passing through a level
            points += [(x[d], y[d] - _BOX_H / 2), (x[d], y[d] + _BOX_H / 2)]
        points.append((x[chain[-1]], y[chain[-1]] - _BOX_H / 2))
        # The end boxes do not count as obstacles
        others = [boxes[i] for i in range(n) if i not in (chain[0], chain[-1])]
        px, py = zip(*_straighten(points, others))
        lines += ax.plot(px, py, color="#7A8B8E", solid_capstyle="round",
                         solid_joinstyle="round", zorder=1)

    for i in range(n):
        normal = highlight_normal and subs[i].is_normal()
        box = FancyBboxPatch(
            (x[i] - width[i] / 2, y[i] - _BOX_H / 2), width[i], _BOX_H,
            boxstyle="round,pad=0,rounding_size=0.12",
            facecolor="#DCEBED" if normal else "white",
            edgecolor=color, zorder=2)
        patches.append(ax.add_patch(box))
        texts.append(ax.text(x[i], y[i], labels[i], ha="center", va="center",
                             zorder=3))
    if title:
        texts.append(ax.text((left + right) / 2, top - 0.3, title,
                             ha="center", va="center"))

    def rescale(_event=None):
        """Text and strokes grow or shrink with the window: nothing overlaps."""
        w, h = fig.get_size_inches()
        s = min(w / total_w, h / total_h)
        for t in texts:
            t.set_fontsize(fontsize * s)
        for artist in lines + patches:
            artist.set_linewidth(1.4 * s)

    rescale()
    fig.canvas.mpl_connect("resize_event", rescale)

    plt.show()
