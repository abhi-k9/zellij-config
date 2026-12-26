// Loaded after keys.js in a disposable copy, never shipped in the real page.
(() => {
  function check(condition, message) {
    if (!condition) throw new Error(message);
  }

  try {
    const query = document.getElementById("query");
    const mode = document.getElementById("mode");
    const filters = document.getElementById("filters");
    const rows = [...document.querySelectorAll("[data-mode] tr")];
    const visible = () => rows.filter(row => row.getClientRects().length);
    const key = name => document.dispatchEvent(new KeyboardEvent("keydown", {key: name}));
    function search(term) {
      query.value = term;
      query.dispatchEvent(new Event("input"));
      return visible();
    }

    const fixture = document.querySelector("[data-test]").dataset;
    const interactive = fixture.test === "interactive";
    check(filters.hidden !== interactive, "Unexpected filter visibility");
    check(rows.length > 0 && visible().length === rows.length, "Missing initial rows");
    check(document.documentElement.scrollWidth <= innerWidth, "Horizontal overflow");
    check(performance.getEntriesByType("resource").every(r => new URL(r.name).origin === new URL(location.href).origin),
      "Page requested an external resource");

    if (interactive) {
      key("/");
      check(document.activeElement === query, "Slash did not focus search");
      for (const {queries, keys, contains} of JSON.parse(fixture.cases)) {
        for (const term of queries) {
          const matches = search(term);
          check(matches.length === keys.length, term + " result count");
          matches.forEach((row, index) => {
            const prefix = row.closest("[data-mode]").querySelector(".mode-badge").textContent;
            const alternatives = [...row.querySelectorAll("kbd")].map(k => k.textContent).join(" or ");
            const sequence = prefix === "Start here" ? alternatives : prefix + " then " + alternatives;
            check(sequence === keys[index], term + " gave " + sequence);
            check(row.cells[1].textContent.toLowerCase().includes(contains.toLowerCase()), term + " action");
          });
        }
      }
      check(!document.querySelector("img"), "Query interpreted as markup");
      check(search("close tab")[0].querySelector("mark"), "No highlighted text");
      search("maximize");
      mode.value = "pane";
      mode.dispatchEvent(new Event("change"));
      check(visible().length > 0 && visible().every(row => row.closest("[data-mode]").dataset.mode === "pane"),
        "Mode filter");
      key("Escape");
      check(!query.value && !mode.value && visible().length === rows.length, "Escape did not reset both filters");
      search("split");
      document.getElementById("reset").click();
      check(!query.value && document.activeElement === query, "Clear did not restore focus");
    }
    document.documentElement.dataset.browserTest = "passed";
  } catch (error) {
    document.title = "Browser test failed: " + error.message;
  }
})();
