# MiniRegistry

轻量级 Docker 镜像仓库管理系统，默认提供 HTTPS 访问与私有 CA 信任分发能力。

## 特性

- **完整 Web 管理界面**：镜像浏览、删除、重打 Tag、搜索、标签分类
- **Docker 标准协议兼容**：支持 `docker login / push / pull`
- **单镜像部署**：一个容器包含 Nginx + FastAPI + Registry 引擎
- **低资源占用**：SQLite 存储元数据，无需外部数据库
- **TLS 默认启用**：通过自签 CA + 客户端信任分发，避免依赖 `insecure-registries`

## 快速开始（HTTPS 默认）

### 1) 准备配置

```bash
cd mini-registry
cp .env.example .env
# 编辑 .env，将 EXTERNAL_URL 设置为实际地址（示例：https://10.0.0.12:688）
```

### 2) 初始化 CA 并签发服务器证书

```bash
./scripts/tls/init-ca.sh
REGISTRY_HOST_PORT=10.0.0.12:688 ./scripts/tls/issue-server-cert.sh
```

执行完成后会生成：

- `certs/server.crt`
- `certs/server.key`
- `certs/ca.crt`

### 3) 启动服务

```bash
docker-compose up -d
```

启动后访问 `https://<your-server>:688`，默认账号 `admin / admin123`。

### 4) 分发客户端信任（Docker + containerd）

```bash
./scripts/tls/distribute-trust.sh --registry https://10.0.0.12:688 --nodes 10.0.0.21,10.0.0.22
```

脚本会自动在目标节点写入：

- Docker: `/etc/docker/certs.d/<host:port>/ca.crt`
- containerd: `/etc/containerd/certs.d/<host:port>/ca.crt` 与 `hosts.toml`

### 5) 使用镜像仓库

```bash
docker login <your-server>:688 -u admin
docker tag my-app:latest <your-server>:688/myproject/my-app:v1.0
docker push <your-server>:688/myproject/my-app:v1.0
docker pull <your-server>:688/myproject/my-app:v1.0
```

## TLS 验证

```bash
curl -vk https://<your-server>:688/v2/
```

预期返回 `401`，并且 `WWW-Authenticate` 中的 `realm` 为 `https://.../api/v1/auth/token`。

## 技术架构

| 组件 | 技术 | 说明 |
|---|---|---|
| 前端 | Vue 3 + Element Plus | Web 管理界面 |
| 后端 | Python FastAPI | REST API + 内嵌 Registry V2 |
| 数据库 | SQLite | 元数据存储 |
| 反向代理 | Nginx | HTTPS 统一入口（默认 688） |

## 数据存储

数据默认持久化在宿主机 `/data/repo-data/`：

```text
/data/repo-data/
├── registry/    # 镜像层存储
├── db/          # SQLite 数据库（miniregistry.db）
└── uploads/     # 临时上传文件
```

## 环境变量

| 变量 | 默认值 | 说明 |
|---|---|---|
| `EXTERNAL_PORT` | 688 | 对外端口 |
| `EXTERNAL_URL` | https://localhost:688 | 外部访问地址（用于 token realm 与 pull 命令） |
| `ADMIN_USERNAME` | admin | 管理员用户名 |
| `ADMIN_PASSWORD` | admin123 | 管理员密码 |
| `SECRET_KEY` | (随机) | JWT 签名密钥，生产环境必须修改 |

## 许可证

MIT
