#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
PKI_DIR="${PKI_DIR:-${ROOT_DIR}/certs/pki}"
CA_DIR="${PKI_DIR}/ca"
CA_KEY="${CA_DIR}/ca.key"
CA_CERT="${CA_DIR}/ca.crt"
CA_SUBJECT="${CA_SUBJECT:-/C=CN/ST=ZJ/L=HZ/O=MiniRegistry/OU=DevOps/CN=MiniRegistry-CA}"
CA_DAYS="${CA_DAYS:-3650}"

mkdir -p "${CA_DIR}"

if [[ -f "${CA_KEY}" || -f "${CA_CERT}" ]]; then
  echo "CA 已存在：${CA_DIR}"
  echo "如需重建，请先手动删除 ${CA_DIR}/ca.key 和 ${CA_DIR}/ca.crt"
  exit 0
fi

openssl genrsa -out "${CA_KEY}" 4096
openssl req -x509 -new -nodes -key "${CA_KEY}" -sha256 -days "${CA_DAYS}" -out "${CA_CERT}" -subj "${CA_SUBJECT}"

chmod 600 "${CA_KEY}"
chmod 644 "${CA_CERT}"

echo "CA 初始化完成："
echo "  key:  ${CA_KEY}"
echo "  cert: ${CA_CERT}"
