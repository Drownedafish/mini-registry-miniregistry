#!/bin/sh
# 确保所有数据子目录存在
mkdir -p /data/registry /data/db /data/uploads /data/logs
exec supervisord -n -c /etc/supervisor/conf.d/miniregistry.conf
