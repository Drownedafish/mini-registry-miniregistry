#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
PKI_DIR="${PKI_DIR:-${ROOT_DIR}/certs/pki}"
CA_DIR="${PKI_DIR}/ca"
SERVER_DIR="${PKI_DIR}/server"
CERTS_DIR="${ROOT_DIR}/certs"

CA_KEY="${CA_DIR}/ca.key"
CA_CERT="${CA_DIR}/ca.crt"
SERVER_KEY="${SERVER_DIR}/server.key"
SERVER_CSR="${SERVER_DIR}/server.csr"
SERVER_CERT="${SERVER_DIR}/server.crt"
SERVER_EXT="${SERVER_DIR}/server.ext"
SERVER_SUBJECT="${SERVER_SUBJECT:-/C=CN/ST=ZJ/L=HZ/O=MiniRegistry/OU=Registry/CN=miniregistry-server}"
CERT_DAYS="${CERT_DAYS:-825}"

REGISTRY_HOST_PORT="${REGISTRY_HOST_PORT:-${1:-}}"
if [[ -z "${REGISTRY_HOST_PORT}" ]]; then
  echo "用法: REGISTRY_HOST_PORT=<host:port> $0"
  echo "示例: REGISTRY_HOST_PORT=10.0.0.12:688 $0"
  exit 1
fi

HOST="${REGISTRY_HOST_PORT%%:*}"
if [[ "${HOST}" == "${REGISTRY_HOST_PORT}" ]]; then
  HOST="${REGISTRY_HOST_PORT}"
fi

if [[ ! -f "${CA_KEY}" || ! -f "${CA_CERT}" ]]; then
  echo "未检测到 CA，请先执行 scripts/tls/init-ca.sh"
  exit 1
fi

mkdir -p "${SERVER_DIR}" "${CERTS_DIR}"

if [[ "${HOST}" =~ ^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
  SAN_LINE="subjectAltName=IP:${HOST}"
else
  SAN_LINE="subjectAltName=DNS:${HOST}"
fi

cat > "${SERVER_EXT}" <<EOF
authorityKeyIdentifier=keyid,issuer
basicConstraints=CA:FALSE
keyUsage=digitalSignature,keyEncipherment
extendedKeyUsage=serverAuth
${SAN_LINE}
EOF

openssl genrsa -out "${SERVER_KEY}" 2048
openssl req -new -key "${SERVER_KEY}" -out "${SERVER_CSR}" -subj "${SERVER_SUBJECT}"
openssl x509 -req \
  -in "${SERVER_CSR}" \
  -CA "${CA_CERT}" \
  -CAkey "${CA_KEY}" \
  -CAcreateserial \
  -out "${SERVER_CERT}" \
  -days "${CERT_DAYS}" \
  -sha256 \
  -extfile "${SERVER_EXT}"

chmod 600 "${SERVER_KEY}"
chmod 644 "${SERVER_CERT}"

cp "${SERVER_CERT}" "${CERTS_DIR}/server.crt"
cp "${SERVER_KEY}" "${CERTS_DIR}/server.key"
cp "${CA_CERT}" "${CERTS_DIR}/ca.crt"

echo "服务器证书签发完成："
echo "  cert: ${CERTS_DIR}/server.crt"
echo "  key:  ${CERTS_DIR}/server.key"
echo "  ca:   ${CERTS_DIR}/ca.crt"
