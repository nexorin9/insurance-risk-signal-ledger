"""置信度评估模块测试"""
import pytest
from src.confidence import ConfidenceEvaluator, ConfidenceScore
from src.models import RiskSignal, HisOrder, InsuranceRule, InsuranceRuleCondition


class TestConfidenceEvaluator:
    """ConfidenceEvaluator 测试类"""

    def _create_test_data(self):
        """创建测试数据"""
        signals = [
            RiskSignal(
                order_id="ORD001",
                risk_type="外延违规",
                risk_level="high",
                detected_at="2024-05-15 08:30:00",
                suggestion="建议联系科室"
            ),
            RiskSignal(
                order_id="ORD002",
                risk_type="时间聚集",
                risk_level="medium",
                detected_at="2024-05-15 09:00:00",
                suggestion="建议关注"
            ),
        ]

        orders = [
            HisOrder(
                order_id="ORD001",
                patient_id="P123456",
                item_code="JC001",
                charge_code="CC001",
                dept="骨科",
                prescribe_time="2024-05-15 08:30:00"
            ),
            HisOrder(
                order_id="ORD002",
                patient_id="P123456",
                item_code="JC002",
                charge_code="CC002",
                dept="骨科",
                prescribe_time="2024-05-15 09:00:00"
            ),
        ]

        rules = [
            InsuranceRule(
                rule_id="RULE001",
                condition_set=InsuranceRuleCondition(item_codes=["JC001"]),
                risk_level="high",
                description="测试规则"
            ),
        ]

        return signals, orders, rules

    def test_evaluate_single_signal(self):
        """测试评估单条信号"""
        signals, orders, rules = self._create_test_data()
        evaluator = ConfidenceEvaluator(signals, orders, rules)

        score = evaluator.evaluate(signals[0])
        assert isinstance(score, ConfidenceScore)
        assert score.order_id == "ORD001"
        assert 0.0 <= score.confidence <= 1.0

    def test_evaluate_batch(self):
        """测试批量评估"""
        signals, orders, rules = self._create_test_data()
        evaluator = ConfidenceEvaluator(signals, orders, rules)

        scores = evaluator.evaluate_batch(signals)
        assert len(scores) == 2
        assert all(isinstance(s, ConfidenceScore) for s in scores)

    def test_get_high_confidence_signals(self):
        """测试获取高置信度信号"""
        signals, orders, rules = self._create_test_data()
        evaluator = ConfidenceEvaluator(signals, orders, rules)

        high_conf = evaluator.get_high_confidence_signals(threshold=0.7)
        assert isinstance(high_conf, list)

    def test_get_confidence_summary(self):
        """测试置信度汇总统计"""
        signals, orders, rules = self._create_test_data()
        evaluator = ConfidenceEvaluator(signals, orders, rules)

        summary = evaluator.get_confidence_summary()
        assert "total_count" in summary
        assert "avg_confidence" in summary
        assert "high_confidence_count" in summary
        assert "low_confidence_count" in summary

    def test_empty_signals(self):
        """测试空信号列表"""
        evaluator = ConfidenceEvaluator([], [], [])
        summary = evaluator.get_confidence_summary()

        assert summary["total_count"] == 0
        assert summary["avg_confidence"] == 0.0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])