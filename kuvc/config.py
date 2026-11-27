"""Environment-driven settings. Defaults target the host (WSL) ports, so the CLI and
pytest work out of the box; docker-compose overrides them with internal service names."""
import os


def _env(key: str, default: str) -> str:
    return os.environ.get(key, default).rstrip("/")


AUTH_URL = _env("KUVC_AUTH_URL", "http://localhost:8088")
CERTIFY_URL = _env("KUVC_CERTIFY_URL", "http://localhost:8090/v1/certify")
VERIFY_URL = _env("KUVC_VERIFY_URL", "http://localhost:8080/v1/verify")
# Audience Inji Certify expects inside the holder's proof-of-possession JWT.
PROOF_AUDIENCE = _env("KUVC_PROOF_AUDIENCE", "https://certify-nginx")
DATABASE_URL = os.environ.get(
    "KUVC_DATABASE_URL", "postgresql+psycopg2://postgres:postgres@database:5432/inji_certify"
)

# Browser-facing URLs (used to build links between the portal and verifier pages).
PUBLIC_ADMIN_URL = _env("PUBLIC_ADMIN_PORTAL_URL", "http://localhost:8501")
PUBLIC_VERIFIER_URL = _env("PUBLIC_VERIFIER_PAGES_URL", "http://localhost:8502")
PUBLIC_VERIFY_UI_URL = _env("PUBLIC_VERIFY_URL", "http://localhost:3000")
PUBLIC_AUTH_URL = _env("PUBLIC_AUTH_URL", "http://localhost:8088")          # KU student sign-in page
PUBLIC_HOME_URL = _env("PUBLIC_HOME_URL", "http://localhost:8500")          # demo home + documentation
PUBLIC_WALLET_URL = _env("PUBLIC_WALLET_URL", "http://localhost:8503")      # KU student wallet
PUBLIC_INJI_WEB_URL = _env("PUBLIC_INJI_WEB_URL", "http://localhost:3004")  # MOSIP Inji Web wallet

# Verifier desks, as other services reach them (desk directory, anonymous statistics).
VERIFIER_INTERNAL_URL = _env("KUVC_VERIFIER_URL", "http://localhost:8502")

# OpenID4VP client_id of the verifier desks. Inji Verify rc.1 signs presentation requests with the
# DID configured in INJI_DID_VERIFY_URI, which this POC set to KU's did:web; a real verifier has its own.
VERIFIER_CLIENT_ID = os.environ.get("KUVC_VERIFIER_CLIENT_ID", "did:web:ashimst.github.io:ku-vc")
# Inji Verify as the browser / Docker network see it (request_uri and response_uri use public addresses).
PUBLIC_VERIFY_API_URL = _env("PUBLIC_VERIFY_API_URL", "http://localhost:8080/v1/verify")

HTTP_TIMEOUT = float(os.environ.get("KUVC_HTTP_TIMEOUT", "30"))
