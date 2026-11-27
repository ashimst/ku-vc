#!/usr/bin/env bash
# Build the local JSON-LD context & did:web cache for Inji Certify / Inji Verify.
# Configuration only — no Inji code changes. Re-run safely; existing CA/certs are reused.
# Usage: ./build.sh            (then: cd .. && ./start.sh)
# Apache 2.0 License.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p certs truststore www.w3.org/ns/credentials www.w3.org/2018/credentials www.w3.org/ns/did ashimst.github.io/ku-vc/contexts w3id.org/security/suites/ed25519-2020 w3id.org/security/suites/jws-2020

# 1. Local CA + multi-SAN server certificate for www.w3.org, ashimst.github.io, w3id.org (10 years; local use only)
#    certs/ and truststore/ are generated per machine and NOT committed (.gitignore): the CA key would
#    let anyone impersonate these hosts to Certify, Verify and Mimoto.
if [ ! -f certs/ku-local-ca.pem ] || [ ! -f certs/ku-local-ca.key ]; then
  openssl req -x509 -newkey rsa:2048 -nodes -days 3650 -subj "/CN=KU-VC Local Context Cache CA" \
    -keyout certs/ku-local-ca.key -out certs/ku-local-ca.pem 2>/dev/null
  rm -f certs/www.w3.org.pem certs/certify-nginx.pem          # re-issue both under the new CA
fi
chmod 600 certs/ku-local-ca.key
issued_by_ca() { [ -f "$1.pem" ] && [ -f "$1.key" ] && openssl verify -CAfile certs/ku-local-ca.pem "$1.pem" >/dev/null 2>&1; }
issued_by_ca certs/www.w3.org     || rm -f certs/www.w3.org.pem
issued_by_ca certs/certify-nginx  || rm -f certs/certify-nginx.pem
if [ ! -f certs/www.w3.org.pem ] || ! openssl x509 -in certs/www.w3.org.pem -noout -text | grep -q "ashimst.github.io"; then
  openssl req -newkey rsa:2048 -nodes -subj "/CN=www.w3.org" \
    -keyout certs/www.w3.org.key -out certs/www.w3.org.csr 2>/dev/null
  printf 'subjectAltName=DNS:www.w3.org,DNS:ashimst.github.io,DNS:w3id.org\nextendedKeyUsage=serverAuth\n' > certs/san.ext
  openssl x509 -req -in certs/www.w3.org.csr -CA certs/ku-local-ca.pem -CAkey certs/ku-local-ca.key \
    -CAcreateserial -days 3650 -extfile certs/san.ext -out certs/www.w3.org.pem 2>/dev/null
  rm -f certs/www.w3.org.csr certs/san.ext
fi
if [ ! -f certs/certify-nginx.pem ]; then
  openssl req -newkey rsa:2048 -nodes -subj "/CN=certify-nginx" \
    -keyout certs/certify-nginx.key -out certs/certify-nginx.csr 2>/dev/null
  printf 'subjectAltName=DNS:certify-nginx\nextendedKeyUsage=serverAuth\n' > certs/san.ext
  openssl x509 -req -in certs/certify-nginx.csr -CA certs/ku-local-ca.pem -CAkey certs/ku-local-ca.key \
    -CAcreateserial -days 3650 -extfile certs/san.ext -out certs/certify-nginx.pem 2>/dev/null
  rm -f certs/certify-nginx.csr certs/san.ext
fi
chmod 644 certs/*.pem certs/www.w3.org.key certs/certify-nginx.key

# 2. Pinned W3C contexts (polite fetch with back-off; w3.org rate-limits)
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

echo "Pinning KU did:web & local JSON-LD contexts for offline verification…"
cp -f ../../did-web/output/did.json ashimst.github.io/ku-vc/did.json
cp -f ../../credential-templates/*-context.json ashimst.github.io/ku-vc/contexts/
# The logo too: Mimoto renders Inji Web's PDF card server-side and fetches it from this host.
cp -f ../../credential-templates/ku_logo.png ashimst.github.io/ku-vc/ku_logo.png
if [ -f ../../kuvc/contexts/w3id.org_security_suites_ed25519-2020_v1.json ]; then
  cp -f ../../kuvc/contexts/w3id.org_security_suites_ed25519-2020_v1.json w3id.org/security/suites/ed25519-2020/v1
else
  fetch https://w3id.org/security/suites/ed25519-2020/v1 w3id.org/security/suites/ed25519-2020/v1
fi
if [ -f ../../kuvc/contexts/w3id.org_security_suites_jws-2020_v1.json ]; then
  cp -f ../../kuvc/contexts/w3id.org_security_suites_jws-2020_v1.json w3id.org/security/suites/jws-2020/v1
else
  fetch https://w3id.org/security/suites/jws-2020/v1 w3id.org/security/suites/jws-2020/v1
fi

# 3. Truststores = each image's own cacerts + the local CA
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
