# Podman uid & gid

Podman 会把宿主机中的普通用户映射为 Podman 容器中的用户，映射的规则写在 `/etc/subuid` 和 `/etc/subgid` 中。

```bash
❯ id knight
uid=1000(knight) gid=1000(knight)

❯ grep knight /etc/subuid /etc/subgid
/etc/subuid:knight:100000:65536
/etc/subgid:knight:100000:65536
```

Podman 默认会把当前使用 podman 的这个用户映射为容器内的 root 用户。
在这个例子中会把 knight 用户映射为容器中的 root 用户，用 uid 映射就是宿主机的 1000 映射为容器的 0。容器内从 UID=1 的用户开始就开始落在了宿主机的“虚拟映射范围”，落在 100000-165535 范围内的都归 knight 用户所管控，**但是不是映射为 knight 用户**，可以使用 `podman top {container_name} user huser` 查看这个容器的映射信息，HUSER（HostUser） 一列应该是 1000，即对应宿主机的 knight。

|宿主机 uid|容器 uid|
|:--:|:--:|
|1000|0|
|100000|1|
|165535|65536|

## 挂在路径遇到权限问题怎么处理

### 修改主机上挂载路径属主与属组

```bash
# prom/prometheus:v3.16.0 镜像使用的是 65534 的 UID，可以这样改
podman unshare chown -R 65534:65534 ./prometheus
```

### 强行将容器内的用户映射为当前宿主机的用户

如果镜像内部预设了特定的非 root 用户（例如 UID 1000），而你宿主机用户的 UID 是 1000 或者不是 1000，都可以使用 keep-id:uid=...,gid=... 语法，将宿主机 UID 强制映射为容器内的指定 UID。

```bash
podman run -d --name my-app \
  --userns=keep-id:uid=65534,gid=65534 \
  -v $(pwd)/data:/app/data:Z \
  prom/prometheus:v3.16.0
```
> keep-id 的含义是保持当前宿主机中使用的用户的 UID 不变，强制用宿主机的用户身份代替容器内 65534 用户的身份。

在 podman compose 中可以这样写：
```bash
services:
  prometheus:
    image: prom/prometheus:v3.16.0
    container_name: prometheus
    # 镜像内以 nobody(65534) 运行；rootless podman 下把宿主 uid(1000) 映射成容器内 65534，
    # 这样命名卷（宿主持有 1000:1000）对容器进程可写，宿主侧文件也不会变成难以管理的 subuid
    userns_mode: "keep-id:uid=65534,gid=65534"
    volumes:
      - /etc/localtime:/etc/localtime:ro
      - /etc/timezone:/etc/timezone:ro
      - ./prometheus/prometheus.yml:/etc/prometheus/prometheus.yml:ro
      - ./prometheus/alert_rules.yml:/etc/prometheus/alert_rules.yml:ro
      - prometheus_data:/prometheus
    network_mode: host
```