/* KU student wallet — runs entirely in the browser.
 *
 *  - Holder key: WebCrypto P-256, created non-extractable and kept in IndexedDB.
 *    The private key cannot be read by any script, and it never leaves this device.
 *  - Issuance: OpenID4VCI authorization-code flow against ku-auth + MOSIP Inji Certify.
 *    The proof of possession (ES256 JWT) is signed here, on the device.
 *  - Storage: the signed credentials live in this browser's localStorage.
 *  - The server (/api/*) only relays calls to services on the internal network.
 *  - It is its own app on its own port, so no verifier page can read this storage.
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
    const r = await fetch("/api/" + path, opts);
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
  const ISSUE_STEPS = [
    ["discover", "Discover the issuer", "जारीकर्ता पत्ता लगाउने", "The wallet reads Kathmandu University's OpenID4VCI metadata from Inji Certify: which credentials it offers and where to sign in."],
    ["key", "Prepare the device key", "उपकरणको साँचो तयार", "A P-256 key pair is created in this browser with WebCrypto. The private key is non-extractable: no script, and not KU, can read it."],
    ["login", "Sign in at Kathmandu University", "विश्वविद्यालयमा साइन इन", "The student signs in on KU's own page (ku-auth, standing in for KU SSO / eSignet). KU sends back a one-time authorization code."],
    ["token", "Exchange the code for an access token", "पहुँच टोकन प्राप्त", "The code is swapped for a short-lived token. Its subject is the student ID, and its scope names the credential requested."],
    ["nonce", "Get a fresh nonce from Inji Certify", "नयाँ nonce", "A one-time challenge, so a proof cannot be replayed."],
    ["proof", "Sign a proof of possession on this device", "उपकरणमै प्रमाण हस्ताक्षर", "The wallet signs the nonce with its private key (ES256 JWT). This binds the credential to this device."],
    ["issue", "Inji Certify issues and signs the credential", "प्रमाणपत्र जारी र हस्ताक्षर", "Certify checks the token and proof, runs the scope's SQL query against PostgreSQL, fills the template, adds a revocation-list entry and signs with KU's Ed25519 key."],
    ["store", "Saved in this wallet", "वालेटमा सुरक्षित", "The signed credential is stored in this browser only. Inji Certify records the issuance in its own ledger, so KU can revoke it later."],
  ];
  const PRESENT_STEPS = [
    ["read", "Read the desk's request", "काउन्टरको अनुरोध पढ्ने", "The desk asked MOSIP Inji Verify for a one-time request. The wallet reads it: who is asking, which credentials and fields, a fresh challenge (nonce), and where to send the answer."],
    ["match", "Find matching credentials", "मिल्ने प्रमाणपत्र खोज्ने", "The wallet looks for credentials of the requested types that are bound to this device's key."],
    ["consent", "The student approves", "विद्यार्थीको स्वीकृति", "Nothing is shared until the student taps Share. They see who is asking and which fields the desk will display."],
    ["build", "Build the presentation", "प्रस्तुति तयार", "The credentials are wrapped in a W3C Verifiable Presentation naming this device's key as holder, the desk's challenge and the desk as audience, then canonicalised (JSON-LD URDNA2015) in the browser."],
    ["sign", "Sign it with this device's key", "उपकरणको साँचोले हस्ताक्षर", "The wallet signs the presentation with its private key (JsonWebSignature2020, ES256). Only the device the credentials were issued to can produce this signature."],
    ["send", "Send it to the verifier", "प्रमाणीकरणकर्तालाई पठाउने", "The signed presentation goes to Inji Verify (OpenID4VP direct_post). Inji Verify checks KU's signatures, revocation, the challenge and the holder's signature; the desk then applies its own rules."],
  ];
  const STEPS = { issue: ISSUE_STEPS, present: PRESENT_STEPS };
  let trace = sload(TRACE) || freshTrace("issue");
  function freshTrace(kind) {
    return { kind, steps: STEPS[kind].map(([id]) => ({ id, state: "todo", ms: null, data: null, error: null })) };
  }
  if (!trace.kind) trace = freshTrace("issue");
  function renderTrace() {
    const title = document.getElementById("trace-title");
    if (title) title.innerHTML = trace.kind === "present"
      ? 'Presentation, step by step <span class="ne">· प्रस्तुति प्रक्रिया</span>'
      : 'Issuance, step by step <span class="ne">· जारी प्रक्रिया</span>';
    const intro = document.getElementById("trace-intro");
    if (intro && trace.kind === "present") intro.innerHTML = "A verifier desk asked this wallet for credentials. Each step lights up as the wallet reads the request, the student approves, and the wallet signs and sends a presentation.";
    $steps.innerHTML = STEPS[trace.kind].map(([id, en, ne, why], i) => {
      const s = trace.steps.find((t) => t.id === id) || { state: "todo" };
      const ms = s.ms != null ? `<span class="ms">${s.ms} ms</span>` : "";
      const data = s.data ? `<details${s.state === "done" && ["issue", "token", "proof", "read", "sign", "send"].includes(id) ? " open" : ""}><summary>What was exchanged</summary><pre>${esc(JSON.stringify(s.data, null, 2))}</pre></details>` : "";
      const err = s.error ? `<div class="step-err">${esc(s.error)}</div>` : "";
      return `<li class="step ${s.state}"><span class="dot">${s.state === "done" ? "✓" : s.state === "error" ? "!" : i + 1}</span>
        <div><div class="row"><b>${esc(en)}</b><span class="ne">${esc(ne)}</span><span class="spacer"></span>${ms}</div>
        <p>${esc(why)}</p>${err}${data}</div></li>`;
    }).join("");
  }
  function setStep(id, patch) {
    trace = { ...trace, steps: trace.steps.map((t) => (t.id === id ? { ...t, ...patch } : t)) };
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
    trace = freshTrace("issue"); ssave(TRACE, trace); renderTrace();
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
    const verifierBytes = crypto.getRandomValues(new Uint8Array(32));
    const code_verifier = btoa(String.fromCharCode(...verifierBytes)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
    const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(code_verifier));
    const code_challenge = btoa(String.fromCharCode(...new Uint8Array(digest))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
    const redirect = location.origin + "/callback";
    const url = `${issuer.authorize_url}?` + new URLSearchParams({
      client_id: "ku-student-wallet", response_type: "code", scope: offer.scope,
      redirect_uri: redirect, state, code_challenge, code_challenge_method: "S256" });
    ssave(FLOW, { state, code_verifier, offer, proof_audience: issuer.proof_audience, started: Date.now() });
    setStep("login", { state: "run", data: { redirect_to: url } });
    $screen.innerHTML = `<div class="w-head"><b>${esc(offer.label_en)}</b></div><p class="w-text"><span class="spinner"></span> Opening Kathmandu University sign-in…</p>`;
    await pace();
    location.href = url;
  }

  async function finishIssuance(params) {
    const flow = sload(FLOW);
    history.replaceState(null, "", "/");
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
      const tok = await api("token", { code, code_verifier: flow.code_verifier || "" });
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
      const newType = typeOf(res.credential);
      const newSid = (res.credential.credentialSubject || {}).student_id || "";
      creds = creds.filter((c) => {
        if (!c || !c.vc) return false;
        if (c.vc.id && c.vc.id === res.credential.id) return false;
        const cSid = (c.vc.credentialSubject || {}).student_id || "";
        return !(typeOf(c.vc) === newType && cSid === newSid);
      });
      creds.unshift({ vc: res.credential, added: new Date().toISOString() });
      const ok = save(STORE, creds);
      setStep("store", ok ? { state: "done", ms: 0, data: { stored_in: "this browser (localStorage)", credentials_in_wallet: creds.length } }
        : { state: "error", error: "The browser refused to store it (private window or storage blocked). It is shown until you leave this page." });
      detail(0, true);
    } catch (e) {
      const running = trace.steps.find((t) => t.state === "run");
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
      form.action = CFG.verifier_url + "/verify/" + $screen.querySelector("#desk").value;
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

  // ------------------------------------------------------------------ presenting (OpenID4VP)
  const ctxCache = {};
  async function documentLoader(url) {
    if (!ctxCache[url]) {
      const r = await fetch("/api/context?url=" + encodeURIComponent(url));
      if (!r.ok) throw new Error("JSON-LD context not available in this wallet: " + url);
      ctxCache[url] = await r.json();
    }
    return { contextUrl: null, documentUrl: url, document: ctxCache[url] };
  }
  const canonize = (doc) => jsonld.canonize(doc, { algorithm: "URDNA2015", format: "application/n-quads", documentLoader });
  const sha256 = async (text) => new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text)));
  const VP_CONTEXT = ["https://www.w3.org/ns/credentials/v2", "https://w3id.org/security/suites/jws-2020/v1"];

  async function signPresentation(key, vcs, challenge, domain) {
    const vp = { "@context": VP_CONTEXT, type: ["VerifiablePresentation"], holder: key.did.split("#")[0], verifiableCredential: vcs };
    const opts = { type: "JsonWebSignature2020", created: new Date().toISOString().replace(/\.\d{3}Z$/, "Z"),
                   challenge, domain, proofPurpose: "authentication", verificationMethod: key.did };
    const t0 = performance.now();
    const [cOpts, cDoc] = await Promise.all([canonize({ "@context": VP_CONTEXT, ...opts }), canonize(vp)]);
    const canonMs = Math.round(performance.now() - t0);
    const signingInput = new Uint8Array([...(await sha256(cOpts)), ...(await sha256(cDoc))]);
    const header = b64uText(JSON.stringify({ alg: "ES256", b64: false, crit: ["b64"] }));
    const t1 = performance.now();
    const sig = await crypto.subtle.sign({ name: "ECDSA", hash: "SHA-256" }, key.pair.privateKey,
                                         new Uint8Array([...new TextEncoder().encode(header + "."), ...signingInput]));
    vp.proof = { ...opts, jws: `${header}..${b64u(sig)}` };
    return { vp, canonMs, signMs: Math.round(performance.now() - t1), nquads: cDoc.split("\n").length - 1 };
  }

  function bound(c, key) {
    const id = (c.vc.credentialSubject || {}).id || "";
    return key && id.split("#")[0] === key.did.split("#")[0];
  }

  async function startPresentation(params) {
    trace = freshTrace("present"); ssave(TRACE, trace); renderTrace();
    history.replaceState(null, "", "/");
    $screen.innerHTML = `<div class="w-head"><b>Request from a verifier</b></div><p class="w-text"><span class="spinner"></span> Reading the request…</p>`;
    setStep("read", { state: "run" });
    let rq;
    try {
      rq = await api("vp-request?request_uri=" + encodeURIComponent(params.get("request_uri")));
    } catch (e) {
      setStep("read", { state: "error", error: e.message });
      $screen.innerHTML = `<div class="w-head"><b>Request not available</b></div><p class="w-text">${esc(e.message)}</p><div class="w-foot"><button class="btn" id="back">Back to wallet</button></div>`;
      $screen.querySelector("#back").onclick = home;
      return;
    }
    const req = rq.request, dcql = req.dcql_query || { credentials: [] };
    setStep("read", { state: "done", ms: rq.ms, data: { verifier: req.client_id, nonce: req.nonce, response_uri: req.response_uri,
      requested: dcql.credentials.map((q) => `${q.meta.type_values[0][0]} → ${(q.claims || []).map((c) => c.path.join(".")).join(", ") || "all fields"}`),
      alternatives: (dcql.credential_sets || []).map((s) => s.options), request_signed_by: rq.header.kid, signature_checked_by_wallet: rq.signature_checked } });

    await pace();
    setStep("match", { state: "run" });
    const key = await holderKey(false);
    const byQuery = {};
    for (const q of dcql.credentials) {
      const t = q.meta.type_values[0][0];
      byQuery[q.id] = creds.map((c, i) => ({ c, i })).filter(({ c }) => typeOf(c.vc) === t && bound(c, key));
    }
    const options = (dcql.credential_sets && dcql.credential_sets[0] ? dcql.credential_sets[0].options : [dcql.credentials.map((q) => q.id)]);
    const chosen = options.find((opt) => opt.every((qid) => byQuery[qid] && byQuery[qid].length));
    const typeOfQuery = (qid) => dcql.credentials.find((q) => q.id === qid).meta.type_values[0][0];
    if (!chosen) {
      const need = options.map((opt) => opt.map((qid) => (CFG.types[typeOfQuery(qid)] || {}).label_en || typeOfQuery(qid)).join(" + ")).join(" or ");
      setStep("match", { state: "error", error: `This wallet has no ${need} bound to this device. Add it first, then ask the desk for a new request.` });
      $screen.innerHTML = `<div class="w-head"><b>Missing credential</b></div><p class="w-text">The desk asks for <b>${esc(need)}</b>, which this wallet doesn't hold yet.</p>
        <div class="w-foot"><button class="btn" id="add">+ Add credential</button><button class="btn ghost" id="back">Back</button></div>`;
      $screen.querySelector("#add").onclick = chooser;
      $screen.querySelector("#back").onclick = home;
      return;
    }
    const picks = chosen.map((qid) => ({ qid, ...byQuery[qid][0], q: dcql.credentials.find((q) => q.id === qid) }));
    setStep("match", { state: "done", ms: 0, data: { matched: picks.map((p) => `${typeOfQuery(p.qid)}: ${p.c.vc.id}`), bound_to: shortDid(key.did) } });

    await pace();
    setStep("consent", { state: "run" });
    const fieldsList = picks.map((p) => {
      const meta = CFG.types[typeOfQuery(p.qid)] || {};
      const fields = (p.q.claims || []).map((c) => label(c.path[c.path.length - 1])).join(", ") || "all fields";
      return `<li><b>${esc(meta.label_en || typeOfQuery(p.qid))}</b><br><span class="w-text">The desk will see: ${esc(fields)}</span></li>`;
    }).join("");
    const sigBadge = rq.signature_checked
      ? '<span class="pill ok">✓ Signed request verified (EdDSA)</span>'
      : '<span class="pill bad">⚠ Request signature not verified</span>';
    $screen.innerHTML = `<div class="w-head"><b>Share with this verifier?</b><span class="ne-sm">यो प्रमाणीकरणकर्तासँग साझा गर्ने?</span></div>
      <div class="w-ask"><span class="w-text">Request from</span><code>${esc(req.client_id)}</code><div style="margin-top:6px">${sigBadge}</div></div>
      <ul class="w-share">${fieldsList}</ul>
      <p class="w-text fine">The whole credential is sent; the desk displays only the fields above. Your wallet signs the answer with its key, for this request only.</p>
      <div class="w-foot"><button class="btn" id="share">Share · साझा गर्नुहोस्</button><button class="btn ghost" id="decline">Decline</button></div>`;
    const t0 = Date.now();
    const decision = await new Promise((resolve) => {
      $screen.querySelector("#share").onclick = () => resolve(true);
      $screen.querySelector("#decline").onclick = () => resolve(false);
    });
    if (!decision) {
      setStep("consent", { state: "error", error: "The student declined. Nothing was shared." });
      api("vp-submit", { response_uri: req.response_uri, state: req.state, vp_token: "", error: "access_denied" }).catch(() => {});
      return home();
    }
    setStep("consent", { state: "done", ms: Date.now() - t0, data: { approved: picks.map((p) => typeOfQuery(p.qid)) } });

    $screen.innerHTML = `<div class="w-head"><b>Sharing…</b></div><p class="w-text"><span class="spinner"></span> Signing with this device's key…</p>`;
    try {
      await pace();
      setStep("build", { state: "run" });
      const signed = [];
      for (const p of picks) signed.push({ qid: p.qid, ...(await signPresentation(key, [p.c.vc], req.nonce, req.client_id)) });
      setStep("build", { state: "done", ms: signed.reduce((a, s) => a + s.canonMs, 0), data: {
        presentations: signed.map((s) => ({ query: s.qid, holder: shortDid(s.vp.holder), challenge: s.vp.proof.challenge, domain: s.vp.proof.domain, canonical_n_quads: s.nquads })) } });

      await pace();
      setStep("sign", { state: "run" });
      setStep("sign", { state: "done", ms: signed.reduce((a, s) => a + s.signMs, 0), data: signed.map((s) => ({
        type: s.vp.proof.type, verificationMethod: shortDid(s.vp.proof.verificationMethod), jws: s.vp.proof.jws.slice(0, 40) + "…" })) });

      await pace();
      setStep("send", { state: "run" });
      const token = {};
      for (const s of signed) token[s.qid] = [s.vp];
      const res = await api("vp-submit", { response_uri: req.response_uri, state: req.state, vp_token: JSON.stringify(token) });
      if (!res.accepted) throw new Error((res.detail && (res.detail.errorMessage || res.detail.errorCode)) || `HTTP ${res.status}`);
      setStep("send", { state: "done", ms: res.ms, data: { direct_post: req.response_uri, verifier_response: res.status } });
      $screen.innerHTML = `<div class="w-head"><b>Shared</b><span class="ne-sm">साझा गरियो</span></div>
        <div class="w-toast">✓ Sent to the verifier. Look at the desk's screen for its decision.</div>
        <p class="w-text">The desk received ${picks.length > 1 ? "these credentials" : "this credential"}, signed by this device for its request only. A copy can't be reused at another desk.</p>
        <div class="w-foot"><button class="btn" id="back">Back to wallet</button></div>`;
      $screen.querySelector("#back").onclick = home;
    } catch (e) {
      const running = trace.steps.find((t) => t.state === "run");
      if (running) setStep(running.id, { state: "error", error: e.message });
      $screen.innerHTML = `<div class="w-head"><b>Not shared</b></div><p class="w-text">${esc(e.message)}</p><div class="w-foot"><button class="btn" id="back">Back to wallet</button></div>`;
      $screen.querySelector("#back").onclick = home;
    }
  }

  // ------------------------------------------------------------------ boot
  renderTrace();
  if (!window.isSecureContext || !crypto.subtle) {
    $screen.innerHTML = `<div class="w-empty"><b>This wallet needs a secure page</b><br>Open it at http://localhost:8503 or over HTTPS, so the browser allows WebCrypto keys.</div>`;
    return;
  }
  const params = new URLSearchParams(location.search);
  if (location.pathname === "/present" && params.get("request_uri")) {
    startPresentation(params);
  } else if (location.pathname === "/callback" && params.get("code")) {
    api("issuer").then((md) => { issuer = md; }).catch(() => {});
    finishIssuance(params);
  } else if (location.pathname === "/callback" && params.get("error")) {
    history.replaceState(null, "", "/");
    setStep("login", { state: "error", error: "Sign-in was cancelled or failed: " + params.get("error") });
    home();
  } else {
    home();
  }
})();
