"""Wallet requests (OpenID4VP) at a verifier desk.

The desk asks MOSIP Inji Verify for a presentation request, shows it as a QR code / wallet link,
and waits. The student's wallet answers with presentations it signed with its device key over
this desk's one-time challenge. Inji Verify checks the credentials AND the holder's signature;
this module then applies the desk's own policy (credential types, rules, which fields to show).

Compared with scanning a credential's own QR code, this proves the person presenting holds the
wallet the credentials were issued to (a screenshot can't be replayed), and lets a desk ask for
several credentials at once.
Apache 2.0 License.
"""
import time
from urllib.parse import quote

from kuvc import config
from kuvc import presentation as vp
from kuvc.credentials import CREDENTIAL_TYPES, label, type_of
from kuvc.verifier import STATUS_TEXT


def create(policy) -> dict:
    req = vp.create_request(policy.request_groups, policy.requested_claims)
    request_uri = f"{config.PUBLIC_VERIFY_API_URL}/v2/vp-request/{req['requestId']}"
    client_id = req["authorizationDetails"]["clientId"]
    params = f"client_id={quote(client_id, safe='')}&request_uri={quote(request_uri, safe='')}"
    return {"transaction_id": req["transactionId"], "request_id": req["requestId"],
            "expires_at": req.get("expiresAt"),
            "wallet_url": f"{config.PUBLIC_WALLET_URL}/present?{params}",
            "openid4vp_uri": f"openid4vp://authorize?{params}"}


def check(policy, transaction_id: str, decision_cls):
    """None while the student has not answered yet; otherwise a Decision."""
    t0 = time.perf_counter()
    res = vp.request_result(transaction_id)
    if res.status == "NO_VP_SUBMISSION":
        return None
    return decide(policy, res, decision_cls, int((time.perf_counter() - t0) * 1000))


def decide(policy, res, Decision, ms: int):
    creds = [(type_of(c["vc"]), c) for c in res.credentials]
    presented = [t.config_id for t, _ in creds if t]
    statuses = [c["status"] for _, c in creds]
    log_type = "+".join(presented) or "VP"

    def done(d):
        d.credential_type, d.duration_ms = log_type, ms
        return d

    if not creds:   # rejected before any credential was checked (bad challenge, wrong audience, …)
        return done(Decision(False, "INVALID", "rejected", "Not accepted — presentation refused",
                             "अस्वीकृत — प्रस्तुति अस्वीकार",
                             reasons=[(res.detail or res.status, res.detail or res.status)],
                             checks=[(False, "Answers this desk's one-time challenge, for this desk",
                                      "यस काउन्टरको एकपटके चुनौतीको उत्तर")]))

    creds_ok = all(s == "SUCCESS" for s in statuses)
    holder_ok = res.ok or (creds_ok and res.status == "SUCCESS")
    checks = [
        (all(s not in ("INVALID",) for s in statuses), "Signed by Kathmandu University (did:web), untampered",
         "काठमाडौं विश्वविद्यालयद्वारा हस्ताक्षरित, परिवर्तन नगरिएको"),
        ("EXPIRED" not in statuses, "Within its validity period", "मान्य अवधिभित्र"),
        ("REVOKED" not in statuses, "Not revoked by the university", "विश्वविद्यालयद्वारा रद्द नगरिएको"),
        (holder_ok, "Presented by the holder: signed with the wallet key these credentials were issued to",
         "धारकले नै प्रस्तुत गरेको: प्रमाणपत्र जारी भएको वालेटको साँचोले हस्ताक्षरित"),
        (True, "Fresh: answers this desk's one-time challenge (not a replay)",
         "ताजा: यस काउन्टरको एकपटके चुनौतीको उत्तर (पुनः प्रयोग होइन)"),
    ]
    for bad in ("REVOKED", "EXPIRED", "INVALID"):
        if bad in statuses:
            en, ne = STATUS_TEXT[bad]
            css = {"REVOKED": "revoked", "EXPIRED": "expired"}.get(bad, "rejected")
            return done(Decision(False, bad, css, f"Not accepted — {en}", f"अस्वीकृत — {ne}",
                                 reasons=[(en, ne)], checks=checks))
    if not holder_ok:
        return done(Decision(False, "INVALID", "rejected", "Not accepted — not presented by the holder",
                             "अस्वीकृत — धारकले प्रस्तुत गरेको होइन",
                             reasons=[("The credentials are genuine, but the presentation was not signed by the wallet "
                                       "they were issued to (a copied credential).",
                                       "प्रमाणपत्र सक्कली हो, तर जारी भएको वालेटले हस्ताक्षर गरेको छैन (प्रतिलिपि)।")],
                             checks=checks))

    satisfied = any(set(g) <= set(presented) for g in policy.request_groups)
    checks.append((satisfied, "The credentials this desk asked for", "यस काउन्टरले मागेका प्रमाणपत्र"))
    if not satisfied:
        wanted = " or ".join(" + ".join(CREDENTIAL_TYPES[t].label_en for t in g) for g in policy.request_groups)
        return done(Decision(False, "WRONG_TYPE", "rejected", "Not accepted — wrong credentials",
                             "अस्वीकृत — गलत प्रमाणपत्र", reasons=[(f"This desk needs: {wanted}", f"आवश्यक: {wanted}")],
                             checks=checks))

    subjects = {}
    for t, c in creds:
        if t:
            subjects[t.config_id] = c["vc"].get("credentialSubject", {})
    ids = {s.get("student_id") for s in subjects.values() if s.get("student_id")}
    if len(ids) > 1:
        checks.append((False, "All credentials belong to the same student", "सबै प्रमाणपत्र एउटै विद्यार्थीका"))
        return done(Decision(False, "POLICY_FAILED", "rejected", "Not accepted — credentials of different students",
                             "अस्वीकृत — फरक विद्यार्थीका प्रमाणपत्र",
                             reasons=[("The credentials name different students.", "प्रमाणपत्रहरूमा फरक विद्यार्थी।")],
                             checks=checks))
    merged = {}
    for s in subjects.values():
        merged.update(s)
    failures = [f for f in (rule(merged) for rule in policy.rules) if f]
    for en, ne in policy.rule_descriptions[1:]:
        checks.append((not failures, en, ne))
    claims, seen = [], set()
    for t in subjects:
        for k in policy.disclose.get(t, ()):
            if k not in seen:
                seen.add(k)
                claims.append({"key": k, "value": subjects[t].get(k, ""), "en": label(k), "ne": label(k, "ne")})
    if failures:
        return done(Decision(False, "POLICY_FAILED", "rejected", "Not accepted — requirement not met",
                             "अस्वीकृत — सर्त पूरा भएन", reasons=failures, claims=claims, checks=checks))
    return done(Decision(True, "SUCCESS", "accepted", "Accepted — presented by the holder",
                         "स्वीकृत — धारकले नै प्रस्तुत गरेको", claims=claims, checks=checks))
