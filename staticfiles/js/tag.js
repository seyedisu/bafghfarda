document.addEventListener("DOMContentLoaded", () => {
  const sortSelect = document.getElementById("sort-select");
  if (!sortSelect) return;
  sortSelect.addEventListener("change", () => sortSelect.form.submit());
});
