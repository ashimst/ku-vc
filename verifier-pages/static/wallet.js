/* KU student wallet — runs entirely in the browser.
 *
 *  - Holder key: WebCrypto P-256, created non-extractable and kept in IndexedDB.
 *    The private key cannot be read by any script, and it never leaves this device.
 *  - Issuance: OpenID4VCI authorization-code flow against ku-auth + MOSIP Inji Certify.
 *    The proof of possession (ES256 JWT) is signed here, on the device.
 *  - Storage: the signed credentials live in this browser's localStorage.
 *  - The server (/wallet/api/*) only relays calls to services on the internal network.
 *
 * Apache 2.0 License. SYNTHETIC DATA ONLY.
 */
(() => {
  "use strict";
  const CFG = JSON.parse(document.getElementById("wallet-config").textContent);
  const $screen = document.getElementById("screen");
  const $steps = document.getElementById("steps");
  const $pace = document.getElementById("pace");
  const STORE = "kuvc.wallet.credentials.v1";
  const FLOW = "kuvc.wallet.flow.v1";
  const TRACE = "kuvc.wallet.trace.v1";

  // ------------------------------------------------------------------ helpers
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const pace = () => ($pace && $pace.checked ? sleep(650) : Promise.resolve());
  const b64u = (bytes) => btoa(String.fromCharCode(...new Uint8Array(bytes))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  const b64uText = (text) => b64u(new TextEncoder().encode(text));
  const label = (k, lang) => (CFG.labels[k] ? CFG.labels[k][lang === "ne" ? 1 : 0] : k.replace(/_/g, " "));
  const typeOf = (vc) => (vc.type || []).find((t) => CFG.types[t]) || null;
  const shortDid = (did) => (did && did.length > 30 ? did.slice(0, 18) + "…" + did.slice(-6) : did || "");
  const randomId = () => b64u(crypto.getRandomValues(new Uint8Array(18)));

  function load(key, fallback) {
    try { const v = localStorage.getItem(key); return v ? JSON.parse(v) : fallback; } catch { return fallback; }
  }
  function save(key, value) {
    try { localStorage.setItem(key, JSON.stringify(value)); return true; } catch { return false; }
  }
  function sload(key) { try { const v = sessionStorage.getItem(key); return v ? JSON.parse(v) : null; } catch { return null; } }
  function ssave(key, v) { try { sessionStorage.setItem(key, JSON.stringify(v)); } catch { /* ignore */ } }

  async function api(path, body) {
    const opts = body === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
    const r = await fetch("/wallet/api/" + path, opts);
    if (!r.ok) {
      let msg = r.status + "";
      try { msg = (await r.json()).detail || msg; } catch { /* ignore */ }
      throw new Error(msg);
    }
    return (r.headers.get("content-type") || "").includes("json") ? r.json() : r.text();
  }

  // ------------------------------------------------------------------ device key (IndexedDB)
  function idb() {
    return new Promise((resolve, reject) => {
      const req = indexedDB.open("kuvc-wallet", 1);
      req.onupgradeneeded = () => req.result.createObjectStore("keys");
      req.onsuccess = () => resolve(req.result);
      req.onerror = () => reject(req.error);
    });
  }
  async function idbGet(k) {
    const db = await idb();
    return new Promise((res, rej) => { const q = db.transaction("keys").objectStore("keys").get(k); q.onsuccess = () => res(q.result); q.onerror = () => rej(q.error); });
  }
  async function idbPut(k, v) {
    const db = await idb();
    return new Promise((res, rej) => { const t = db.transaction("keys", "readwrite"); t.objectStore("keys").put(v, k); t.oncomplete = res; t.onerror = () => rej(t.error); });
  }
  async function holderKey(create) {
    let rec = null;
    try { rec = await idbGet("holder"); } catch { /* private mode */ }
    if (rec || !create) return rec;
    const pair = await crypto.subtle.generateKey({ name: "ECDSA", namedCurve: "P-256" }, false, ["sign", "verify"]);
    const jwk = await crypto.subtle.exportKey("jwk", pair.publicKey);
    const pub = { kty: "EC", crv: "P-256", x: jwk.x, y: jwk.y };
    rec = { pair, did: "did:jwk:" + b64uText(JSON.stringify(pub)) + "#0", created: new Date().toISOString() };
    await idbPut("holder", rec);
    return rec;
  }
  async function signJwt(key, header, payload) {
    const input = b64uText(JSON.stringify(header)) + "." + b64uText(JSON.stringify(payload));
    const sig = await crypto.subtle.sign({ name: "ECDSA", hash: "SHA-256" }, key.pair.privateKey, new TextEncoder().encode(input));
    return input + "." + b64u(sig);
  }

  // ------------------------------------------------------------------ trace panel
  const STEP_DEFS = [
    ["discover", "Discover the issuer", "जारीकर्ता पत्ता लगाउने", "The wallet reads Kathmandu University's OpenID4VCI metadata from Inji Certify: which credentials it offers and where to sign in."],
    ["key", "Prepare the device key", "उपकरणको साँचो तयार", "A P-256 key pair is created in this browser with WebCrypto. The private key is non-extractable: no script, and not KU, can read it."],
    ["login", "Sign in at Kathmandu University", "विश्वविद्यालयमा साइन इन", "The student signs in on KU's own page (ku-auth, standing in for KU SSO / eSignet). KU sends back a one-time authorization code."],
    ["token", "Exchange the code for an access token", "पहुँच टोकन प्राप्त", "The code is swapped for a short-lived token. Its subject is the student ID, and its scope names the credential requested."],
    ["nonce", "Get a fresh nonce from Inji Certify", "नयाँ nonce", "A one-time challenge, so a proof cannot be replayed."],
    ["proof", "Sign a proof of possession on this device", "उपकरणमै प्रमाण हस्ताक्षर", "The wallet signs the nonce with its private key (ES256 JWT). This binds the credential to this device."],
    ["issue", "Inji Certify issues and signs the credential", "प्रमाणपत्र जारी र हस्ताक्षर", "Certify checks the token and proof, runs the scope's SQL query against PostgreSQL, fills the template, adds a revocation-list entry and signs with KU's Ed25519 key."],
    ["store", "Saved in this wallet", "वालेटमा सुरक्षित", "The signed credential is stored in this browser only. KU keeps a record of what it issued so it can revoke it later."],
  ];
  let trace = sload(TRACE) || freshTrace();
  function freshTrace() { return STEP_DEFS.map(([id]) => ({ id, state: "todo", ms: null, data: null, error: null })); }
  function renderTrace() {
    $steps.innerHTML = STEP_DEFS.map(([id, en, ne, why], i) => {
      const s = trace.find((t) => t.id === id) || { state: "todo" };
      const ms = s.ms != null ? `<span class="ms">${s.ms} ms</span>` : "";
      const data = s.data ? `<details${s.state === "done" && (id === "issue" || id === "token" || id === "proof") ? " open" : ""}><summary>What was exchanged</summary><pre>${esc(JSON.stringify(s.data, null, 2))}</pre></details>` : "";
      const err = s.error ? `<div class="step-err">${esc(s.error)}</div>` : "";
      return `<li class="step ${s.state}"><span class="dot">${s.state === "done" ? "✓" : s.state === "error" ? "!" : i + 1}</span>
        <div><div class="row"><b>${esc(en)}</b><span class="ne">${esc(ne)}</span><span class="spacer"></span>${ms}</div>
        <p>${esc(why)}</p>${err}${data}</div></li>`;
    }).join("");
  }
  function setStep(id, patch) {
    trace = trace.map((t) => (t.id === id ? { ...t, ...patch } : t));
    ssave(TRACE, trace);
    renderTrace();
  }

  // ------------------------------------------------------------------ wallet screens
  let creds = load(STORE, []);
  let issuer = null;

  function cardFace(c, compact) {
    const t = typeOf(c.vc);
    const meta = CFG.types[t] || { label_en: "Credential", label_ne: "", color: "#334", face: [] };
    const s = c.vc.credentialSubject || {};
    const photo = s.photo && !compact ? `<img src="${esc(s.photo)}" alt="">` : "";
    const rows = meta.face.filter((k) => s[k] !== undefined && s[k] !== "")
      .slice(0, compact ? 2 : 6)
      .map((k) => `<dt>${esc(label(k))}</dt><dd>${esc(s[k])}</dd>`).join("");
    return `<div class="vc-card w-card" style="background:linear-gradient(150deg, ${meta.color}, #0a1d33)">
      <div class="issuer">Kathmandu University · काठमाडौं विश्वविद्यालय</div>
      <div class="title">${esc(meta.label_en)} <span class="ne-on-dark">${esc(meta.label_ne)}</span></div>
      <div class="holder">${photo}<dl>${rows}</dl></div>
      ${c.status ? `<span class="w-status ${c.status.ok ? "ok" : "bad"}">${esc(c.status.en)}</span>` : ""}
    </div>`;
  }

  async function home() {
    const key = await holderKey(false);
    const list = creds.length
      ? creds.map((c, i) => `<button class="w-stack" data-open="${i}" style="--i:${i}">${cardFace(c, true)}</button>`).join("")
      : `<div class="w-empty"><b>Your wallet is empty</b><br>Add your first KU credential.<br><span class="ne">तपाईंको वालेट खाली छ</span></div>`;
    $screen.innerHTML = `
      <div class="w-head"><b>KU Wallet</b><span class="ne-sm">विद्यार्थी वालेट</span>
        <div class="w-key">${key ? "Device key " + esc(shortDid(key.did)) : "No device key yet"}</div></div>
      <div class="w-list">${list}</div>
      <div class="w-foot"><button class="btn" id="add">+ Add credential</button>
        ${creds.length ? '<button class="btn ghost small" id="reset">Clear wallet</button>' : ""}</div>`;
    $screen.querySelectorAll("[data-open]").forEach((b) => b.addEventListener("click", () => detail(+b.dataset.open)));
    $screen.querySelector("#add").addEventListener("click", chooser);
    const reset = $screen.querySelector("#reset");
    if (reset) reset.addEventListener("click", confirmReset);
  }

  function confirmReset() {
    $screen.innerHTML = `<div class="w-head"><b>Clear wallet?</b></div>
      <p class="w-text">This removes every credential from this browser. The device key stays. KU's issued-credentials list is not changed.</p>
      <div class="w-foot"><button class="btn danger" id="yes">Remove all</button><button class="btn ghost" id="no">Cancel</button></div>`;
    $screen.querySelector("#yes").onclick = () => { creds = []; save(STORE, creds); home(); };
    $screen.querySelector("#no").onclick = home;
  }

  async function chooser() {
    trace = freshTrace(); ssave(TRACE, trace); renderTrace();
    $screen.innerHTML = `<div class="w-head"><button class="w-back" id="back">‹</button><b>Add a credential</b></div>
      <p class="w-text"><span class="spinner"></span> Asking Kathmandu University what it can issue…</p>`;
    $screen.querySelector("#back").onclick = home;
    setStep("discover", { state: "run" });
    try {
      issuer = await api("issuer");
    } catch (e) {
      setStep("discover", { state: "error", error: "Inji Certify did not answer: " + e.message });
      $screen.querySelector(".w-text").textContent = "KU's issuer is not reachable. Is the stack running?";
      return;
    }
    setStep("discover", { state: "done", ms: issuer.ms, data: {
      GET: issuer.url, credential_issuer: issuer.credential_issuer, credential_endpoint: issuer.credential_endpoint,
      authorization_servers: issuer.authorization_servers, offers: issuer.offers.map((o) => `${o.id}  (scope ${o.scope})`) } });
    const offers = issuer.offers.map((o) => `<button class="w-offer" data-id="${esc(o.id)}" style="--c:${(CFG.types[o.id] || {}).color || "#334"}">
        <b>${esc(o.label_en)}</b><span class="ne-sm">${esc(o.label_ne)}</span><small>${esc(o.format || "")} · ${esc(o.scope)}</small></button>`).join("");
    $screen.innerHTML = `<div class="w-head"><button class="w-back" id="back">‹</button><b>Add a credential</b>
        <div class="w-key">Offered by Kathmandu University</div></div>
      <div class="w-list">${offers}</div>
      <p class="w-text fine">You will sign in on KU's page. Try <code>KU-2025-SOE-0016</code> (Anjali Ghimire).</p>`;
    $screen.querySelector("#back").onclick = home;
    $screen.querySelectorAll(".w-offer").forEach((b) => b.addEventListener("click", () => startIssuance(issuer.offers.find((o) => o.id === b.dataset.id))));
  }

  async function startIssuance(offer) {
    $screen.innerHTML = `<div class="w-head"><b>${esc(offer.label_en)}</b></div><p class="w-text"><span class="spinner"></span> Preparing this device…</p>`;
    await pace();
    setStep("key", { state: "run" });
    const t0 = performance.now();
    let key;
    try {
      const existed = await holderKey(false);
      key = await holderKey(true);
      setStep("key", { state: "done", ms: Math.round(performance.now() - t0), data: {
        algorithm: "ECDSA P-256 (ES256)", private_key: "non-extractable, stored in this browser (IndexedDB)",
        holder_did: key.did, reused: !!existed } });
    } catch (e) {
      setStep("key", { state: "error", error: "This browser could not create a key: " + e.message });
      return;
    }
    await pace();
    const state = randomId();
    const redirect = location.origin + "/wallet/callback";
    const url = `${issuer.authorize_url}?` + new URLSearchParams({
      client_id: "ku-student-wallet", response_type: "code", scope: offer.scope, redirect_uri: redirect, state });
    ssave(FLOW, { state, offer, proof_audience: issuer.proof_audience, started: Date.now() });
    setStep("login", { state: "run", data: { redirect_to: url } });
    $screen.innerHTML = `<div class="w-head"><b>${esc(offer.label_en)}</b></div><p class="w-text"><span class="spinner"></span> Opening Kathmandu University sign-in…</p>`;
    await pace();
    location.href = url;
  }

  async function finishIssuance(params) {
    const flow = sload(FLOW);
    history.replaceState(null, "", "/wallet");
    if (!flow || params.get("state") !== flow.state) {
      setStep("login", { state: "error", error: "This sign-in response does not match a request from this wallet (state mismatch). Start again." });
      return home();
    }
    ssave(FLOW, null);
    const offer = flow.offer;
    $screen.innerHTML = `<div class="w-head"><b>${esc(offer.label_en)}</b></div>
      <p class="w-text"><span class="spinner"></span> Receiving your credential from Kathmandu University…</p>`;
    const code = params.get("code");
    setStep("login", { state: "done", ms: Date.now() - flow.started, data: { authorization_code: code.slice(0, 6) + "…", state: "matches" } });
    try {
      await pace();
      setStep("token", { state: "run" });
      const tok = await api("token", { code });
      setStep("token", { state: "done", ms: tok.ms, data: tok.shown });

      await pace();
      setStep("nonce", { state: "run" });
      const n = await api("nonce", {});
      setStep("nonce", { state: "done", ms: n.ms, data: { c_nonce: n.c_nonce } });

      await pace();
      setStep("proof", { state: "run" });
      const t0 = performance.now();
      const key = await holderKey(true);
      const header = { alg: "ES256", typ: "openid4vci-proof+jwt", kid: key.did };
      const payload = { aud: flow.proof_audience, iat: Math.floor(Date.now() / 1000), nonce: n.c_nonce };
      const proof = await signJwt(key, header, payload);
      setStep("proof", { state: "done", ms: Math.round(performance.now() - t0), data: { header, payload, signature: proof.split(".")[2].slice(0, 22) + "…" } });

      await pace();
      setStep("issue", { state: "run" });
      const res = await api("credential", { access_token: tok.access_token, credential_configuration_id: offer.id, proof });
      setStep("issue", { state: "done", ms: res.ms, data: res.shown });

      await pace();
      setStep("store", { state: "run" });
      creds.unshift({ vc: res.credential, added: new Date().toISOString() });
      const ok = save(STORE, creds);
      setStep("store", ok ? { state: "done", ms: 0, data: { stored_in: "this browser (localStorage)", credentials_in_wallet: creds.length } }
        : { state: "error", error: "The browser refused to store it (private window or storage blocked). It is shown until you leave this page." });
      detail(0, true);
    } catch (e) {
      const running = trace.find((t) => t.state === "run");
      if (running) setStep(running.id, { state: "error", error: e.message });
      $screen.innerHTML = `<div class="w-head"><b>Not issued</b></div><p class="w-text">${esc(e.message)}</p>
        <div class="w-foot"><button class="btn" id="back">Back to wallet</button></div>`;
      $screen.querySelector("#back").onclick = home;
    }
  }

  function detail(i, fresh) {
    const c = creds[i];
    if (!c) return home();
    const t = typeOf(c.vc);
    const desks = CFG.desks.map((d) => `<option value="${esc(d.id)}" ${d.accepts.includes(t) ? "" : "data-other"}>${esc(d.title_en)}${d.accepts.includes(t) ? "" : " (expects another credential)"}</option>`).join("");
    $screen.innerHTML = `<div class="w-head"><button class="w-back" id="back">‹</button><b>${fresh ? "Added to your wallet" : "Credential"}</b></div>
      ${fresh ? '<div class="w-toast">✓ Issued by Kathmandu University and saved on this device</div>' : ""}
      ${cardFace(c, false)}
      <div class="w-actions">
        <button class="btn" id="qr">Show QR code</button>
        <form method="post" target="_blank" id="present" class="w-present">
          <select id="desk" aria-label="Verifier desk">${desks}</select>
          <input type="hidden" name="qr_data" id="qr_data">
          <button class="btn ghost" type="submit">Present ↗</button>
        </form>
        <button class="btn ghost" id="status">Check status</button>
        <div id="status-out" class="w-text"></div>
        <details class="w-raw"><summary>Signed credential (W3C VC 2.0 JSON)</summary><pre>${esc(JSON.stringify(c.vc, (k, v) => (k === "photo" && typeof v === "string" && v.length > 80 ? v.slice(0, 60) + "…" : v), 2))}</pre></details>
        <button class="btn ghost small danger-text" id="del">Remove from wallet</button>
      </div>`;
    $screen.querySelector("#back").onclick = home;
    $screen.querySelector("#qr").onclick = () => showQr(i);
    const form = $screen.querySelector("#present");
    form.addEventListener("submit", () => {
      form.action = "/verify/" + $screen.querySelector("#desk").value;
      $screen.querySelector("#qr_data").value = JSON.stringify(c.vc);
    });
    $screen.querySelector("#status").onclick = async () => {
      const out = $screen.querySelector("#status-out");
      out.innerHTML = '<span class="spinner"></span> Asking Inji Verify…';
      try {
        const s = await api("status", { vc: c.vc });
        c.status = { ok: s.ok, en: s.en };
        save(STORE, creds);
        out.innerHTML = `<span class="pill ${s.ok ? "ok" : s.status === "REVOKED" ? "revoked" : "bad"}">${esc(s.en)}</span> <span class="ne">${esc(s.ne)}</span> · ${s.ms} ms`;
      } catch (e) { out.textContent = "Could not check: " + e.message; }
    };
    $screen.querySelector("#del").onclick = () => { creds.splice(i, 1); save(STORE, creds); home(); };
  }

  async function showQr(i) {
    const c = creds[i];
    $screen.innerHTML = `<div class="w-head"><button class="w-back" id="back">‹</button><b>Show to a desk</b></div>
      <div class="qr-box" id="qrbox"><span class="spinner"></span></div>
      <p class="w-text">Hold this up to a desk's camera, or save it and use the desk's <i>QR image</i> tab.
        <span class="ne">काउन्टरको क्यामेरामा देखाउनुहोस्।</span></p>`;
    $screen.querySelector("#back").onclick = () => detail(i);
    try {
      $screen.querySelector("#qrbox").innerHTML = await api("qr", { vc: c.vc });
    } catch (e) { $screen.querySelector("#qrbox").textContent = "QR failed: " + e.message; }
  }

  // ------------------------------------------------------------------ boot
  renderTrace();
  if (!window.isSecureContext || !crypto.subtle) {
    $screen.innerHTML = `<div class="w-empty"><b>This wallet needs a secure page</b><br>Open it at http://localhost:8502/wallet or over HTTPS, so the browser allows WebCrypto keys.</div>`;
    return;
  }
  const params = new URLSearchParams(location.search);
  if (location.pathname === "/wallet/callback" && params.get("code")) {
    api("issuer").then((md) => { issuer = md; }).catch(() => {});
    finishIssuance(params);
  } else if (location.pathname === "/wallet/callback" && params.get("error")) {
    history.replaceState(null, "", "/wallet");
    setStep("login", { state: "error", error: "Sign-in was cancelled or failed: " + params.get("error") });
    home();
  } else {
    home();
  }
})();
