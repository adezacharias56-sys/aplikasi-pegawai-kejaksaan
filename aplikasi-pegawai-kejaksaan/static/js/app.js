document.querySelectorAll("[data-lebar]").forEach(function (el) {
  el.style.width = el.dataset.lebar + "%";
});