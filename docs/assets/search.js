const search = document.querySelector(".search");
const query = document.querySelector("#query");
const resultCount = document.querySelector("#result-count");
const empty = document.querySelector("#empty");
const archive = document.querySelector("#archive");

function normalize(value) {
  return value
    .toLowerCase()
    .normalize("NFD")
    .replace(/\p{Mark}/gu, "")
    .replace(/[^\p{Letter}\p{Number}]+/gu, " ")
    .trim();
}

const articles = Array.from(document.querySelectorAll("#articles li"), (item) => ({
  item,
  title: normalize(item.textContent),
}));

function filterArticles() {
  const terms = normalize(query.value).split(" ").filter(Boolean);
  let count = 0;
  for (const { item, title } of articles) {
    const matches = terms.every((term) => title.includes(term));
    item.hidden = !matches;
    count += Number(matches);
  }
  resultCount.textContent = count === 1 ? "1 article" : `${count} articles`;
  empty.hidden = count !== 0;
}

query.value = new URLSearchParams(location.search).get("q") ?? "";
search.hidden = false;
filterArticles();

query.addEventListener("input", filterArticles);
search.addEventListener("submit", (event) => {
  event.preventDefault();
  const url = new URL(location.href);
  if (query.value.trim()) {
    url.searchParams.set("q", query.value.trim());
  } else {
    url.searchParams.delete("q");
  }
  if (url.protocol === "http:" || url.protocol === "https:") {
    history.replaceState(null, "", url);
  }
  archive.scrollIntoView();
});
