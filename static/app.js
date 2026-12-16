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

// Prepare a harmless local image. It goes through the same form as a chosen file.
const sample = document.querySelector("#sample");
if (sample && window.DataTransfer) {
  sample.hidden = false;
  sample.addEventListener("click", () => {
    const canvas = document.createElement("canvas");
    canvas.width = 800;
    canvas.height = 600;
    const ctx = canvas.getContext("2d");
    const sky = ctx.createLinearGradient(0, 0, 0, 460);
    sky.addColorStop(0, "#65c8bc");
    sky.addColorStop(1, "#fbecc1");
    ctx.fillStyle = sky;
    ctx.fillRect(0, 0, 800, 600);
    ctx.fillStyle = "#fff3bd";
    ctx.beginPath();
    ctx.arc(530, 204, 96, 0, Math.PI * 2);
    ctx.fill();
    for (const [color, path] of [
      ["#58a89b", "M0 280 Q160 100 370 275 T800 225 V600 H0Z"],
      ["#23796f", "M0 390 Q250 460 495 330 T800 310 V600 H0Z"],
      ["#124a45", "M0 335 Q170 305 400 445 T800 415 V600 H0Z"],
      ["#0a3536", "M0 560 Q230 590 500 480 T800 440 V600 H0Z"],
    ]) {
      ctx.fillStyle = color;
      ctx.fill(new Path2D(path));
    }
    canvas.toBlob((blob) => {
      const files = new DataTransfer();
      files.items.add(new File([blob], "green-hills.png", { type: "image/png" }));
      document.querySelector("#image").files = files.files;
    });
  });
}
