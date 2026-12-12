#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Alertmanager Webhook 接收端（Python + Flask）

用途：
    作为 Alertmanager 的 webhook_configs 接收端，先跑通
    "Prometheus -> Alertmanager -> Webhook" 这条告警链路。

启动：
    pip install -r requirements.txt
    python alertmanager_webhook.py

可选环境变量：
    WEBHOOK_PORT      监听端口，默认 5000
    WEBHOOK_TOKEN     简单鉴权 token（配合 Alertmanager 的 Authorization 头）
    MAX_HISTORY       内存保留的告警条数，默认 100
    LOG_FILE          同时写入的日志文件路径，默认不写文件

接口：
    GET  /          服务说明
    GET  /health    健康检查
    GET  /alerts    查看最近收到的告警
    POST /webhook   接收 Alertmanager 推送
"""

import logging
import os
from collections import deque
from datetime import datetime
from threading import Lock

from flask import Flask, jsonify, request

# ---------------------------------------------------------------------------
# 配置
# ---------------------------------------------------------------------------
WEBHOOK_PORT = int(os.getenv("WEBHOOK_PORT", "5000"))
WEBHOOK_TOKEN = os.getenv("WEBHOOK_TOKEN", "").strip()
MAX_HISTORY = int(os.getenv("MAX_HISTORY", "100"))
LOG_FILE = os.getenv("LOG_FILE", "").strip()

# ---------------------------------------------------------------------------
# 日志
# ---------------------------------------------------------------------------
LOG_FORMAT = "%(asctime)s [%(levelname)s] %(message)s"
logging.basicConfig(level=logging.INFO, format=LOG_FORMAT)
logger = logging.getLogger("alertmanager-webhook")

if LOG_FILE:
    file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    file_handler.setFormatter(logging.Formatter(LOG_FORMAT))
    logger.addHandler(file_handler)

app = Flask(__name__)

# 内存中保存最近的告警，进程重启即清空
_alert_history = deque(maxlen=MAX_HISTORY)
_history_lock = Lock()


# ---------------------------------------------------------------------------
# 工具函数
# ---------------------------------------------------------------------------
def rfc3339_to_local(value: str) -> str:
    """把 Alertmanager 的 RFC3339 时间字符串转成可读的本地时间。"""
    if not value or value.startswith("0001-01-01"):
        return "-"
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return dt.astimezone().strftime("%Y-%m-%d %H:%M:%S")
    except (ValueError, TypeError):
        return value


def render_alert_message(alert: dict) -> str:
    """把单条告警渲染成可读文本。以后要转发微信/钉钉/邮件，改这里即可。"""
    labels = alert.get("labels", {})
    annotations = alert.get("annotations", {})
    status = alert.get("status", "unknown")

    status_icon = "[FIRING]" if status == "firing" else "[RESOLVED]"
    lines = [
        f"{status_icon} {labels.get('alertname', '<未命名告警>')}",
        f"  级别     : {labels.get('severity', labels.get('level', '默认'))}",
        f"  实例     : {labels.get('instance', labels.get('job', '-'))}",
        f"  开始时间 : {rfc3339_to_local(alert.get('startsAt', ''))}",
        f"  结束时间 : {rfc3339_to_local(alert.get('endsAt', ''))}",
    ]
    for key in ("summary", "description", "message"):
        if annotations.get(key):
            lines.append(f"  {key:9s}: {annotations[key]}")

    extra = {
        k: v
        for k, v in labels.items()
        if k not in ("alertname", "severity", "level", "instance", "job")
    }
    if extra:
        lines.append(f"  其他标签 : {extra}")
    lines.append(f"  指纹     : {alert.get('fingerprint', '-')}")
    return "\n".join(lines)


def verify_token() -> bool:
    """如果设置了 WEBHOOK_TOKEN，就校验 Authorization 头。"""
    if not WEBHOOK_TOKEN:
        return True
    auth = request.headers.get("Authorization", "")
    if auth == WEBHOOK_TOKEN or auth == f"Bearer {WEBHOOK_TOKEN}":
        return True
    return auth.startswith("Basic ") and WEBHOOK_TOKEN in auth


# ---------------------------------------------------------------------------
# 路由
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    return jsonify({
        "service": "alertmanager-webhook",
        "auth_enabled": bool(WEBHOOK_TOKEN),
        "endpoints": {
            "POST /webhook": "接收 Alertmanager 告警",
            "GET /health": "健康检查",
            "GET /alerts": "查看最近收到的告警",
        },
    })


@app.route("/health")
def health():
    return jsonify({
        "status": "ok",
        "time": datetime.now().isoformat(timespec="seconds"),
    })


@app.route("/alerts")
def alerts():
    with _history_lock:
        data = list(_alert_history)
    return jsonify({"count": len(data), "alerts": data})


@app.route("/webhook", methods=["POST"])
def webhook():
    if not verify_token():
        logger.warning("鉴权失败，拒绝请求，remote=%s", request.remote_addr)
        return jsonify({"error": "unauthorized"}), 401

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        logger.warning("收到非法 payload: %r", request.data[:200])
        return jsonify({"error": "invalid JSON payload"}), 400

    status = payload.get("status", "unknown")
    receiver = payload.get("receiver", "-")
    group_key = payload.get("groupKey", "-")
    alerts_list = payload.get("alerts", [])

    logger.info(
        "收到告警通知: status=%s receiver=%s alerts=%d groupKey=%s",
        status, receiver, len(alerts_list), group_key,
    )

    for alert in alerts_list:
        message = render_alert_message(alert)
        logger.info("\n%s", message)

        record = {
            "receivedAt": datetime.now().isoformat(timespec="seconds"),
            "status": status,
            "receiver": receiver,
            "groupKey": group_key,
            "alert": alert,
            "message": message,
        }
        with _history_lock:
            _alert_history.append(record)

        # 在这里接入你自己的通知渠道，例如：
        # send_to_dingtalk(message)
        # send_to_wecom(message)
        # send_email(message)

    return jsonify({"status": "ok", "received": len(alerts_list)}), 200


if __name__ == "__main__":
    logger.info("Alertmanager Webhook 启动，监听 0.0.0.0:%d", WEBHOOK_PORT)
    app.run(host="0.0.0.0", port=WEBHOOK_PORT, debug=False)
