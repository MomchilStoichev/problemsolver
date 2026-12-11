// Site-wide JavaScript. Loaded on every page by base.html (with `defer`).
// Page-specific scripts go in their own file, e.g. js/<feature>.js.

document.documentElement.classList.add("js");

// Filter forms: apply the filter as soon as a choice changes,
// so the "Покажи" button is only needed without JavaScript.
for (const form of document.querySelectorAll("[data-auto-submit]")) {
  for (const button of form.querySelectorAll("[data-hide-with-js]")) {
    button.hidden = true;
  }
  form.addEventListener("change", () => form.submit());
}
