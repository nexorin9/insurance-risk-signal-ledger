"""
企业微信 Webhook 推送模块测试
"""
import pytest
import json
import csv
from pathlib import Path
from datetime import datetime
from src.webhook import (
    WeComWebhook,
    WeComWebhookError,
    send_risk_card,
    send_batch_risk_cards
)


class TestWeComWebhook:
    """WeComWebhook 类测试"""

    def test_init_mock_mode(self):
        """测试初始化 mock 模式"""
        webhook = WeComWebhook(mock_mode=True)
        assert webhook.mock_mode is True
        assert webhook.webhook_url is None

    def test_init_with_url(self):
        """测试带 webhook_url 初始化"""
        webhook = WeComWebhook(webhook_url="https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=test", mock_mode=True)
        assert webhook.webhook_url == "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=test"
        # 有 webhook_url 时 mock_mode 应该为 False
        assert webhook.mock_mode is False

    def test_build_card_message(self):
        """测试构建卡片消息"""
        webhook = WeComWebhook(mock_mode=True)
        card_data = {
            "risk_type": "外延违规",
            "risk_level": "high",
            "order_id": "ORD20240515001",
            "suggestion": "请及时核实",
            "detected_at": "2024-05-15T10:30:00"
        }

        message = webhook._build_card_message(card_data)

        assert message["msgtype"] == "interactive"
        assert "interactive" in message
        card = message["interactive"]["card"]
        assert card["desc"] == "风险预警：外延违规"
        assert card["emphasis_keyword"] == "HIGH"
        assert card["theme_color"] == "#FF6B6B"

    def test_get_theme_color(self):
        """测试获取主题色"""
        webhook = WeComWebhook(mock_mode=True)

        assert webhook._get_theme_color("low") == "#36bfl4"
        assert webhook._get_theme_color("medium") == "#FFA500"
        assert webhook._get_theme_color("high") == "#FF6B6B"
        assert webhook._get_theme_color("critical") == "#FF0000"
        assert webhook._get_theme_color("unknown") == "#36bfl4"

    def test_mock_send(self):
        """测试 mock 发送"""
        webhook = WeComWebhook(mock_mode=True)
        card_data = {
            "risk_type": "外延违规",
            "risk_level": "high",
            "order_id": "ORD20240515001",
            "suggestion": "请及时核实",
            "detected_at": "2024-05-15T10:30:00"
        }

        result = webhook._mock_send(card_data)

        assert result is True
        log_file = Path("logs") / "webhook_mock.log"
        assert log_file.exists()

        with open(log_file, "r", encoding="utf-8") as f:
            log_entry = json.loads(f.readline())
            assert log_entry["status"] == "mock_sent"
            assert log_entry["card_data"]["risk_type"] == "外延违规"

    def test_fallback_to_csv(self):
        """测试降级路径到 CSV"""
        webhook = WeComWebhook(mock_mode=True)
        card_data = {
            "risk_type": "外延违规",
            "risk_level": "high",
            "order_id": "ORD20240515001",
            "suggestion": "请及时核实",
            "detected_at": "2024-05-15T10:30:00"
        }

        result = webhook._fallback_to_csv(card_data)

        assert result is True
        fallback_file = Path("logs") / "webhook_fallback.csv"
        assert fallback_file.exists()

        with open(fallback_file, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            row = next(reader)
            assert row["order_id"] == "ORD20240515001"
            assert row["risk_type"] == "外延违规"
            assert row["risk_level"] == "high"
            assert row["webhook_status"] == "fallback"

    def test_send_risk_card_mock_mode(self):
        """测试发送风险卡片（mock 模式）"""
        webhook = WeComWebhook(mock_mode=True)
        card_data = {
            "risk_type": "外延违规",
            "risk_level": "high",
            "order_id": "ORD20240515001",
            "suggestion": "请及时核实"
        }

        result = webhook.send_risk_card(card_data)

        assert result is True

    def test_send_risk_card_no_url(self):
        """测试无 webhook_url 时降级到 CSV"""
        webhook = WeComWebhook(webhook_url=None, mock_mode=False)
        card_data = {
            "risk_type": "外延违规",
            "risk_level": "high",
            "order_id": "ORD20240515001",
            "suggestion": "请及时核实"
        }

        result = webhook.send_risk_card(card_data)

        assert result is True
        fallback_file = Path("logs") / "webhook_fallback.csv"
        assert fallback_file.exists()

    def test_send_batch(self):
        """测试批量发送"""
        webhook = WeComWebhook(mock_mode=True)
        cards = [
            {
                "risk_type": "外延违规",
                "risk_level": "high",
                "order_id": "ORD20240515001",
                "suggestion": "请及时核实"
            },
            {
                "risk_type": "时间聚集",
                "risk_level": "medium",
                "order_id": "ORD20240515002",
                "suggestion": "请关注"
            }
        ]

        result = webhook.send_batch(cards)

        assert result["total"] == 2
        assert result["success"] == 2
        assert result["failed"] == 0


class TestConvenienceFunctions:
    """便捷函数测试"""

    def test_send_risk_card(self):
        """测试便捷函数 send_risk_card"""
        card_data = {
            "risk_type": "外延违规",
            "risk_level": "high",
            "order_id": "ORD20240515001",
            "suggestion": "请及时核实"
        }

        result = send_risk_card(card_data)

        assert result is True

    def test_send_batch_risk_cards(self):
        """测试便捷函数 send_batch_risk_cards"""
        cards = [
            {
                "risk_type": "外延违规",
                "risk_level": "high",
                "order_id": "ORD20240515001",
                "suggestion": "请及时核实"
            },
            {
                "risk_type": "时间聚集",
                "risk_level": "medium",
                "order_id": "ORD20240515002",
                "suggestion": "请关注"
            }
        ]

        result = send_batch_risk_cards(cards)

        assert result["total"] == 2
        assert result["success"] == 2
        assert result["failed"] == 0