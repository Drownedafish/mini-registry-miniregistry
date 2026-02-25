# MiniRegistry

轻量级 Docker 镜像仓库管理系统 — 比 Harbor 更轻量，比裸 Registry 更好用。

## 特性

- **完整的 Web 管理界面** — 镜像浏览、删除、更名、搜索、标签分类
- **兼容 Docker 标准协议** — 支持 `docker login / push / pull`
- **单镜像部署** — 一个容器包含全部服务（Nginx + FastAPI + Registry 引擎）
- **资源占用低** — 无需外部数据库，SQLite 存储元数据
- **项目/目录管理** — 类似 Harbor 的项目分组和标签系统

## 快速开始

### 1. 准备配置

```bash
cd mini-registry
cp .env.example .env
# 编辑 .env，修改 EXTERNAL_URL 为你的服务器地址
```

### 2. 启动服务

```bash
docker-compose up -d
```

服务启动后访问 `http://<your-server>:688`，使用默认账号 `admin / admin123` 登录。

镜像数据持久化存储在宿主机 `/data/repo-data/` 目录下。

### 3. 配置 Docker 客户端

HTTP 模式下需要添加 insecure-registry 配置：

```bash
# 编辑 /etc/docker/daemon.json
{
  "insecure-registries": ["<your-server>:688"]
}

# 重启 Docker
sudo systemctl restart docker
```

### 4. 使用镜像仓库

```bash
# 登录
docker login <your-server>:688 -u admin

# 推送镜像
docker tag my-app:latest <your-server>:688/myproject/my-app:v1.0
docker push <your-server>:688/myproject/my-app:v1.0

# 拉取镜像
docker pull <your-server>:688/myproject/my-app:v1.0
```

## 技术架构

单一 Docker 镜像，内部通过 supervisord 管理以下进程：

| 组件 | 技术 | 说明 |
|---|---|---|
| 前端 | Vue 3 + Element Plus | 现代化 Web 管理界面 |
| 后端 | Python FastAPI | REST API + 内嵌 Registry V2 引擎 |
| 数据库 | SQLite | 元数据存储，零配置 |
| 反向代理 | Nginx | 统一入口，端口 688 |

## 数据存储

所有持久化数据存储在宿主机 `/data/repo-data/` 下：

```
/data/repo-data/
├── registry/    # 镜像层存储（占用空间最大）
├── db/          # SQLite 数据库（miniregistry.db）
└── uploads/     # 临时上传文件
```

### 备份

```bash
# 停止服务
docker-compose stop

# 备份整个数据目录
tar czf miniregistry-backup-$(date +%Y%m%d).tar.gz -C /data repo-data/

# 启动服务
docker-compose start
```

## 环境变量

| 变量 | 默认值 | 说明 |
|---|---|---|
| `EXTERNAL_PORT` | 688 | 对外端口 |
| `EXTERNAL_URL` | http://localhost:688 | 外部访问地址（生成 pull 命令用） |
| `ADMIN_USERNAME` | admin | 管理员用户名 |
| `ADMIN_PASSWORD` | admin123 | 管理员密码 |
| `SECRET_KEY` | (随机) | JWT 签名密钥，生产环境必须修改 |

## 许可证

MIT
