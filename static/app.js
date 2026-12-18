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
    if (sample.dataset.source) { ctx.fillStyle = "#fff"; ctx.font = "bold 32px sans-serif"; ctx.fillText("Source study " + sample.dataset.source, 40, 540); }
    canvas.toBlob((blob) => {
      const files = new DataTransfer();
      files.items.add(new File([blob], "green-hills.png", { type: "image/png" }));
      document.querySelector("#image").files = files.files;
    });
  });
}

// Synthetic reference fixtures exist only on development pages.
if (window.DataTransfer) {
  document.querySelectorAll(".ref-sample").forEach((button, index) => {
    button.hidden = false;
    button.addEventListener("click", () => {
      const form = button.form;
      const version = Number(form.elements.previous.value) + 1;
      const canvas = document.createElement("canvas");
      canvas.width = 640;
      canvas.height = 480;
      const ctx = canvas.getContext("2d");
      ctx.fillStyle = "hsl(" + (165 + index * 36 + version * 12) + " 44% 26%)";
      ctx.fillRect(0, 0, 640, 480);
      ctx.fillStyle = "#c6f0cf";
      ctx.beginPath();
      ctx.arc(530, 80, 55 + version % 30, 0, 2 * Math.PI);
      ctx.fill();
      ctx.font = "bold 36px sans-serif";
      ctx.fillText(button.dataset.caption, 40, 320);
      ctx.font = "24px sans-serif";
      ctx.fillText("Development sample · v" + version, 40, 375);
      canvas.toBlob(blob => {
        const files = new DataTransfer();
        files.items.add(new File([blob], "reference-" + version + ".png", { type: "image/png" }));
        form.elements.image.files = files.files;
      });
    });
  });
}

const videoSample = document.querySelector("#video-sample");
if (videoSample && window.DataTransfer) {
  videoSample.hidden = false;
  videoSample.addEventListener("click", async () => {
    videoSample.disabled = true;
    const field = document.querySelector("#image");
    field.value = "";
    try {
      const color = ["blue", "green", "orange"][Number(sample.dataset.source) % 3];
      const response = await fetch("/sources/sample/?color=" + color);
      if (!response.ok || response.headers.get("Content-Type") !== "video/mp4") throw Error();
      const files = new DataTransfer();
      files.items.add(new File([await response.blob()], "sample.mp4", {type: "video/mp4"}));
      field.files = files.files;
      videoSample.textContent = "Use sample video";
    } catch {
      videoSample.textContent = "Sample failed. Try again";
    } finally {
      videoSample.disabled = false;
    }
  });
}
