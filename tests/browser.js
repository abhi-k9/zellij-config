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

    const interactive = document.querySelector("[data-test]").dataset.test === "interactive";
    check(filters.hidden !== interactive, "Unexpected filter visibility");
    check(rows.length > 0 && visible().length === rows.length, "Missing initial rows");
    check(document.documentElement.scrollWidth <= innerWidth, "Horizontal overflow");
    check(performance.getEntriesByType("resource").every(r => new URL(r.name).origin === new URL(location.href).origin),
      "Page requested an external resource");

    if (interactive) {
      key("/");
      check(document.activeElement === query, "Slash did not focus search");
      for (const term of ["CloseTab", "Ctrl+t x", "ctrl t x", "Ctrl+t, then x", "How do I close a tab?", "close tab"]) {
        const matches = search(term);
        check(matches.length === 1 && matches[0].dataset.keys === "x" && matches[0].closest("[data-mode]").dataset.mode === "tab", term);
      }
      check(visible()[0].querySelector("mark"), "No highlighted text");
      for (let i = 1; i <= 9; i++) {
        const matches = search("go to tab " + i);
        check(matches.length === 1 && matches[0].dataset.keys === String(i), "Wrong tab " + i);
      }
      for (const [term, result] of [["Ctrl+n h", "Expand"], ["Ctrl+n H", "Shrink"], ["Ctrl+s s", "Search scrollback"]]) {
        const matches = search(term);
        check(matches.length === 1 && matches[0].textContent.includes(result), term);
      }
      check(search("Ctrl+q")[0].textContent.includes("Unbound"), "Missing quit advice");
      check(search("maximize").length > 1, "Missing alias");
      mode.value = "pane";
      mode.dispatchEvent(new Event("change"));
      check(visible().length > 0 && visible().every(row => row.closest("[data-mode]").dataset.mode === "pane"),
        "Mode filter");
      check(!search("<img src=x>").length && !document.querySelector("img"), "Query interpreted as markup");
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
