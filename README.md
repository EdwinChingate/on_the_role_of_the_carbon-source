# on the role of the carbon source

A searchable collection of 94 micro-articles by Edwin Chingate. Search
matches article titles and updates the index as you type. Each article
has a direct URL and links to its related articles. The **Graph view**
shows those links across nine curated topics. A reciprocal pair is drawn
as a single connection.

The build precomputes topic, force-directed, and circular layouts. Node
sizes use degree, normalized betweenness centrality, or PageRank
(damping 0.85), all calculated on the same unweighted, undirected graph.
For each metric, the largest node has twice the diameter of the smallest.
The scale uses the full graph, including when a topic filter is active.

## Preview and build

Open `docs/index.html` in a browser or serve it with
`python3 -m http.server 3000 --directory docs`.

Article sources are in `content/`. Run `python3 build.py` after editing
them, then commit the updated sources and generated pages. When adding
an article, assign it to one topic in `graph.py`.

## GitHub Pages

Push the repository to GitHub. In **Settings → Pages**, choose
**Deploy from a branch**, select **main** and **/docs**, and save.
GitHub shows the site URL after the deployment completes.
