#!/usr/bin/env bash
# Build the local JSON-LD context cache for Inji Certify / Inji Verify.
#
# WHY: inji-verify-service 1.0.0-rc.1 downloads https://www.w3.org/ns/credentials/v2 on
# EVERY verification. w3.org rate-limits bursts (measured: 32 of 40 rapid requests -> HTTP 429),
# which surfaces as INVALID / ERROR verifications during demos and tests.
#
# WHAT: an nginx container answers as www.w3.org on a private Docker network (ctx_net) that only
# Certify and Verify join. It serves pinned copies of the W3C contexts, and proxies+caches any
# other www.w3.org path. The two JVMs trust a local CA via a patched cacerts file.
# Configuration only — no Inji code changes. Re-run safely; existing CA/certs are reused.
#
# Usage: ./build.sh            (then: cd .. && ./start.sh)
# Apache 2.0 License.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p certs truststore www.w3.org/ns/credentials www.w3.org/2018/credentials www.w3.org/ns/did

# 1. Local CA + server certificate for www.w3.org (10 years; local use only) -----------------
if [ ! -f certs/ku-local-ca.pem ]; then
  openssl req -x509 -newkey rsa:2048 -nodes -days 3650 -subj "/CN=KU-VC Local Context Cache CA" \
    -keyout certs/ku-local-ca.key -out certs/ku-local-ca.pem 2>/dev/null
fi
if [ ! -f certs/www.w3.org.pem ]; then
  openssl req -newkey rsa:2048 -nodes -subj "/CN=www.w3.org" \
    -keyout certs/www.w3.org.key -out certs/www.w3.org.csr 2>/dev/null
  printf 'subjectAltName=DNS:www.w3.org\nextendedKeyUsage=serverAuth\n' > certs/san.ext
  openssl x509 -req -in certs/www.w3.org.csr -CA certs/ku-local-ca.pem -CAkey certs/ku-local-ca.key \
    -CAcreateserial -days 3650 -extfile certs/san.ext -out certs/www.w3.org.pem 2>/dev/null
  rm -f certs/www.w3.org.csr certs/san.ext
fi
# Internal HTTPS name for Inji Certify. Mimoto rc.1 refuses a non-HTTPS credential_endpoint
# (CredentialApiClient.requireHttpsCredentialEndpoint), so certify-nginx also serves 443 with this cert.
if [ ! -f certs/certify-nginx.pem ]; then
  openssl req -newkey rsa:2048 -nodes -subj "/CN=certify-nginx"     -keyout certs/certify-nginx.key -out certs/certify-nginx.csr 2>/dev/null
  printf 'subjectAltName=DNS:certify-nginx
extendedKeyUsage=serverAuth
' > certs/san.ext
  openssl x509 -req -in certs/certify-nginx.csr -CA certs/ku-local-ca.pem -CAkey certs/ku-local-ca.key     -CAcreateserial -days 3650 -extfile certs/san.ext -out certs/certify-nginx.pem 2>/dev/null
  rm -f certs/certify-nginx.csr certs/san.ext
fi
chmod 644 certs/*.pem certs/www.w3.org.key certs/certify-nginx.key

# 2. Pinned W3C contexts (polite fetch with back-off; w3.org rate-limits) ---------------------
fetch() {
  local url="$1" out="$2"
  [ -s "$out" ] && { echo "  pinned  $url"; return; }
  for wait in 0 5 15 30 60; do
    sleep "$wait"
    if curl -sf -A "KU-VC-context-cache/1.0" -H "Accept: application/ld+json" "$url" -o "$out.tmp" \
       && python3 -c "import json,sys; json.load(open(sys.argv[1]))" "$out.tmp"; then
      mv "$out.tmp" "$out"; echo "  fetched $url"; return
    fi
  done
  rm -f "$out.tmp"; echo "  FAILED  $url (rate-limited? re-run later)"; return 1
}
echo "Pinning W3C contexts…"
fetch https://www.w3.org/ns/credentials/v2      www.w3.org/ns/credentials/v2
fetch https://www.w3.org/2018/credentials/v1    www.w3.org/2018/credentials/v1
fetch https://www.w3.org/ns/did/v1              www.w3.org/ns/did/v1

# 3. Truststores = each image's own cacerts + the local CA ------------------------------------
patch_truststore() {
  local image="$1" out="$2"
  docker run --rm --user root --entrypoint sh -v "$PWD:/w" "$image" -c "
    cp \$JAVA_HOME/lib/security/cacerts /w/truststore/$out &&
    keytool -importcert -noprompt -storepass changeit -alias ku-local-ca \
      -file /w/certs/ku-local-ca.pem -keystore /w/truststore/$out >/dev/null &&
    chmod 644 /w/truststore/$out"
  echo "  truststore/$out  ($image + KU local CA)"
}
echo "Building Java truststores…"
rm -f truststore/*-cacerts
patch_truststore injistack/inji-verify-service:1.0.0-rc.1 verify-cacerts
patch_truststore injistack/inji-certify-with-plugins:1.0.0-rc.1 certify-cacerts
patch_truststore injistack/mimoto:1.0.0-rc.1 mimoto-cacerts
echo "Done. Restart the stack: cd .. && ./start.sh"
