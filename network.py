"""Compute node metrics and layouts for an undirected, unweighted graph."""

from collections import deque
from math import cos, hypot, pi, sin, sqrt
from random import Random

WIDTH, HEIGHT = 1000, 650


def adjacency(nodes, edges):
    neighbors = {node: [] for node in nodes}
    for source, target in edges:
        neighbors[source].append(target)
        neighbors[target].append(source)
    return neighbors


def betweenness(neighbors):
    """Normalized Brandes betweenness, excluding path endpoints."""
    scores = dict.fromkeys(neighbors, 0.0)
    for source in neighbors:
        queue = deque([source])
        order = []
        predecessors = {node: [] for node in neighbors}
        distance = {source: 0}
        paths = dict.fromkeys(neighbors, 0)
        paths[source] = 1
        while queue:
            node = queue.popleft()
            order.append(node)
            next_distance = distance[node] + 1
            for target in neighbors[node]:
                if target not in distance:
                    distance[target] = next_distance
                    queue.append(target)
                if distance[target] == next_distance:
                    paths[target] += paths[node]
                    predecessors[target].append(node)

        dependency = dict.fromkeys(neighbors, 0.0)
        for node in reversed(order):
            for previous in predecessors[node]:
                dependency[previous] += paths[previous] / paths[node] * (1 + dependency[node])
            if node != source:
                scores[node] += dependency[node]

    count = len(neighbors)
    # Scores count both directions, so normalize by the number of ordered pairs.
    scale = (count - 1) * (count - 2) if count > 2 else 1
    return {node: score / scale for node, score in scores.items()}


def pagerank(neighbors, damping=.85, tolerance=1e-12):
    """PageRank with uniform teleportation and uniform redistribution of dangling mass."""
    count = len(neighbors)
    if not count:
        return {}
    scores = dict.fromkeys(neighbors, 1 / count)
    for _ in range(300):
        dangling = sum(scores[node] for node, adjacent in neighbors.items() if not adjacent)
        base = (1 - damping + damping * dangling) / count
        updated = dict.fromkeys(neighbors, base)
        for node, adjacent in neighbors.items():
            if adjacent:
                share = damping * scores[node] / len(adjacent)
                for target in adjacent:
                    updated[target] += share
        if sum(abs(updated[node] - scores[node]) for node in neighbors) < tolerance:
            return updated
        scores = updated
    raise RuntimeError("PageRank did not converge.")


def circular_layout(nodes):
    """Place articles in topic order around an ellipse."""
    positions = {}
    for index, node in enumerate(nodes):
        angle = 2 * pi * index / len(nodes) - pi / 2
        positions[node] = (WIDTH / 2 + 435 * cos(angle), HEIGHT / 2 + 270 * sin(angle))
    return positions


def force_layout(nodes, edges):
    """Run a deterministic Fruchterman–Reingold layout at build time."""
    if len(nodes) < 2:
        return {node: (WIDTH / 2, HEIGHT / 2) for node in nodes}

    rng = Random(24)
    positions = {node: [rng.uniform(-1, 1), rng.uniform(-1, 1)] for node in nodes}
    ideal = 2 / sqrt(len(nodes))
    iterations = 220
    for step in range(iterations):
        displacement = {node: [0.0, 0.0] for node in nodes}
        for index, source in enumerate(nodes):
            x, y = positions[source]
            for target in nodes[index + 1:]:
                tx, ty = positions[target]
                dx, dy = x - tx, y - ty
                distance = max(hypot(dx, dy), 1e-9)
                factor = (ideal / distance) ** 2
                displacement[source][0] += dx * factor
                displacement[source][1] += dy * factor
                displacement[target][0] -= dx * factor
                displacement[target][1] -= dy * factor

        for source, target in edges:
            x, y = positions[source]
            tx, ty = positions[target]
            dx, dy = x - tx, y - ty
            factor = hypot(dx, dy) / ideal
            displacement[source][0] -= dx * factor
            displacement[source][1] -= dy * factor
            displacement[target][0] += dx * factor
            displacement[target][1] += dy * factor

        temperature = .12 * (1 - step / iterations)
        for node, (x, y) in positions.items():
            dx, dy = displacement[node]
            dx, dy = dx - .15 * x, dy - .15 * y
            magnitude = hypot(dx, dy)
            step_size = temperature / magnitude if magnitude > temperature else 1
            positions[node] = [x + dx * step_size, y + dy * step_size]

    xs, ys = zip(*positions.values())
    center_x = (min(xs) + max(xs)) / 2
    center_y = (min(ys) + max(ys)) / 2
    scale = 1 / max((max(xs) - min(xs)) / (WIDTH - 130), (max(ys) - min(ys)) / (HEIGHT - 110), 1e-9)
    return {
        node: (WIDTH / 2 + (x - center_x) * scale, HEIGHT / 2 + (y - center_y) * scale)
        for node, (x, y) in positions.items()
    }
