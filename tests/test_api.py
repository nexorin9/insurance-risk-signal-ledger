"""API 接口测试"""
import pytest
from fastapi.testclient import TestClient
import sys
from pathlib import Path

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from api import app, HisOrderInput, DetectRequest


client = TestClient(app)


class TestHealthEndpoint:
    """健康检查接口测试"""

    def test_health_returns_ok(self):
        """测试健康检查返回正常状态"""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert "timestamp" in data
        assert "version" in data


class TestRootEndpoint:
    """根路径接口测试"""

    def test_root_returns_api_info(self):
        """测试根路径返回 API 信息"""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Insurance Risk Signal Ledger API"
        assert data["version"] == "1.0.0"
        assert "endpoints" in data


class TestDetectEndpoint:
    """风险检测接口测试"""

    def test_detect_with_valid_orders(self):
        """测试有效医嘱数据检测"""
        orders = [
            {
                "order_id": "ORD001",
                "patient_id": "P123456",
                "item_code": "JC001",
                "charge_code": "CC001",
                "dept": "骨科",
                "prescribe_time": "2024-05-15 10:30:00"
            }
        ]
        request_data = {
            "orders": orders,
            "rules_data": [
                {
                    "rule_id": "RULE001",
                    "condition_set": {
                        "item_codes": ["JC001"],
                        "charge_codes": ["CC001"],
                        "depts": ["骨科"],
                        "time_window": 60,
                        "min_count": 1
                    },
                    "risk_level": "high",
                    "description": "关节腔注射+手术操作不符"
                }
            ]
        }
        response = client.post("/detect", json=request_data)
        assert response.status_code == 200
        data = response.json()
        assert "signals" in data
        assert "total_count" in data
        assert "high_risk_count" in data
        assert "detected_at" in data

    def test_detect_with_multiple_orders(self):
        """测试多条医嘱检测"""
        orders = [
            {
                "order_id": "ORD001",
                "patient_id": "P123456",
                "item_code": "JC001",
                "charge_code": "CC001",
                "dept": "骨科",
                "prescribe_time": "2024-05-15 10:30:00"
            },
            {
                "order_id": "ORD002",
                "patient_id": "P123456",
                "item_code": "JC002",
                "charge_code": "CC002",
                "dept": "骨科",
                "prescribe_time": "2024-05-15 10:35:00"
            }
        ]
        request_data = {
            "orders": orders,
            "rules_data": [
                {
                    "rule_id": "RULE001",
                    "condition_set": {
                        "item_codes": ["JC001"],
                        "depts": ["骨科"],
                        "time_window": 60,
                        "min_count": 1
                    },
                    "risk_level": "high",
                    "description": "关节腔注射规则"
                }
            ]
        }
        response = client.post("/detect", json=request_data)
        assert response.status_code == 200
        data = response.json()
        assert data["total_count"] >= 0

    def test_detect_without_rules(self):
        """测试未提供规则时返回错误"""
        orders = [
            {
                "order_id": "ORD001",
                "patient_id": "P123456",
                "item_code": "JC001",
                "charge_code": "CC001",
                "dept": "骨科",
                "prescribe_time": "2024-05-15 10:30:00"
            }
        ]
        request_data = {
            "orders": orders
        }
        response = client.post("/detect", json=request_data)
        assert response.status_code == 400

    def test_detect_invalid_order_format(self):
        """测试无效医嘱格式"""
        orders = [
            {
                "order_id": "ORD001"
                # 缺少必填字段
            }
        ]
        request_data = {
            "orders": orders,
            "rules_data": [
                {
                    "rule_id": "RULE001",
                    "condition_set": {},
                    "risk_level": "high",
                    "description": "测试规则"
                }
            ]
        }
        response = client.post("/detect", json=request_data)
        assert response.status_code == 422  # FastAPI validation error


class TestWebhookTestEndpoint:
    """Webhook 测试接口测试"""

    def test_webhook_test_valid_data(self):
        """测试有效卡片数据"""
        card_data = {
            "title": "风险信号",
            "description": "检测到高风险医嘱",
            "risk_level": "high"
        }
        response = client.post("/webhook/test", json={"card_data": card_data})
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "returned_data" in data

    def test_webhook_test_missing_fields(self):
        """测试缺少必要字段"""
        card_data = {
            "title": "风险信号"
            # 缺少 description 和 risk_level
        }
        response = client.post("/webhook/test", json={"card_data": card_data})
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is False
        assert "缺少必要字段" in data["message"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])