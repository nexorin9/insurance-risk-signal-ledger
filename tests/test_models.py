import pytest
from src.models import HisOrder, InsuranceRule, RiskSignal, InsuranceRuleCondition, RiskSignalList, RISK_LEVEL_WEIGHTS


class TestHisOrder:
    """测试 HisOrder 模型"""

    def test_valid_order(self):
        order = HisOrder(
            order_id="ORD20240515001",
            patient_id="P123456",
            item_code="JC001",
            charge_code="CC001",
            dept="骨科",
            prescribe_time="2024-05-15 10:30:00"
        )
        assert order.order_id == "ORD20240515001"
        assert order.patient_id == "P123456"
        assert order.item_code == "JC001"

    def test_invalid_patient_id_format(self):
        with pytest.raises(ValueError, match="patient_id 须为 PXXXXXX 格式"):
            HisOrder(
                order_id="ORD001",
                patient_id="INVALID",  # 错误格式
                item_code="JC001",
                charge_code="CC001",
                dept="骨科",
                prescribe_time="2024-05-15 10:30:00"
            )

    def test_invalid_prescribe_time_format(self):
        with pytest.raises(ValueError, match="prescribe_time 须为 YYYY-MM-DD HH:MM:SS 格式"):
            HisOrder(
                order_id="ORD001",
                patient_id="P123456",
                item_code="JC001",
                charge_code="CC001",
                dept="骨科",
                prescribe_time="2024/05/15 10:30:00"  # 错误格式
            )

    def test_serialization(self):
        order = HisOrder(
            order_id="ORD001",
            patient_id="P123456",
            item_code="JC001",
            charge_code="CC001",
            dept="骨科",
            prescribe_time="2024-05-15 10:30:00"
        )
        data = order.model_dump()
        assert data["order_id"] == "ORD001"
        assert data["patient_id"] == "P123456"


class TestInsuranceRule:
    """测试 InsuranceRule 模型"""

    def test_valid_rule(self):
        condition = InsuranceRuleCondition(
            item_codes=["JC001"],
            charge_codes=["CC001"],
            depts=["骨科"],
            time_window=60,
            min_count=2
        )
        rule = InsuranceRule(
            rule_id="RULE001",
            condition_set=condition,
            risk_level="high",
            description="关节腔注射+手术操作不符"
        )
        assert rule.rule_id == "RULE001"
        assert rule.risk_level == "high"

    def test_invalid_risk_level(self):
        condition = InsuranceRuleCondition(item_codes=["JC001"])
        with pytest.raises(Exception, match="risk_level 须为"):
            InsuranceRule(
                rule_id="RULE001",
                condition_set=condition,
                risk_level="invalid",  # 错误级别
                description="测试规则"
            )

    def test_risk_level_normalization(self):
        condition = InsuranceRuleCondition(item_codes=["JC001"])
        rule = InsuranceRule(
            rule_id="RULE001",
            condition_set=condition,
            risk_level="HIGH",  # 大写应自动转为小写
            description="测试规则"
        )
        assert rule.risk_level == "high"


class TestRiskSignal:
    """测试 RiskSignal 模型"""

    def test_valid_signal(self):
        signal = RiskSignal(
            order_id="ORD001",
            risk_type="外延违规-关联不符",
            risk_level="high",
            detected_at="2024-05-15 14:30:00",
            suggestion="联系科室核实"
        )
        assert signal.order_id == "ORD001"
        assert signal.risk_level == "high"

    def test_invalid_signal_risk_level(self):
        with pytest.raises(Exception, match="risk_level 须为"):
            RiskSignal(
                order_id="ORD001",
                risk_type="外延违规",
                risk_level="urgent",  # 错误级别
                detected_at="2024-05-15 14:30:00",
                suggestion="建议"
            )

    def test_to_dict(self):
        signal = RiskSignal(
            order_id="ORD001",
            risk_type="外延违规",
            risk_level="medium",
            detected_at="2024-05-15 14:30:00",
            suggestion="建议"
        )
        d = signal.to_dict()
        assert d["order_id"] == "ORD001"
        assert d["risk_level"] == "medium"


class TestRiskSignalList:
    """测试 RiskSignalList 模型"""

    def test_from_signals(self):
        signals = [
            RiskSignal(
                order_id="ORD001",
                risk_type="外延违规",
                risk_level="high",
                detected_at="2024-05-15 14:30:00",
                suggestion="建议"
            ),
            RiskSignal(
                order_id="ORD002",
                risk_type="时间聚集",
                risk_level="low",
                detected_at="2024-05-15 14:35:00",
                suggestion="建议"
            )
        ]
        signal_list = RiskSignalList.from_signals(signals)
        assert signal_list.total_count == 2
        assert signal_list.high_risk_count == 1

    def test_from_signals_all_high_risk(self):
        signals = [
            RiskSignal(
                order_id="ORD001",
                risk_type="外延违规",
                risk_level="critical",
                detected_at="2024-05-15 14:30:00",
                suggestion="建议"
            ),
            RiskSignal(
                order_id="ORD002",
                risk_type="外延违规",
                risk_level="high",
                detected_at="2024-05-15 14:35:00",
                suggestion="建议"
            )
        ]
        signal_list = RiskSignalList.from_signals(signals)
        assert signal_list.total_count == 2
        assert signal_list.high_risk_count == 2

    def test_empty_signals(self):
        signal_list = RiskSignalList.from_signals([])
        assert signal_list.total_count == 0
        assert signal_list.high_risk_count == 0


class TestRiskLevelWeights:
    """测试风险等级权重"""

    def test_weights_exist(self):
        assert RISK_LEVEL_WEIGHTS["low"] == 1.0
        assert RISK_LEVEL_WEIGHTS["medium"] == 2.0
        assert RISK_LEVEL_WEIGHTS["high"] == 3.0
        assert RISK_LEVEL_WEIGHTS["critical"] == 5.0

    def test_unknown_level_default(self):
        from src.models import get_risk_level_weight
        assert get_risk_level_weight("unknown") == 1.0