#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
CA_CERT="${CA_CERT:-${ROOT_DIR}/certs/ca.crt}"
SSH_USER="${SSH_USER:-root}"
SSH_OPTS="${SSH_OPTS:--o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null}"
RESTART_DOCKER="${RESTART_DOCKER:-1}"
RESTART_CONTAINERD="${RESTART_CONTAINERD:-1}"

REGISTRY_INPUT=""
NODES_INPUT=""

usage() {
  cat <<EOF
用法:
  $0 --registry https://<host>:<port> --nodes <ip1,ip2,...>

参数:
  --registry   仓库地址（必须包含协议和端口），例如 https://10.0.0.12:688
  --nodes      目标节点列表，逗号分隔，例如 10.0.0.11,10.0.0.12

环境变量:
  CA_CERT              CA 证书路径，默认 certs/ca.crt
  SSH_USER             SSH 用户，默认 root
  SSH_OPTS             SSH 参数
  RESTART_DOCKER       1=重启 docker，0=不重启
  RESTART_CONTAINERD   1=重启 containerd，0=不重启
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --registry)
      REGISTRY_INPUT="${2:-}"
      shift 2
      ;;
    --nodes)
      NODES_INPUT="${2:-}"
      shift 2
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "未知参数: $1"
      usage
      exit 1
      ;;
  esac
done

if [[ -z "${REGISTRY_INPUT}" || -z "${NODES_INPUT}" ]]; then
  usage
  exit 1
fi

if [[ ! -f "${CA_CERT}" ]]; then
  echo "未找到 CA 证书: ${CA_CERT}"
  echo "请先执行 scripts/tls/init-ca.sh 与 scripts/tls/issue-server-cert.sh"
  exit 1
fi

registry_no_scheme="${REGISTRY_INPUT#https://}"
registry_no_scheme="${registry_no_scheme#http://}"
registry_host="${registry_no_scheme%%:*}"
registry_port="${registry_no_scheme##*:}"
if [[ "${registry_host}" == "${registry_no_scheme}" ]]; then
  echo "--registry 必须包含端口，例如 https://10.0.0.12:688"
  exit 1
fi
registry_host_port="${registry_host}:${registry_port}"

IFS=',' read -r -a NODE_LIST <<< "${NODES_INPUT}"
if [[ ${#NODE_LIST[@]} -eq 0 ]]; then
  echo "--nodes 为空"
  exit 1
fi

for raw_node in "${NODE_LIST[@]}"; do
  node="$(echo "${raw_node}" | xargs)"
  [[ -z "${node}" ]] && continue

  target="${SSH_USER}@${node}"
  echo "==== 开始分发 ${target} ===="

  scp ${SSH_OPTS} "${CA_CERT}" "${target}:/tmp/miniregistry-ca.crt"

  ssh ${SSH_OPTS} "${target}" \
    "set -euo pipefail;
     REGISTRY_HOST='${registry_host}';
     REGISTRY_PORT='${registry_port}';
     REGISTRY_HOST_PORT='${registry_host_port}';
     RESTART_DOCKER='${RESTART_DOCKER}';
     RESTART_CONTAINERD='${RESTART_CONTAINERD}';

     if command -v docker >/dev/null 2>&1; then
       mkdir -p /etc/docker/certs.d/\${REGISTRY_HOST_PORT};
       cp /tmp/miniregistry-ca.crt /etc/docker/certs.d/\${REGISTRY_HOST_PORT}/ca.crt;
       if [ \"\${RESTART_DOCKER}\" = \"1\" ]; then
         systemctl restart docker || true;
       fi;
       echo '[docker] trust installed';
     fi;

     if command -v containerd >/dev/null 2>&1 || [ -f /etc/containerd/config.toml ]; then
       mkdir -p /etc/containerd/certs.d/\${REGISTRY_HOST_PORT};
       cp /tmp/miniregistry-ca.crt /etc/containerd/certs.d/\${REGISTRY_HOST_PORT}/ca.crt;
       cat > /etc/containerd/certs.d/\${REGISTRY_HOST_PORT}/hosts.toml <<EOF
server = \"https://\${REGISTRY_HOST_PORT}\"

[host.\"https://\${REGISTRY_HOST_PORT}\"]
  capabilities = [\"pull\", \"resolve\", \"push\"]
  ca = \"/etc/containerd/certs.d/\${REGISTRY_HOST_PORT}/ca.crt\"
EOF
       if [ \"\${RESTART_CONTAINERD}\" = \"1\" ]; then
         systemctl restart containerd || true;
       fi;
       echo '[containerd] trust installed';
     fi;

     rm -f /tmp/miniregistry-ca.crt"

  echo "==== 完成 ${target} ===="
done

echo "全部节点证书分发完成。"
