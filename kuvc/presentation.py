"""Verifiable Presentations (OpenID4VP) with MOSIP Inji Verify.

Why: a single credential in a QR can be screenshotted and replayed by anyone. In a
presentation the holder signs, with the key the credentials are bound to, a one-time
challenge from the desk. Inji Verify then checks:
  * every credential (issuer signature, validity, revocation),
  * the presentation signature, the challenge (nonce) and the audience (domain = client_id),
  * holder binding: the presentation key is the key in each credentialSubject.id.

Verifier side  : create_request(), request_status(), request_result()
Holder side    : build_presentation() (Python reference of what the browser wallet does)

Proof format   : JsonWebSignature2020, ES256, holder did:jwk, VC Data Model 2.0 context,
                 URDNA2015 canonicalisation (detached JWS, b64=false).
Apache 2.0 License.
"""
import base64
import hashlib
import json
import secrets
import time
from dataclasses import dataclass
from pathlib import Path

import requests

from . import config

VP_CONTEXT = ["https://www.w3.org/ns/credentials/v2", "https://w3id.org/security/suites/jws-2020/v1"]
CLIENT_ID = config.VERIFIER_CLIENT_ID
CONTEXTS_DIR = Path(__file__).resolve().parent / "contexts"


# --------------------------------------------------------------------------- verifier side
def dcql_for(groups: list[list[str]], claims: dict[str, list[str]] | None = None) -> dict:
    """DCQL query. `groups` is a list of alternatives; each alternative is a list of credential
    types that must ALL be presented. [["A"], ["B"]] = A or B; [["A", "B"]] = A and B."""
    types = list(dict.fromkeys(t for g in groups for t in g))
    qid = {t: f"q_{t}" for t in types}
    credentials = []
    for t in types:
        q = {"id": qid[t], "format": "ldp_vc", "meta": {"type_values": [[t]]}}
        if claims and claims.get(t):
            # Inji Verify resolves ldp_vc claim paths relative to credentialSubject
            q["claims"] = [{"path": [c]} for c in claims[t]]
        credentials.append(q)
    query = {"credentials": credentials}
    if len(groups) > 1 or len(types) > 1:
        query["credential_sets"] = [{"options": [[qid[t] for t in g] for g in groups], "required": True}]
    return query


def create_request(groups: list[list[str]], claims: dict | None = None) -> dict:
    """Ask Inji Verify for a new presentation request. Returns its response
    (transactionId, requestId, authorizationDetails{clientId, nonce, responseUri, dcqlQuery}, expiresAt)."""
    body = {"clientId": CLIENT_ID, "nonce": secrets.token_urlsafe(24), "dcqlQuery": dcql_for(groups, claims)}
    r = requests.post(f"{config.VERIFY_URL}/v2/vp-request", json=body, timeout=config.HTTP_TIMEOUT)
    if r.status_code not in (200, 201):
        raise RuntimeError(f"Inji Verify refused the request ({r.status_code}): {r.text[:300]}")
    return r.json()


def request_status(request_id: str) -> str:
    """ACTIVE while waiting, VP_SUBMITTED once the wallet answered, EXPIRED after timeout."""
    r = requests.get(f"{config.VERIFY_URL}/vp-request/{request_id}/status", timeout=config.HTTP_TIMEOUT + 60)
    return r.json().get("status", "UNKNOWN") if r.status_code == 200 else f"HTTP_{r.status_code}"


@dataclass
class PresentationResult:
    status: str                    # SUCCESS | FAILED | an Inji Verify error code
    credentials: list[dict]        # [{"vc": {...}, "status": "SUCCESS" | "EXPIRED" | "REVOKED" | "INVALID"}]
    detail: str = ""

    @property
    def ok(self) -> bool:
        return self.status == "SUCCESS"


def request_result(transaction_id: str) -> PresentationResult:
    r = requests.get(f"{config.VERIFY_URL}/vp-result/{transaction_id}", timeout=config.HTTP_TIMEOUT)
    data = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
    if r.status_code != 200:
        return PresentationResult(data.get("errorCode", f"HTTP_{r.status_code}"), [], data.get("errorMessage", ""))
    creds = []
    for item in data.get("vcResults", []):
        vc = item.get("vc")
        creds.append({"vc": json.loads(vc) if isinstance(vc, str) else vc,
                      "status": item.get("verificationStatus", "INVALID")})
    return PresentationResult(data.get("vpResultStatus", "FAILED"), creds)


# --------------------------------------------------------------------------- holder side (reference)
def _b64u(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def document_loader(url, options=None):
    """Pinned JSON-LD contexts only (kuvc/contexts). Same files the browser wallet uses."""
    path = CONTEXTS_DIR / context_filename(url)
    if not path.is_file():
        raise ValueError(f"JSON-LD context not pinned: {url}")
    return {"contentType": "application/ld+json", "contextUrl": None, "documentUrl": url,
            "document": json.loads(path.read_text(encoding="utf-8"))}


def context_filename(url: str) -> str:
    return url.replace("https://", "").replace("/", "_") + ".json"


def canonize(doc: dict) -> str:
    from pyld import jsonld
    return jsonld.normalize(doc, {"algorithm": "URDNA2015", "format": "application/n-quads",
                                  "documentLoader": document_loader})


def build_presentation(vcs: list[dict], private_key, kid: str, challenge: str, domain: str) -> dict:
    """A JsonWebSignature2020 VP signed with an EC P-256 key (cryptography's EllipticCurvePrivateKey)."""
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature

    vp = {"@context": VP_CONTEXT, "type": ["VerifiablePresentation"], "holder": kid.split("#")[0],
          "verifiableCredential": vcs}
    opts = {"type": "JsonWebSignature2020", "created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "challenge": challenge, "domain": domain, "proofPurpose": "authentication", "verificationMethod": kid}
    signing_input = (hashlib.sha256(canonize({"@context": VP_CONTEXT, **opts}).encode()).digest()
                     + hashlib.sha256(canonize(vp).encode()).digest())
    header = _b64u(json.dumps({"alg": "ES256", "b64": False, "crit": ["b64"]}, separators=(",", ":")).encode())
    r, s = decode_dss_signature(private_key.sign(header.encode() + b"." + signing_input, ec.ECDSA(hashes.SHA256())))
    vp["proof"] = {**opts, "jws": f"{header}..{_b64u(r.to_bytes(32, 'big') + s.to_bytes(32, 'big'))}"}
    return vp


def vp_token(request: dict, vcs_by_query: dict[str, list[dict]], private_key, kid: str) -> str:
    """vp_token for a direct_post answer: {query_id: [VP]}; one VP per query, all signed with the same key."""
    ad = request["authorizationDetails"]
    return json.dumps({qid: [build_presentation(vcs, private_key, kid, ad["nonce"], ad["clientId"])]
                       for qid, vcs in vcs_by_query.items()})


def submit(request: dict, token: str) -> requests.Response:
    """direct_post the vp_token to Inji Verify (state = requestId)."""
    return requests.post(f"{config.VERIFY_URL}/v2/vp-submission/direct-post",
                         data={"vp_token": token, "state": request["requestId"]}, timeout=config.HTTP_TIMEOUT)
