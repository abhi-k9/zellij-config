// Progressive enhancement for file:// use. Keep the tables readable without JS.
(() => {
  const query = document.getElementById("query");
  const mode = document.getElementById("mode");
  const summary = document.getElementById("summary");
  const groups = Array.from(document.querySelectorAll("[data-mode]"), card => {
    const name = card.dataset.mode;
    mode.add(new Option(card.querySelector("h2").textContent, name));
    const entries = Array.from(card.querySelectorAll("tr"), row => {
      return {row, tokens: row.dataset.keys.split(" "), text: row.dataset.terms};
    });
    return {card, name, prefix: card.dataset.prefix, entries};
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
    // Match the input grammar of shortcuts.query_words. The generated index
    // keeps aliases, action names and key tokens identical to the CLI.
    let text = query.value.replaceAll(",", " ").replace(/[ ?]+$/, "").replace(/\s*\+\s*/g, "+")
      .replace(/\b(ctrl|shift|alt)\s+/gi, "$1+");
    if (text.includes("+")) text = text.replace(/\s([A-Z])$/, " shift+$1");
    const parts = text.toLowerCase().replace(/\b(tab|pane|session|layout|shortcut)s\b/g, "$1")
      .split(/\s+/).filter(Boolean);
    const words = parts.filter(w => !["a", "the", "to", "then", "how", "do", "i"].includes(w)
      || parts.length === 1 || (text.includes("+") && ["a", "i"].includes(w)));
    const sequence = words.length > 1 && words[0].includes("+") ? words.slice(0, -1).join(" ") : "";
    let count = 0;
    for (const {card, name, prefix, entries} of groups) {
      highlight(card.querySelector(".card-header"), words);
      const before = count;
      for (const {row, text, tokens} of entries) {
        const matches = sequence
          ? sequence === prefix && tokens.includes(words.at(-1))
          : words.every(w => w === prefix || tokens.includes(w)
            || (w.length > 1 && !w.includes("+") && !/^f?\d+$/.test(w) && text.includes(w)));
        row.hidden = Boolean(mode.value && name !== mode.value) || !matches;
        if (!row.hidden) {
          highlight(row, words);
          count++;
        }
      }
      card.hidden = count === before;
    }
    summary.textContent = count ? count + (count === 1 ? " shortcut" : " shortcuts") + " · / to focus · Esc to clear"
      : "No shortcuts found. Clear filters or try close tab, split or session.";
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
