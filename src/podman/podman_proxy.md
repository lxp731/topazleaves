# Podman Proxy

[在另一篇文章中](../proxy/podman_proxy_setting.md) 写了如何设置“禁止 podman 自动继承宿主机的代理环境变量”。

在某些容器中必须使用宿主机的代理设置，可以在 compose 文件中这样添加：
```bash
services:
  nginx:
    # ...
    environment:
      - HTTP_PROXY=http://host.containers.internal:7890
      - HTTPS_PROXY=http://host.containers.internal:7890
      - http_proxy=http://host.containers.internal:7890
      - https_proxy=http://host.containers.internal:7890
      - ALL_PROXY=http://host.containers.internal:7890
      - all_proxy=http://host.containers.internal:7890
      - NO_PROXY=host.containers.internal,localhost
      - no_proxy=host.containers.internal,localhost
```