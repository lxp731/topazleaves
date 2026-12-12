# Podman 初始化

## 设置 podman 短前缀拉取和镜像加速
```bash
vim ~/.config/containers/registries.conf
```

```ini
# --- 短前缀：未写 registry 时按顺序搜索这些仓库 ---
# 只保留 docker.io，这样 `podman pull nginx` 等价于 docker.io/library/nginx
# 且只有一个搜索项时 podman 不会交互式询问。
unqualified-search-registries = ["docker.io"]

# --- 镜像加速：docker.io 走镜像站，失败后自动回退官方源 ---
[[registry]]
prefix = "docker.io"
location = "docker.io"

[[registry.mirror]]
location = "docker.xuanyuan.me"

[[registry.mirror]]
location = "docker.1ms.run"

[[registry.mirror]]
location = "docker.m.daocloud.io"

[[registry]]
prefix = "ghcr.io"
location = "ghcr.io"

[[registry.mirror]]
location = "ghcr.m.daocloud.io"
```

## 设置 podman 禁用宿主机代理
```bash
vim ~/.config/containers/containers.conf
```
```ini
[containers]
# 禁用自动继承宿主机代理变量（关键）
http_proxy = false
https_proxy = false
HTTP_PROXY = false
HTTPS_PROXY = false
```

## 设置 podman 存储
```bash
vim ~/.config/containers/storage.conf
```
```ini
[storage]
driver = "overlay"
```