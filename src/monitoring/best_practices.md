# 关于监控、报警链路的最佳实践

## 准备好需要的配置文件
> 下面所有的配置文件和 webhook 已经整理到了 `https://gitee.com/nustarain/monitoring.git` 仓库中，可以直接克隆使用。

```bash
mkdir ~/monitoring && cd ~/monitoring
mkdir {alertmanager,grafana,prometheus}
touch alertmanager/alertmanager.yml
touch prometheus/{alert_rules.yml,prometheus.yml}
touch docker-compose.yml
```

写这篇文章时我的宿主机的 IP 是 192.168.53.102，prometheus.yml 配置中改成当前你自己的主机地址。
```bash
# prometheus.yml
{{#include ./assets/prometheus.yml}}
```

这里只写 3 个示例告警规则做演示。
```bash
# alert_rules.yml
{{#include ./assets/alert_rules.yml}}
```

这里同样要修改 IP，这里配置了 alertmanager 发送告警信息的渠道，使用 webhook 的方式。
```bash
# altermanager.yml
{{#include ./assets/alertmanager.yml}}
```

webhook 只是 python 启动起来的 http 的接口，也可以使用其他的语言替代。
```bash
# alertmanager_webhook.py
{{#include ./assets/alertmanager_webhook.py}}
```

## 启动所有的服务

我是使用 podman 来启动的 node_exporter、 prometheus、 grafana 和 alertmanager。
```bash
# docker-compose.yml
{{#include ./assets/docker-compose.yml}}
```

```bash
podman compose up -d
```
各个服务监听的端口：
|node_exporter|prometheus|grafana|altermanager|
|:--:|:--:|:--:|:--:|
|9100|9090|3000|9093|

## 启动 webhook
```bash
python alertmanager_webhook.py
```

## 验证链路
最简单的办法是直接把 node_exporter 停止掉，模拟主机失联或宕机。
```bash
podman stop node_exporter
```

webhook 收到告警消息即为验证成功：
```bash
2026-12-12 11:54:58,845 [INFO] 收到告警通知: status=firing receiver=web\.hook alerts=1 groupKey={}:{alertname="InstanceDown"}
2026-12-12 11:54:58,845 [INFO]
[FIRING] InstanceDown
  级别     : critical
  实例     : 192.168.53.102:9100
  开始时间 : 2026-12-12 11:54:28
  结束时间 : -
  summary  : 实例 192.168.53.102:9100 已掉线
  description: node_exporter 的 192.168.53.102:9100 超过 1 分钟无法抓取。
  指纹     : 641771e3dd6687ed
```