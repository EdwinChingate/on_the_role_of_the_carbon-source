"""Render the article network and its curated topic assignments."""

from collections import Counter
from html import escape
import json
from math import cos, pi, sin, sqrt

from network import HEIGHT, WIDTH, adjacency, betweenness, circular_layout, force_layout, pagerank

# Each article has one primary topic. Original links can cross topic boundaries.
TOPICS = (
    ("Mass spectrometry", "#8bdcf7", (1, 10, 15, 21, 23, 24, 25, 32, 36, 38, 39, 55, 56, 62, 78, 87)),
    ("Contaminant fate", "#9ce3ac", (2, 11, 31, 41, 52, 57, 69, 95)),
    ("Enzymes & pathways", "#ffb69a", (7, 19, 26, 33, 40, 45, 73, 83, 88, 91, 93)),
    ("Water treatment & reuse", "#83ddda", (50, 53, 60, 61, 74, 82)),
    ("Carbon metabolism & growth", "#e9d57e", (3, 4, 6, 12, 18, 34, 43, 47, 48, 54, 59, 63, 68, 72, 84)),
    ("Microbial communities", "#d9affc", (8, 22, 42, 51, 77, 85, 86)),
    ("Reactor design & operation", "#a3baff", (9, 13, 14, 17, 20, 29, 35, 44, 49, 64, 70, 75, 79, 81, 90)),
    ("Electrochemistry", "#ef9ec4", (5, 27, 28, 30, 37, 46, 58, 65, 66, 89)),
    ("Evidence & interpretation", "#bacbd7", (16, 67, 71, 76, 80, 92)),
)


def graph_view(titles, paths, relationships):
    assignments = Counter(f"P{number:03}-A01" for _, _, members in TOPICS for number in members)
    if assignments != Counter(titles.keys()):
        raise ValueError("Every article must appear in exactly one graph topic.")

    pairs = sorted({tuple(sorted((source, target))) for source, target in relationships if source != target})
    neighbors = adjacency(titles, pairs)
    degrees = {node: len(adjacent) for node, adjacent in neighbors.items()}
    metrics = {"degree": degrees, "betweenness": betweenness(neighbors), "pagerank": pagerank(neighbors)}
    sizes = {}
    min_radius, max_radius = 6, 12
    for metric, scores in metrics.items():
        lowest = min(scores.values(), default=0)
        span = max(scores.values(), default=0) - lowest
        # Interpolate circle area over the observed score range.
        sizes[metric] = {
            node: round(sqrt(min_radius**2 + (max_radius**2 - min_radius**2)
                             * ((score - lowest) / (span or 1))), 2)
            for node, score in scores.items()
        }
    positions = {}
    layers = []
    filters = []

    for index, (topic, color, members) in enumerate(TOPICS):
        topic_id = f"topic-{index}"
        column, row = index % 3, index // 3
        center_x, center_y = 175 + 325 * column, 116 + 205 * row
        nodes = []
        for order, number in enumerate(members):
            article_id = f"P{number:03}-A01"
            angle = order * pi * (3 - sqrt(5)) + index * .7
            radius = 23 * sqrt(order)
            x = round(center_x + radius * cos(angle), 1)
            y = round(center_y + radius * sin(angle), 1)
            positions[article_id] = (x, y)
            size = sizes["degree"][article_id]
            title = escape(titles[article_id])
            nodes.append(
                f'<a class="graph-node" data-id="{article_id}" href="articles/{paths[article_id]}" '
                f'aria-label="{title}"><title>{title}</title>'
                f'<circle class="node-hit" cx="{x}" cy="{y}" r="{size + 4}"/>'
                f'<circle class="node-dot" cx="{x}" cy="{y}" r="{size}"/></a>'
            )

        layers.append(
            f'<g data-topic="{topic_id}" data-label="{escape(topic)}" style="--topic-color:{color}">\n'
            + "\n".join(nodes) + "\n</g>"
        )
        filters.append(
            f'<button type="button" class="topic-filter" disabled data-filter="{topic_id}" aria-pressed="false" '
            f'style="--topic-color:{color}"><span class="topic-dot" aria-hidden="true"></span>'
            f'<span>{escape(topic)}</span><span class="topic-count">{len(members)}</span></button>'
        )

    edges = []
    for source, target in pairs:
        x1, y1 = positions[source]
        x2, y2 = positions[target]
        edges.append(
            f'<line data-source="{source}" data-target="{target}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"/>'
        )

    ordered = list(positions)
    coordinates = {
        "topics": positions,
        "force": force_layout(ordered, pairs),
        "circle": circular_layout(ordered),
    }
    for layout in coordinates.values():
        for node, (x, y) in layout.items():
            layout[node] = (round(x, 2), round(y, 2))
    data = json.dumps(
        {"coordinates": coordinates, "metrics": metrics, "sizes": sizes},
        separators=(",", ":"),
    )

    return f"""    <section class="shell graph-page" aria-labelledby="graph-heading">
      <div class="graph-heading">
        <h1 id="graph-heading">Article network</h1>
        <p>Follow the links between micro-articles. Select a node to read its article.</p>
      </div>
      <div class="graph-layout">
        <div class="graph-panel">
          <div class="graph-options" hidden>
            <div class="graph-option">
              <label for="graph-layout">Layout</label>
              <select id="graph-layout">
                <option value="topics">Topic clusters</option>
                <option value="force">Force-directed</option>
                <option value="circle">Circular</option>
              </select>
            </div>
            <div class="graph-option">
              <label for="graph-size">Node size</label>
              <select id="graph-size" aria-describedby="size-description">
                <option value="degree">Degree</option>
                <option value="betweenness">Betweenness centrality</option>
                <option value="pagerank">PageRank</option>
              </select>
            </div>
            <p id="size-description">Degree counts an article’s direct connections.</p>
          </div>
          <div class="graph-canvas">
            <svg id="network" viewBox="0 0 {WIDTH} {HEIGHT}" role="group" aria-label="Article network">
              <g id="network-edges" aria-hidden="true">
{chr(10).join(edges)}
              </g>
{chr(10).join(layers)}
            </svg>
            <div class="graph-tools" hidden aria-label="Graph zoom controls">
              <button type="button" data-zoom="in" aria-label="Zoom in">+</button>
              <button type="button" data-zoom="out" aria-label="Zoom out">−</button>
              <button type="button" data-zoom="reset">Reset view</button>
            </div>
          </div>
          <script id="network-data" type="application/json">{data}</script>
          <div class="graph-caption">
            <p id="graph-summary" role="status">{len(titles)} articles · {len(pairs)} connections</p>
            <p id="graph-focus" hidden></p>
          </div>
        </div>
        <aside class="graph-topics" aria-labelledby="topics-heading">
          <h2 id="topics-heading">Topics</h2>
          <p id="filter-instructions" hidden>Choose a topic to filter the graph.</p>
          <div class="topic-filters">
            {"".join(filters)}
          </div>
          <button type="button" id="show-all" hidden>Show all topics</button>
        </aside>
      </div>
    </section>"""
