document.addEventListener("DOMContentLoaded", () => {
  const deleteForms = document.querySelectorAll("form[data-confirm-delete]");
  deleteForms.forEach((form) => {
    form.addEventListener("submit", (event) => {
      const message = form.getAttribute("data-confirm-delete") || "Hapus data ini?";
      if (!window.confirm(message)) {
        event.preventDefault();
      }
    });
  });
});