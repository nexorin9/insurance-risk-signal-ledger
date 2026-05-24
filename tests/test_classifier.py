"""风险类型归类器测试"""
import pytest
from src.classifier import RiskClassifier
from src.models import RiskSignal


class TestRiskClassifier:
    """RiskClassifier 测试类"""

    def _create_signals(self):
        """创建测试用风险信号"""
        return [
            RiskSignal(
                order_id="ORD001",
                risk_type="外延违规",
                risk_level="high",
                detected_at="2024-05-15 08:30:00",
                suggestion="建议联系科室"
            ),
            RiskSignal(
                order_id="ORD002",
                risk_type="外延违规",
                risk_level="medium",
                detected_at="2024-05-15 09:00:00",
                suggestion="建议关注"
            ),
            RiskSignal(
                order_id="ORD003",
                risk_type="时间聚集",
                risk_level="high",
                detected_at="2024-05-15 10:00:00",
                suggestion="建议核查"
            ),
            RiskSignal(
                order_id="ORD004",
                risk_type="外延违规",
                risk_level="low",
                detected_at="2024-05-15 11:00:00",
                suggestion="注意观察"
            ),
        ]

    def test_count_by_type(self):
        """测试按风险类型统计"""
        signals = self._create_signals()
        classifier = RiskClassifier(signals)
        type_counts = classifier.count_by_type()

        assert type_counts["外延违规"] == 3
        assert type_counts["时间聚集"] == 1

    def test_count_by_level(self):
        """测试按风险等级统计"""
        signals = self._create_signals()
        classifier = RiskClassifier(signals)
        level_counts = classifier.count_by_level()

        assert level_counts.get("high", 0) == 2
        assert level_counts.get("medium", 0) == 1
        assert level_counts.get("low", 0) == 1
        assert level_counts.get("critical", 0) == 0

    def test_count_by_dept(self):
        """测试按科室统计"""
        signals = self._create_signals()
        classifier = RiskClassifier(signals)

        orders_dict = {
            "ORD001": "骨科",
            "ORD002": "内科",
            "ORD003": "骨科",
            "ORD004": "内科",
        }
        dept_counts = classifier.count_by_dept(orders_dict)

        assert dept_counts.get("骨科", 0) == 2
        assert dept_counts.get("内科", 0) == 2
        assert dept_counts.get("未知", 0) == 0

    def test_count_by_dept_with_unknown(self):
        """测试未知科室"""
        signals = self._create_signals()
        classifier = RiskClassifier(signals)

        orders_dict = {
            "ORD001": "骨科",
            # ORD002、ORD003、ORD004 没有映射
        }
        dept_counts = classifier.count_by_dept(orders_dict)

        assert dept_counts.get("骨科", 0) == 1
        assert dept_counts.get("未知", 0) == 3  # 剩余 3 个 order_id 都没有映射

    def test_get_top_types(self):
        """测试获取高频风险类型"""
        signals = self._create_signals()
        classifier = RiskClassifier(signals)
        top_types = classifier.get_top_types(n=2)

        assert top_types[0] == ("外延违规", 3)
        assert top_types[1] == ("时间聚集", 1)

    def test_get_top_levels(self):
        """测试获取风险等级分布"""
        signals = self._create_signals()
        classifier = RiskClassifier(signals)
        level_dist = classifier.get_top_levels()

        assert level_dist[0] == ("low", 1)
        assert level_dist[1] == ("medium", 1)
        assert level_dist[2] == ("high", 2)
        assert level_dist[3] == ("critical", 0)

    def test_get_high_risk_signals(self):
        """测试获取高风险信号"""
        signals = self._create_signals()
        classifier = RiskClassifier(signals)
        high_risk = classifier.get_high_risk_signals()

        assert len(high_risk) == 2
        assert all(s.risk_level in ["high", "critical"] for s in high_risk)

    def test_get_summary(self):
        """测试获取汇总统计"""
        signals = self._create_signals()
        classifier = RiskClassifier(signals)
        summary = classifier.get_summary()

        assert summary["total_count"] == 4
        assert summary["high_risk_count"] == 2
        assert "by_level" in summary
        assert "by_type" in summary
        assert "top_types" in summary

    def test_empty_signals(self):
        """测试空信号列表"""
        classifier = RiskClassifier([])
        type_counts = classifier.count_by_type()

        assert len(type_counts) == 0

        summary = classifier.get_summary()
        assert summary["total_count"] == 0
        assert summary["high_risk_count"] == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])