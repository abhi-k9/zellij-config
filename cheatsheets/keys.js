// Progressive enhancement for file:// use. Keep the tables readable without JS.
(() => {
  const query = document.getElementById("query");
  const mode = document.getElementById("mode");
  const summary = document.getElementById("summary");
  const groups = Array.from(document.querySelectorAll("[data-mode]"), card => {
    const name = card.dataset.mode;
    mode.add(new Option(card.querySelector("h2").textContent, name));
    const entries = Array.from(card.querySelectorAll("tr"), row => {
      const terms = [name, row.dataset.terms, ...Array.from(row.cells, cell => cell.textContent)];
      return {row, text: terms.join(" ").toLowerCase()};
    });
    return {card, name, entries};
  });

  // Match plain text. Never interpret a query as markup or regular expressions.
  function highlight(row, words) {
    for (const mark of row.querySelectorAll("mark")) mark.replaceWith(mark.textContent);
    row.normalize();
    if (!words.length) return;
    const walker = document.createTreeWalker(row, NodeFilter.SHOW_TEXT);
    const nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);
    for (const node of nodes) {
      const text = node.data.toLowerCase();
      let start = 0;
      const fragment = document.createDocumentFragment();
      while (start < text.length) {
        let next = text.length;
        let length = 0;
        for (const word of words) {
          const index = text.indexOf(word, start);
          if (index !== -1 && index < next) {
            next = index;
            length = word.length;
          }
        }
        fragment.append(node.data.slice(start, next));
        if (length) {
          const mark = document.createElement("mark");
          mark.textContent = node.data.slice(next, next + length);
          fragment.append(mark);
        }
        start = next + length;
      }
      node.replaceWith(fragment);
    }
  }

  function filter() {
    const words = query.value.toLowerCase().split(/\s+/).filter(Boolean);
    let count = 0;
    for (const {card, name, entries} of groups) {
      highlight(card.querySelector(".card-header"), words);
      const before = count;
      for (const {row, text} of entries) {
        row.hidden = Boolean(mode.value && name !== mode.value) || !words.every(w => text.includes(w));
        if (!row.hidden) {
          highlight(row, words);
          count++;
        }
      }
      card.hidden = count === before;
    }
    summary.textContent = count ? count + (count === 1 ? " shortcut" : " shortcuts") + " · / to focus · Esc to clear"
      : "No shortcuts found. Clear filters or try a shorter search.";
  }

  function reset() {
    query.value = mode.value = "";
    filter();
    query.focus();
  }

  document.addEventListener("keydown", event => {
    if (event.ctrlKey || event.altKey || event.metaKey || event.isComposing || event.defaultPrevented) return;
    if (event.key === "/" && event.target !== query && event.target !== mode) {
      event.preventDefault();
      query.focus();
      query.select();
    } else if (event.key === "Escape" && event.target !== mode && (query.value || mode.value)) {
      event.preventDefault();
      reset();
    }
  });
  query.addEventListener("input", filter);
  mode.addEventListener("change", filter);
  document.getElementById("reset").addEventListener("click", reset);
  document.getElementById("filters").hidden = false;
  filter();
})();
