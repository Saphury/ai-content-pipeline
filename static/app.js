const reveal = document.querySelector("#reveal");
if (reveal) {
  const field = document.querySelector("#password");
  reveal.hidden = false;
  reveal.addEventListener("click", () => {
    const show = field.type === "password";
    field.type = show ? "text" : "password";
    reveal.setAttribute("aria-label", show ? "Hide password" : "Show password");
    field.focus();
  });
}

// Recheck server-side access when navigating through the browser's history cache.
window.addEventListener("pageshow", (event) => {
  if (event.persisted) window.location.reload();
});
