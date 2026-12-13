// GitHub Pages has no server. Send the planner's /api requests to Python in a web worker.
(() => {
  const SAVED = "green-campus-options";
  const worker = new Worker("worker.js", { type: "module" });
  const waiting = new Map();
  let next = 0;
  let status;
  const note = (text) => {
    status.textContent = text;
    status.hidden = !text;
  };
  addEventListener("DOMContentLoaded", () => {
    const style = "position:fixed;left:50%;transform:translateX(-50%);z-index:9999;border-radius:8px;font:13px system-ui;text-align:center;";
    const badge = document.createElement("div");
    badge.textContent = "Concept study · not surveyed or approved";
    badge.style.cssText = style + "top:20px;padding:6px 12px;background:#fdf0d5;color:#6b4a0b;pointer-events:none";
    status = document.createElement("div");
    status.style.cssText = style + "top:45%;padding:16px 22px;background:#123c38;color:#fff;box-shadow:0 6px 24px #0005";
    document.body.append(badge, status);
    note(ready ? "" : "Starting the planner. The first visit downloads Python and can take a minute.");
  });
  let ready = false;
  worker.onmessage = ({ data }) => {
    if (data.ready) {
      ready = true;
      if (status) note("");
    } else if (data.failed) {
      if (status) note("The planner could not start: " + data.failed);
    } else {
      if (data.saved) {
        const rows = JSON.parse(localStorage.getItem(SAVED) || "[]");
        localStorage.setItem(SAVED, JSON.stringify([...rows, data.saved]));
      }
      waiting.get(data.id)(data);
      waiting.delete(data.id);
    }
  };
  worker.postMessage({ init: JSON.parse(localStorage.getItem(SAVED) || "[]") });
  const real = window.fetch.bind(window);
  window.fetch = async (input, init) => {
    const url = typeof input === "string" ? input : input.url || String(input);
    if (!url.startsWith("/api/")) return real(input, init);
    const body = init && init.body ? await new Response(init.body).arrayBuffer() : null;
    const id = ++next;
    const reply = await new Promise((resolve) => {
      waiting.set(id, resolve);
      worker.postMessage({ id, method: (init && init.method) || "GET", path: url.split("?")[0], body });
    });
    return new Response(reply.body, { status: reply.status, headers: reply.headers });
  };
})();
