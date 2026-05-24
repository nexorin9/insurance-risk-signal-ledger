"""
企业微信 Webhook 推送模块
提供风险卡片消息推送到企业微信的功能
支持 mock 模式和降级路径
"""
import json
import csv
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any, List
import logging

logger = logging.getLogger(__name__)


class WeComWebhookError(Exception):
    """企业微信 webhook 错误"""
    pass


class WeComWebhook:
    """企业微信 Webhook 推送类"""

    def __init__(self, webhook_url: Optional[str] = None, mock_mode: bool = True):
        """
        初始化 Webhook

        Args:
            webhook_url: 企业微信 webhook URL，None 时启用 mock 模式
            mock_mode: 是否启用 mock 模式，默认 True
        """
        self.webhook_url = webhook_url
        self.mock_mode = mock_mode if not webhook_url else False
        self._log_dir = Path("logs")
        self._log_dir.mkdir(exist_ok=True)

    def _build_card_message(self, card_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        构建企业微信卡片消息格式

        Args:
            card_data: 风险卡片数据

        Returns:
            企业微信消息格式的字典
        """
        risk_level = card_data.get("risk_level", "unknown")
        risk_type = card_data.get("risk_type", "未知风险类型")
        suggestion = card_data.get("suggestion", "请及时处理")
        order_id = card_data.get("order_id", "N/A")
        detected_at = card_data.get("detected_at", datetime.now().isoformat())

        # 风险等级颜色映射
        level_color_map = {
            "low": "info",
            "medium": "warning",
            "high": "comment",
            "critical": "red"
        }
        color = level_color_map.get(risk_level.lower(), "info")

        # 构建卡片内容
        card_message = {
            "msgtype": "interactive",
            "interactive": {
                "card": {
                    "desc": f"风险预警：{risk_type}",
                    "emphasis_keyword": risk_level.upper(),
                    "source": {
                        "desc_text": f"医嘱ID: {order_id}",
                        "desc_color": 0
                    },
                    "theme_color": self._get_theme_color(risk_level),
                    "horizontal_content": [
                        {
                            "keyname": "风险类型",
                            "value": risk_type
                        },
                        {
                            "keyname": "风险等级",
                            "value": risk_level.upper()
                        },
                        {
                            "keyname": "医嘱ID",
                            "value": order_id
                        },
                        {
                            "keyname": "检测时间",
                            "value": detected_at
                        }
                    ],
                    "actions": [
                        {
                            "text": {
                                "tag": "markdown",
                                "content": suggestion
                            }
                        }
                    ],
                    "footer": "insurance-risk-signal-ledger"
                }
            }
        }

        return card_message

    def _get_theme_color(self, risk_level: str) -> str:
        """获取风险等级对应的主题色"""
        color_map = {
            "low": "#36bfl4",      # 蓝色
            "medium": "#FFA500",   # 橙色
            "high": "#FF6B6B",    # 红色
            "critical": "#FF0000"  # 深红色
        }
        return color_map.get(risk_level.lower(), "#36bfl4")

    def _mock_send(self, card_data: Dict[str, Any]) -> bool:
        """
        Mock 发送：将消息记录到日志

        Args:
            card_data: 风险卡片数据

        Returns:
            True
        """
        log_file = self._log_dir / "webhook_mock.log"
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "status": "mock_sent",
            "card_data": card_data
        }
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(log_entry, ensure_ascii=False) + "\n")
        logger.info(f"[Mock] Webhook message sent: {card_data.get('risk_type', 'unknown')}")
        return True

    def _fallback_to_csv(self, card_data: Dict[str, Any]) -> bool:
        """
        降级路径：webhook 不可用时写入本地 CSV

        Args:
            card_data: 风险卡片数据

        Returns:
            True
        """
        fallback_file = Path("logs") / "webhook_fallback.csv"
        Path("logs").mkdir(exist_ok=True)

        fieldnames = ["order_id", "risk_type", "risk_level", "detected_at", "suggestion", "webhook_status"]

        file_exists = fallback_file.exists()

        with open(fallback_file, "a", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            if not file_exists:
                writer.writeheader()

            writer.writerow({
                "order_id": card_data.get("order_id", ""),
                "risk_type": card_data.get("risk_type", ""),
                "risk_level": card_data.get("risk_level", ""),
                "detected_at": card_data.get("detected_at", ""),
                "suggestion": card_data.get("suggestion", ""),
                "webhook_status": "fallback"
            })

        logger.warning(f"[Fallback] Webhook unavailable, wrote to {fallback_file}")
        return True

    def send_risk_card(self, card_data: Dict[str, Any]) -> bool:
        """
        发送风险卡片到企业微信

        Args:
            card_data: 风险卡片数据，包含 risk_type, risk_level, order_id, suggestion, detected_at

        Returns:
            True if sent successfully, False otherwise
        """
        if self.mock_mode:
            return self._mock_send(card_data)

        if not self.webhook_url:
            return self._fallback_to_csv(card_data)

        try:
            import urllib.request
            import urllib.error

            message = self._build_card_message(card_data)
            data = json.dumps(message, ensure_ascii=False).encode("utf-8")

            req = urllib.request.Request(
                self.webhook_url,
                data=data,
                headers={"Content-Type": "application/json"}
            )

            with urllib.request.urlopen(req, timeout=10) as response:
                result = json.loads(response.read().decode("utf-8"))

                if result.get("errcode") == 0:
                    logger.info(f"Webhook message sent successfully: {card_data.get('risk_type', 'unknown')}")
                    return True
                else:
                    logger.error(f"Webhook error: {result.get('errmsg', 'unknown error')}")
                    return self._fallback_to_csv(card_data)

        except urllib.error.URLError as e:
            logger.error(f"Webhook URL error: {e}")
            return self._fallback_to_csv(card_data)
        except Exception as e:
            logger.error(f"Webhook unexpected error: {e}")
            return self._fallback_to_csv(card_data)

    def send_batch(self, cards: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        批量发送风险卡片

        Args:
            cards: 风险卡片数据列表

        Returns:
            发送结果统计
        """
        success_count = 0
        fail_count = 0
        results = []

        for card in cards:
            if self.send_risk_card(card):
                success_count += 1
            else:
                fail_count += 1
            results.append({
                "order_id": card.get("order_id"),
                "status": "success" if self.send_risk_card(card) else "failed"
            })

        return {
            "total": len(cards),
            "success": success_count,
            "failed": fail_count,
            "results": results
        }


def send_risk_card(card_data: Dict[str, Any], webhook_url: Optional[str] = None) -> bool:
    """
    便捷函数：发送单条风险卡片

    Args:
        card_data: 风险卡片数据
        webhook_url: 企业微信 webhook URL

    Returns:
        True if sent successfully
    """
    webhook = WeComWebhook(webhook_url=webhook_url)
    return webhook.send_risk_card(card_data)


def send_batch_risk_cards(cards: List[Dict[str, Any]], webhook_url: Optional[str] = None) -> Dict[str, Any]:
    """
    便捷函数：批量发送风险卡片

    Args:
        cards: 风险卡片数据列表
        webhook_url: 企业微信 webhook URL

    Returns:
        发送结果统计
    """
    webhook = WeComWebhook(webhook_url=webhook_url)
    return webhook.send_batch(cards)