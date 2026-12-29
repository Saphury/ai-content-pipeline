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
      document.querySelector("#image").dispatchEvent(new Event("change"));
    });
  });
}

// Synthetic reference fixtures exist only on development pages.
if (window.DataTransfer) {
  document.querySelectorAll(".ref-sample[data-caption]").forEach((button, index) => {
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
      field.dispatchEvent(new Event("change"));
      videoSample.textContent = "Use sample video";
    } catch {
      videoSample.textContent = "Sample failed. Try again";
    } finally {
      videoSample.disabled = false;
    }
  });
}

const selection = document.querySelector("#selection");
if (selection && window.DataTransfer) {
  const input = document.querySelector("#image");
  let urls = [];
  function update(files) {
    const transfer = new DataTransfer();
    files.forEach(file => transfer.items.add(file));
    input.files = transfer.files;
    renderOrder();
  }
  function renderOrder() {
    urls.forEach(url => URL.revokeObjectURL(url));
    urls = [];
    selection.replaceChildren();
    const files = Array.from(input.files);
    input.setCustomValidity(files.length > 20 || files.reduce((sum,f) => sum + f.size, 0) > 25*1024*1024
      ? "Select up to 20 files and 25 MiB total." : "");
    files.slice(0,10).forEach((file,index) => {
      const row = document.createElement("li");
      const name = document.createElement("span");
      name.textContent = (index + 1) + ". " + file.name;
      if (["image/jpeg","image/png","video/mp4"].includes(file.type)) {
        const preview = document.createElement(file.type === "video/mp4" ? "video" : "img");
        preview.src = URL.createObjectURL(file);
        urls.push(preview.src);
        preview.alt = "";
        preview.muted = true;
        row.append(preview);
      }
      row.append(name);
      for (const [label,delta] of [["Up",-1],["Down",1],["Remove",0]]) {
        const button = document.createElement("button");
        button.type = "button";
        button.textContent = label;
        button.disabled = !files[index+delta];
        button.addEventListener("click", () => {
          files.splice(index,1);
          if (delta) files.splice(index+delta,0,file);
          update(files);
        });
        row.append(button);
      }
      selection.append(row);
    });
  }
  input.addEventListener("change", renderOrder);
  const samples = document.querySelector("#sample-set");
  if (samples) {
    samples.hidden = false;
    samples.addEventListener("click", async () => {
      const stamp = Date.now();
      const files = [];
      for (const [index,color] of ["#156458","#975136","#435397"].entries()) {
        const canvas = document.createElement("canvas");
        canvas.width = 480;
        canvas.height = 300;
        const ctx = canvas.getContext("2d");
        ctx.fillStyle = color;
        ctx.fillRect(0,0,480,300);
        ctx.fillStyle = "white";
        ctx.font = "bold 52px sans-serif";
        ctx.fillText("Slide " + (index+1),40,150);
        ctx.font = "16px sans-serif";
        ctx.fillText("Sample " + stamp,40,210);
        const blob = await new Promise(resolve => canvas.toBlob(resolve));
        files.push(new File([blob], "slide-" + (index+1) + ".png", {type:"image/png"}));
      }
      update(files);
    });
  }
}

const samples = document.querySelector("#samples form");
if (samples) {
  const count = samples.querySelector("output");
  samples.addEventListener("change", () => {
    count.textContent = samples.querySelectorAll("input:checked").length + " selected";
  });
  samples.addEventListener("reset", (event) => {
    event.preventDefault();
    samples.querySelectorAll("input:checked").forEach(box => { box.checked = false; });
    count.textContent = "0 selected";
  });
}

const discovery = document.querySelector("#discovery");
if (discovery) {
  const period = discovery.querySelector("[name=window]");
  const showDates = () => {
    discovery.querySelectorAll("[data-range]").forEach(group => {
      group.hidden = period.value !== "custom";
      group.querySelector("input").disabled = group.hidden;
    });
  };
  period.addEventListener("change", showDates);
  showDates();
}

document.querySelectorAll("[data-copy-profile]").forEach(button => {
  button.addEventListener("click", async () => {
    const field = document.getElementById(button.dataset.copyProfile);
    const message = button.closest(".bookmark-actions").querySelector("output");
    try {
      await navigator.clipboard.writeText(field.value);
      message.textContent = "Link copied";
    } catch {
      field.hidden = false;
      field.select();
      message.textContent = "Link selected. Copy with Ctrl+C or ⌘C.";
    }
  });
});

document.querySelectorAll("[data-progress]").forEach(button => {
  const restore = () => {
    button.disabled = false;
    button.textContent = "Check progress";
  };
  button.form.addEventListener("submit", () => {
    button.disabled = true;
    button.textContent = "Checking…";
    window.setTimeout(restore, 12000);
  });
  window.addEventListener("pageshow", restore);
});

document.querySelectorAll(".discovery-player").forEach(player => {
  const button = player.querySelector("button");
  button.hidden = false;
  function expand(open, focus = true) {
    player.classList.toggle("expanded", open);
    button.textContent = open ? "Return to grid" : "Expand video";
    button.setAttribute("aria-expanded", String(open));
    if (focus) button.focus({preventScroll:true});
  }
  button.addEventListener("click", () => expand(!player.classList.contains("expanded")));
  player.addEventListener("keydown", event => {
    if (event.key === "Escape" && player.classList.contains("expanded")) expand(false);
  });
  player.addEventListener("focusout", event => {
    if (event.relatedTarget && !player.contains(event.relatedTarget) && player.classList.contains("expanded")) {
      expand(false, false);
    }
  });
});

// An edited composition needs a fresh review before its summary is current.
const composition = document.querySelector("form.compose[method=post]");
if (composition) {
  composition.addEventListener("input", () => {
    composition.querySelector("#review").hidden = true;
  });
}

const useSuggestion = document.querySelector("#use-suggestion");
if (useSuggestion) {
  const promptField = document.querySelector("#id_prompt");
  useSuggestion.hidden = false;
  useSuggestion.addEventListener("click", () => {
    promptField.value = document.querySelector("#suggestion").textContent;
    promptField.focus();
  });
  composition.addEventListener("input", event => {
    if (event.target !== promptField) document.querySelector("#helper").hidden = true;
  });
}

// Read local progress only. Keep edits and playing previews in place.
async function refreshGeneration() {
  const panel = document.querySelector("#generation-results");
  if (!panel?.querySelector("[data-pending]")) return;
  try {
    if (document.hidden) return;
    const response = await fetch(location.pathname + location.search, {cache: "no-store"});
    if (!response.ok || response.redirected) return;
    const page = new DOMParser().parseFromString(await response.text(), "text/html");
    const next = page.querySelector("#generation-results");
    if (!next?.querySelector("#progress")) return;
    for (const item of next.querySelectorAll("[data-output]")) {
      const current = panel.querySelector('[data-output="' + item.dataset.output + '"]');
      if (current) item.replaceWith(current);
    }
    panel.replaceChildren(...next.childNodes);
  } catch {
    // Keep the manual refresh link available during connection failures.
  } finally {
    if (panel.querySelector("[data-pending]")) setTimeout(refreshGeneration, 10000);
  }
}
if (document.querySelector("#generation-results [data-pending]")) setTimeout(refreshGeneration, 10000);

document.querySelector("#frame-options")?.addEventListener("change", () => {
  document.querySelector("#export-submit").hidden = true;
});

document.querySelectorAll("[data-move]").forEach(button => {
  button.addEventListener("click", () => {
    const slide = button.closest("article");
    const grid = slide.parentElement;
    const previous = button.dataset.move === "earlier";
    const other = previous ? slide.previousElementSibling : slide.nextElementSibling;
    if (!other) return;
    if (previous) grid.insertBefore(slide, other);
    else grid.insertBefore(other, slide);
    Array.from(grid.children).forEach((item, index) => {
      item.querySelector("[data-position]").textContent = index + 1;
      item.querySelector('[data-move="earlier"]').disabled = index === 0;
      item.querySelector('[data-move="later"]').disabled = index === grid.children.length - 1;
    });
    slide.querySelector("[data-move]:enabled").focus();
  });
});

// Refresh only unfinished batches so previews and unsaved framing changes stay in place.
async function refreshExports() {
  const queued = document.querySelectorAll("#exports [data-queued]");
  if (!queued.length) return;
  try {
    if (document.hidden) return;
    const response = await fetch(location.pathname + location.search, {cache: "no-store"});
    if (response.redirected || response.status === 404) {
      return false;
    }
    if (!response.ok) return;
    const template = document.createElement("template");
    template.innerHTML = await response.text();
    for (const row of queued) {
      const update = template.content.getElementById(row.id);
      if (update && !update.hasAttribute("data-queued")) row.replaceWith(update);
    }
  } catch {
    // Refresh remains available if the network drops.
  }
}
if (document.querySelector("#exports [data-queued]")) {
  async function pollExports() {
    if (await refreshExports() !== false && document.querySelector("#exports [data-queued]")) {
      setTimeout(pollExports, 5000);
    }
  }
  setTimeout(pollExports, 5000);
}

document.querySelector("#insert-caption")?.addEventListener("click", () => {
  const body = document.querySelector("#id_caption");
  const choice = document.querySelector("#caption-choice").value;
  const values = JSON.parse(document.querySelector("#caption-bodies").textContent);
  body.setRangeText(values[choice], body.selectionStart, body.selectionEnd, "end");
  body.focus();
  body.dispatchEvent(new Event("input", {bubbles: true}));
});

const menuToggle = document.querySelector("#menu");
function toggleSidebar(open) {
  document.body.classList.toggle("show-nav", open);
  menuToggle.setAttribute("aria-expanded", String(open));
}
if (menuToggle) {
  menuToggle.onclick = () => toggleSidebar(!document.body.classList.contains("show-nav"));
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && document.body.classList.contains("show-nav")) {
      toggleSidebar(false);
      menuToggle.focus();
    }
  });
  document.addEventListener("click", event => {
    if (!event.target.closest("#sidebar,#menu")) toggleSidebar(false);
  });
}
document.querySelectorAll(".tabs a").forEach(link => {
  if (link.pathname === location.pathname && !link.hash) link.setAttribute("aria-current","page");
});
const picker = document.querySelector(".input-pair select[name=model]");
if (picker) {
  const picks = document.querySelectorAll("[data-model]");
  const mark = () => picks.forEach(b => b.setAttribute("aria-pressed", String(picker.value === b.dataset.model)));
  picks.forEach(b => b.onclick = () => {
    picker.value = b.dataset.model;
    picker.dispatchEvent(new Event("change", {bubbles:true}));
  });
  picker.addEventListener("change", mark);
  mark();
}
document.addEventListener("submit", event => {
  // A GET filter, cancelled navigation or download may leave this document open.
  const button = event.submitter;
  if (!button || event.defaultPrevented || event.target.method !== "post") return;
  button.setAttribute("aria-busy", "true");
  window.setTimeout(() => button.removeAttribute("aria-busy"), 12000);
});

document.querySelectorAll("[data-bookmarks]").forEach(group => {
  const form = group.closest("form");
  const { platform, account } = form.elements;
  const model = group.querySelector("#bookmark-model");
  const picker = group.querySelector("#bookmark-account");
  const options = Array.from(picker.options).slice(1);
  function refresh() {
    const network = platform?.value || "instagram";
    const matches = options.filter(option => option.dataset.platform === network &&
      (!model.value || option.dataset.tags.split(" ").includes(model.value)));
    if (picker.value) account.value = "";
    picker.replaceChildren(picker.options[0], ...matches);
    picker.selectedIndex = 0;
    picker.options[0].textContent = matches.length ? "Enter manually" : "None saved · Enter manually";
  }
  platform?.addEventListener("change", refresh);
  model.addEventListener("change", refresh);
  picker.addEventListener("change", () => { account.value = picker.value; });
  account.addEventListener("input", () => { picker.selectedIndex = 0; });
  refresh();
  group.hidden = false;
});

const creatorList = document.querySelector("#creator-list");
if (creatorList) {
  const controls = document.querySelector("#creator-filters");
  const fields = [...controls.querySelectorAll("select,input")];
  const [model, platform, order, search] = fields;
  const form = document.querySelector("#creator-form");
  const cancel = document.querySelector("#cancel-edit");
  const heading = document.querySelector("#creator-heading");
  // Server order is newest first, then legacy records by descending stable ID.
  const rows = [...creatorList.children].map((row, index) => {
    const {name, instagram, tiktok, tags, id} = row.dataset;
    return {row, index, name, instagram, tiktok, tags: tags.trim().split(" "), id,
      label: name || instagram || tiktok};
  });
  const collator = new Intl.Collator("en", {sensitivity: "accent"});
  const state = new URLSearchParams(location.hash.slice(1));
  for (const field of fields) {
    if (state.has(field.name)) field.value = state.get(field.name);
    if (field.selectedIndex === -1) field.selectedIndex = 0;
  }
  function refreshCreators() {
    const needle = search.value.trim().replace(/^@/, "").toLowerCase();
    let count = 0;
    for (const item of rows) {
      const {row, name, instagram, tiktok, tags} = item;
      const network = platform.value;
      const matches = (!model.value || tags.includes(model.value)) &&
        (!network || (network === "both" ? instagram && tiktok : item[network])) &&
        [name, instagram, tiktok].some(text => text.toLowerCase().includes(needle));
      row.hidden = !matches;
      if (matches) count++;
    }
    if (creatorList.dataset.sort !== order.value) {
      rows.sort((a,b) => {
        if (order.value === "recent") return a.index - b.index;
        if (order.value === "oldest") return b.index - a.index;
        const diff = collator.compare(a.label,b.label);
        return (order.value === "az" ? diff : -diff) || a.index - b.index;
      });
      creatorList.append(...rows.map(item => item.row));
      creatorList.dataset.sort = order.value;
    }
    document.querySelector("#matches").textContent = count;
    document.querySelector("#no-creators").hidden = count !== 0;
  }
  controls.addEventListener("input", refreshCreators);
  controls.querySelector("button").onclick = () => {
    for (const field of fields) field.value = field.name === "sort" ? "recent" : "";
    refreshCreators();
  };
  // Carry filters through POST redirects without sending search terms to the server.
  document.querySelector(".bookmarks").addEventListener("submit", event => {
    const hash = new URLSearchParams(fields.map(field => [field.name, field.value]));
    event.target.action = location.pathname + "#" + hash;
  });
  function edit(item) {
    form.querySelectorAll(".errorlist").forEach(error => error.remove());
    form.querySelectorAll("[aria-invalid]").forEach(input => input.removeAttribute("aria-invalid"));
    for (const key of ["name","instagram","tiktok"]) form.elements[key].value = item?.[key] || "";
    form.elements.entry.value = item?.id || "";
    const tags = item ? item.tags : [model.value];
    form.querySelectorAll("[name=profiles]").forEach(box => { box.checked = tags.includes(box.value); });
    heading.textContent = item ? "Edit profile" : "Add a profile";
    cancel.hidden = !item;
    form.elements.namedItem("name").focus();
  }
  for (const item of rows) item.row.querySelector("[data-edit]").onclick = () => edit(item);
  cancel.onclick = () => edit(null);
  refreshCreators();
}
