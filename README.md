# on the role of the carbon source

A searchable collection of 94 micro-articles by Edwin Chingate. Search
matches article titles and updates the index as you type. Each article
has a direct URL and links to its related articles.

## Preview and build

Open `docs/index.html` in a browser or serve it with
`python3 -m http.server 3000 --directory docs`.

Article sources are in `content/`. Run `python3 build.py` after editing
them, then commit the updated sources and generated pages.

## GitHub Pages

Push the repository to GitHub. In **Settings → Pages**, choose
**Deploy from a branch**, select **main** and **/docs**, and save.
GitHub shows the site URL after the deployment completes.
