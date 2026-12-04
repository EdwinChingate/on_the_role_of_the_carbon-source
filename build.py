"""Build the article archive for GitHub Pages using Python's standard library."""

from html import escape
from pathlib import Path
import re

from graph import graph_view

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "docs"
TITLE = "on the role of the carbon source"
PERSONAL_SITE = "https://edwinchingate.github.io/EdwinChingate/"
ARTICLE_ID = re.compile(r"P\d+-A\d+")
WIKILINK = re.compile(r"- \[\[((P\d+-A\d+) - [^|]+)\|([^\]]+)\]\]")


def math_html(tex):
    """Render the archive's inline equations as native MathML."""

    def token_html(token):
        variable, separator, subscript = token.partition("_")
        if separator:
            return f"<msub><mi>{variable}</mi><mi>{subscript.strip('{}')}</mi></msub>"
        if token == r"\mu":
            return "<mi>μ</mi>"
        if token.isalpha():
            return f"<mi>{token}</mi>"
        if token.isdecimal():
            return f"<mn>{token}</mn>"
        return f"<mo>{token.replace('-', '−')}</mo>"

    tokens = re.findall(r"\\mu|[A-Za-z](?:_(?:\{[a-z]+\}|[a-z]))?|\d+|[=+()/\-]", tex)
    if "".join(tokens) != tex:
        raise ValueError(f"Unsupported equation: {tex}")
    return "<math>" + "".join(map(token_html, tokens)) + "</math>"


def inline_html(text):
    def render(match):
        if match[1] is not None:
            return math_html(match[1])
        return f"<em>{escape(match[2])}</em>"

    parts = []
    end = 0
    for match in re.finditer(r"\$([^$]+)\$|\*([^*]+)\*", text):
        parts.extend([escape(text[end:match.start()]), render(match)])
        end = match.end()
    parts.append(escape(text[end:]))
    return "".join(parts)


def page(title, main, prefix="", scripts=""):
    script_tag = f"  {scripts}\n" if scripts else ""
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#0b1418">
  <title>{escape(title)}</title>
  <link rel="stylesheet" href="{prefix}assets/site.css">
{script_tag}</head>
<body>
  <a class="skip-link" href="#main">Skip to content</a>
  <header class="site-header">
    <div class="shell header-inner">
      <a class="brand" href="{prefix}index.html">Carbon Source</a>
      <nav aria-label="Main navigation">
        <a href="{prefix}index.html#archive">Article index</a>
        <a href="{prefix}graph.html">Graph view</a>
        <a href="{PERSONAL_SITE}">Edwin Chingate</a>
      </nav>
    </div>
  </header>
  <main id="main">
{main}
  </main>
</body>
</html>
"""


def main():
    articles = {}
    for source in sorted((ROOT / "content").glob("*.md")):
        title, body, related_heading, links = source.read_text(encoding="utf-8").strip().split("\n\n")
        if not ARTICLE_ID.fullmatch(source.stem) or not title.startswith("# ") or related_heading != "## Related micro-articles":
            raise ValueError(f"Unexpected article format: {source}")
        articles[source.stem] = (title[2:], body, links.splitlines())

    article_dir = SITE / "articles"
    article_dir.mkdir(parents=True, exist_ok=True)
    paths = {article_id: f"{article_id.lower()}.html" for article_id in articles}
    entries = []
    relationships = []

    for article_id, (title, body, links) in articles.items():
        related = []
        for line in links:
            link = WIKILINK.fullmatch(line)
            if not link or link[2] not in paths:
                raise ValueError(f"Unresolved link in {article_id}: {line}")
            relationships.append((article_id, link[2]))
            related.append(f'<li><a href="{paths[link[2]]}">{escape(link[3])}</a></li>')

        article = f"""    <article class="reading">
      <a class="back" href="../index.html#archive">Article index</a>
      <h1>{escape(title)}</h1>
      <p class="article-body">{inline_html(body)}</p>
      <nav class="related" aria-labelledby="related-title">
        <h2 id="related-title">Related micro-articles</h2>
        <ul class="article-list">{"".join(related)}</ul>
      </nav>
    </article>"""
        (article_dir / paths[article_id]).write_text(page(f"{title} | Carbon Source", article, "../"), encoding="utf-8")
        entries.append(f'<li><a href="articles/{paths[article_id]}">{escape(title)}</a></li>')

    home = f"""    <section class="hero" aria-labelledby="page-title">
      <div class="hero-inner">
        <h1 id="page-title">on the role of the<br> <span>carbon source</span></h1>
        <form class="search" role="search" hidden>
          <span class="search-icon" aria-hidden="true"></span>
          <label class="visually-hidden" for="query">Search articles by title</label>
          <input id="query" name="q" type="search" placeholder="Search articles by title" autocomplete="off">
          <button type="submit">Search</button>
        </form>
      </div>
    </section>
    <section class="shell archive" id="archive" aria-labelledby="archive-title">
      <div class="archive-header">
        <h2 id="archive-title">Article index</h2>
        <p id="result-count" role="status">{len(articles)} articles</p>
      </div>
      <p id="empty" hidden>No article titles match your search.</p>
      <ul class="article-list" id="articles">{"".join(entries)}</ul>
    </section>"""
    (SITE / "index.html").write_text(page(TITLE, home, scripts='<script src="assets/search.js" defer></script>'), encoding="utf-8")

    titles = {article_id: article[0] for article_id, article in articles.items()}
    graph = page(
        "Article network | Carbon Source",
        graph_view(titles, paths, relationships),
        scripts='<link rel="stylesheet" href="assets/graph.css">\n'
        '  <script src="assets/graph.js" defer></script>',
    )
    (SITE / "graph.html").write_text(graph, encoding="utf-8")


if __name__ == "__main__":
    main()
