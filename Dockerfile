# ============================================================
# MiniRegistry — 单镜像多阶段构建
# Stage 1: 前端编译 (Node.js)
# Stage 2: 运行时 (Python + Nginx + supervisord)
# ============================================================

# ---- Stage 1: 前端构建 ----
FROM node:20-alpine AS frontend-builder

WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --ignore-scripts && npm rebuild
COPY frontend/ ./
RUN npm run build


# ---- Stage 2: 运行时 ----
FROM python:3.11-slim

# 安装 Nginx + supervisord
RUN apt-get update && apt-get install -y --no-install-recommends \
    nginx \
    supervisor \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Python 依赖
WORKDIR /app
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 后端代码
COPY backend/app/ ./app/

# 前端产物 → Nginx 静态目录
COPY --from=frontend-builder /build/dist /usr/share/nginx/html

# Nginx 配置
COPY nginx/nginx.conf /etc/nginx/nginx.conf
COPY nginx/conf.d/default.conf /etc/nginx/conf.d/default.conf
RUN rm -f /etc/nginx/sites-enabled/default

# supervisord 配置
COPY supervisord.conf /etc/supervisor/conf.d/miniregistry.conf

# 启动脚本（确保挂载目录下的子目录存在）
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

EXPOSE 688

CMD ["/entrypoint.sh"]
