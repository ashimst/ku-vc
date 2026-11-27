// KU verifier page: camera / image / paste input -> POST to the verifier -> render result.
(function () {
  const slot = document.getElementById("result-slot");
  let scanner = null, busy = false;

  async function submit(text) {
    if (busy || !text) return;
    busy = true;
    slot.innerHTML = '<div class="card" style="text-align:center;padding:48px"><span class="spinner"></span> Verifying with Inji Verify… <span class="ne">प्रमाणीकरण हुँदैछ…</span></div>';
    try {
      const body = new URLSearchParams({ qr_data: text });
      const r = await fetch(window.KU_VERIFY_ENDPOINT, { method: "POST", body });
      slot.innerHTML = await r.text();
      slot.scrollIntoView({ behavior: "smooth", block: "start" });
    } catch (e) {
      slot.innerHTML = '<div class="flash bad">Could not reach the verifier: ' + e + "</div>";
    } finally {
      busy = false;
    }
  }

  // tabs
  document.querySelectorAll(".tabs button").forEach((b) =>
    b.addEventListener("click", () => {
      document.querySelectorAll(".tabs button").forEach((x) => x.classList.toggle("active", x === b));
      document.querySelectorAll("[data-panel]").forEach((p) => p.classList.toggle("hidden", p.dataset.panel !== b.dataset.tab));
      if (b.dataset.tab !== "camera") stopCam();
    })
  );

  // camera
  const startBtn = document.getElementById("cam-start"), stopBtn = document.getElementById("cam-stop");
  async function stopCam() {
    if (scanner) { try { await scanner.stop(); } catch (_) {} scanner = null; }
    startBtn.classList.remove("hidden"); stopBtn.classList.add("hidden");
  }
  startBtn.addEventListener("click", async () => {
    scanner = new Html5Qrcode("reader");
    try {
      await scanner.start({ facingMode: "environment" }, { fps: 10, qrbox: { width: 320, height: 320 } },
        (text) => { stopCam(); submit(text); });
      startBtn.classList.add("hidden"); stopBtn.classList.remove("hidden");
    } catch (e) {
      slot.innerHTML = '<div class="flash bad">Camera unavailable (' + e + "). Use the QR image or paste tab.</div>";
      scanner = null;
    }
  });
  stopBtn.addEventListener("click", stopCam);

  // QR image upload
  document.getElementById("qr-file").addEventListener("change", async (ev) => {
    const f = ev.target.files[0];
    if (!f) return;
    const s = new Html5Qrcode("qr-file-reader");
    try { submit(await s.scanFile(f, false)); }
    catch (e) { slot.innerHTML = '<div class="flash bad">No QR code found in that image. <span class="ne">तस्बिरमा QR भेटिएन।</span></div>'; }
    ev.target.value = "";
  });

  // paste / json file
  document.getElementById("paste-go").addEventListener("click", () => submit(document.getElementById("vc-text").value.trim()));
  document.getElementById("json-file").addEventListener("change", async (ev) => {
    const f = ev.target.files[0];
    if (f) submit((await f.text()).trim());
    ev.target.value = "";
  });
})();
