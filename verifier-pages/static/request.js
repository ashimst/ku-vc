// KU verifier desk: wallet request (OpenID4VP).
// Create a request -> show its QR / wallet link -> poll until the wallet has answered -> show the result.
(function () {
  const slot = document.getElementById("vp-slot");
  const resultSlot = document.getElementById("result-slot");
  if (!slot) return;
  let timer = null, poller = null;

  function stop() { clearInterval(timer); clearTimeout(poller); }

  function startButton(label) {
    slot.innerHTML = `<button class="btn" id="vp-start" type="button">${label}</button>`;
    document.getElementById("vp-start").addEventListener("click", create);
  }

  async function create() {
    stop();
    slot.innerHTML = '<p><span class="spinner"></span> Asking Inji Verify for a one-time request…</p>';
    let html;
    try {
      const r = await fetch(window.KU_REQUEST_ENDPOINT, { method: "POST" });
      html = await r.text();
      if (!r.ok) { slot.innerHTML = html; return; }
    } catch (e) {
      slot.innerHTML = '<div class="flash bad">Could not reach the verifier: ' + e + "</div>";
      return;
    }
    slot.innerHTML = html;
    resultSlot.innerHTML = '<div class="card" style="text-align:center;color:var(--muted);padding:48px 18px">Waiting for the student\'s wallet…<br><span class="ne">विद्यार्थीको वालेट पर्खँदै…</span></div>';
    const panel = slot.querySelector(".vp-request");
    const expires = Number(panel.dataset.expires || 0);
    const tEl = panel.querySelector(".vp-timer");
    if (expires && tEl) {
      timer = setInterval(() => {
        const s = Math.max(0, Math.round((expires - Date.now()) / 1000));
        tEl.textContent = `· expires in ${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
        if (s === 0) { stop(); startButton("Request expired — create a new one"); }
      }, 1000);
    }
    poll(panel.dataset.poll);
  }

  async function poll(url) {
    try {
      const r = await fetch(url);
      if (r.status === 202) { poller = setTimeout(() => poll(url), 1500); return; }
      resultSlot.innerHTML = await r.text();
      stop();
      startButton("New wallet request · नयाँ अनुरोध");
      resultSlot.scrollIntoView({ behavior: "smooth", block: "start" });
    } catch (e) {
      poller = setTimeout(() => poll(url), 3000);
    }
  }

  document.getElementById("vp-start").addEventListener("click", create);
})();
