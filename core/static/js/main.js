// static/js/main.js
document.addEventListener("DOMContentLoaded", () => {
  const deleteLinks = document.querySelectorAll("a.link.danger");
  deleteLinks.forEach(link => {
    link.addEventListener("click", evt => {
      if (!confirm("Are you sure you want to delete this file?")) {
        evt.preventDefault();
      }
    });
  });
});
