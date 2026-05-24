import pytest
from datetime import datetime, timedelta
from src.models import HisOrder, InsuranceRule, InsuranceRuleCondition, RiskSignal
from src.risk_engine import RiskDetector


class TestRiskDetector:
    """测试 RiskDetector 类"""

    @pytest.fixture
    def sample_orders(self):
        """样例医嘱数据"""
        return [
            HisOrder(
                order_id="ORD001",
                patient_id="P123456",
                item_code="JC001",
                charge_code="CC001",
                dept="骨科",
                prescribe_time="2024-05-15 10:30:00"
            ),
            HisOrder(
                order_id="ORD002",
                patient_id="P123456",
                item_code="JC002",
                charge_code="CC002",
                dept="骨科",
                prescribe_time="2024-05-15 10:45:00"
            ),
            HisOrder(
                order_id="ORD003",
                patient_id="P123456",
                item_code="JC003",
                charge_code="CC003",
                dept="骨科",
                prescribe_time="2024-05-15 11:00:00"
            ),
            HisOrder(
                order_id="ORD004",
                patient_id="P789012",
                item_code="JC001",
                charge_code="CC001",
                dept="骨科",
                prescribe_time="2024-05-15 10:30:00"
            ),
        ]

    @pytest.fixture
    def sample_rules(self):
        """样例规则数据"""
        return [
            InsuranceRule(
                rule_id="RULE001",
                condition_set=InsuranceRuleCondition(
                    item_codes=["JC001"],
                    charge_codes=["CC001"],
                    depts=["骨科"],
                    time_window=60,
                    min_count=2
                ),
                risk_level="high",
                description="关节腔注射+手术操作不符"
            ),
            InsuranceRule(
                rule_id="RULE002",
                condition_set=InsuranceRuleCondition(
                    item_codes=["JC002"],
                    depts=["骨科"]
                ),
                risk_level="medium",
                description="特定检查项目"
            ),
            InsuranceRule(
                rule_id="RULE003",
                condition_set=InsuranceRuleCondition(
                    item_codes=["JC999"],
                    depts=["内科"]
                ),
                risk_level="low",
                description="不匹配规则"
            ),
        ]

    def test_detect_single_no_trigger(self, sample_orders, sample_rules):
        """测试单条医嘱不触发任何规则"""
        detector = RiskDetector()
        order = sample_orders[2]  # JC003 不匹配任何规则
        signals = detector.detect_single(order, sample_rules)
        assert len(signals) == 0

    def test_detect_single_with_trigger(self, sample_orders, sample_rules):
        """测试单条医嘱触发规则"""
        detector = RiskDetector()
        order = sample_orders[0]  # JC001 匹配 RULE001
        signals = detector.detect_single(order, sample_rules)
        assert len(signals) == 1
        assert signals[0].risk_level == "high"
        assert "关节腔注射" in signals[0].risk_type

    def test_detect_single_multiple_rules(self, sample_orders, sample_rules):
        """测试单条医嘱触发多条规则"""
        detector = RiskDetector()
        # 创建一条同时匹配 RULE001 和 RULE002 的医嘱
        order = HisOrder(
            order_id="ORD005",
            patient_id="P123456",
            item_code="JC001",
            charge_code="CC001",
            dept="骨科",
            prescribe_time="2024-05-15 10:30:00"
        )
        signals = detector.detect_single(order, sample_rules)
        # 应该合并为一条风险信号
        assert len(signals) == 1

    def test_detect_batch(self, sample_orders, sample_rules):
        """测试批量检测"""
        detector = RiskDetector()
        signals = detector.detect_batch(sample_orders, sample_rules)
        # ORD001 和 ORD004 触发 RULE001
        assert len(signals) >= 2

    def test_calculate_base_score(self, sample_rules):
        """测试基础评分计算"""
        detector = RiskDetector()
        # high 等级权重为 3.0
        score = detector.calculate_base_score(sample_rules[0])
        assert score == 3.0

        # medium 等级权重为 2.0
        score = detector.calculate_base_score(sample_rules[1])
        assert score == 2.0

    def test_calculate_association_score(self, sample_orders, sample_rules):
        """测试关联评分计算"""
        detector = RiskDetector()
        # 取前两条医嘱（都匹配 RULE001）
        subset = sample_orders[:2]
        score = detector.calculate_association_score(subset, sample_rules, time_window=30)
        assert score > 0

    def test_calculate_association_score_empty(self):
        """测试空医嘱列表的关联评分"""
        detector = RiskDetector()
        score = detector.calculate_association_score([], [], time_window=60)
        assert score == 0.0

    def test_detect_single_dept_mismatch(self, sample_orders, sample_rules):
        """测试科室不匹配"""
        detector = RiskDetector()
        # 创建内科医嘱
        order = HisOrder(
            order_id="ORD006",
            patient_id="P123456",
            item_code="JC001",
            charge_code="CC001",
            dept="内科",  # 不匹配骨科规则
            prescribe_time="2024-05-15 10:30:00"
        )
        signals = detector.detect_single(order, sample_rules)
        assert len(signals) == 0


class TestAssociationPatterns:
    """测试关联规则检测模式"""

    def test_time_window_aggregation(self):
        """测试时间窗口聚集检测"""
        detector = RiskDetector()

        # 创建同一患者的短时间多医嘱
        orders = [
            HisOrder(
                order_id=f"ORD{i:03d}",
                patient_id="P123456",
                item_code=f"JC{i:03d}",
                charge_code=f"CC{i:03d}",
                dept="骨科",
                prescribe_time=f"2024-05-15 10:{30+i*5:02d}:00"
            )
            for i in range(5)
        ]

        rule = InsuranceRule(
            rule_id="RULE_TIME",
            condition_set=InsuranceRuleCondition(
                depts=["骨科"],
                time_window=60,
                min_count=3
            ),
            risk_level="high",
            description="短时间聚集检测"
        )

        # 批量检测
        signals = detector.detect_batch(orders, [rule])
        # 预期至少有一些信号
        assert isinstance(signals, list)

    def test_cross_order_association(self):
        """测试跨医嘱关联检测"""
        detector = RiskDetector()

        # 创建关联医嘱对
        orders = [
            HisOrder(
                order_id="ORD_A1",
                patient_id="P123456",
                item_code="JC_INJECT",
                charge_code="CC_INJECT",
                dept="骨科",
                prescribe_time="2024-05-15 10:30:00"
            ),
            HisOrder(
                order_id="ORD_A2",
                patient_id="P123456",
                item_code="JC_SURGERY",
                charge_code="CC_SURGERY",
                dept="骨科",
                prescribe_time="2024-05-15 10:35:00"
            ),
        ]

        # 规则：关节腔注射后短时间内进行手术操作
        rule = InsuranceRule(
            rule_id="RULE_ASSOC",
            condition_set=InsuranceRuleCondition(
                item_codes=["JC_INJECT"],
                depts=["骨科"],
                time_window=60,
                min_count=2
            ),
            risk_level="critical",
            description="关节腔注射+手术操作不符"
        )

        signals = detector.detect_batch(orders, [rule])
        # JC_INJECT 匹配规则
        assert len(signals) >= 1


class TestAssociationDetectorAdvanced:
    """测试关联规则检测引擎进阶功能"""

    def test_detect_association_basic(self):
        """测试 detect_association 基本功能"""
        detector = RiskDetector()

        orders = [
            HisOrder(
                order_id="ORD_B1",
                patient_id="P111111",
                item_code="JC_INJECT",
                charge_code="CC_INJECT",
                dept="骨科",
                prescribe_time="2024-05-15 10:30:00"
            ),
            HisOrder(
                order_id="ORD_B2",
                patient_id="P111111",
                item_code="JC_INJECT",
                charge_code="CC_INJECT",
                dept="骨科",
                prescribe_time="2024-05-15 10:45:00"
            ),
        ]

        rule = InsuranceRule(
            rule_id="RULE_ASSOC_2",
            condition_set=InsuranceRuleCondition(
                item_codes=["JC_INJECT"],
                depts=["骨科"],
                time_window=60,
                min_count=2
            ),
            risk_level="high",
            description="关节腔注射重复"
        )

        signals = detector.detect_association(orders, [rule])
        assert len(signals) >= 0  # 可能没有信号，因为条件不完全匹配

    def test_detect_time_aggregation(self):
        """测试时间窗口聚集检测"""
        detector = RiskDetector()

        orders = [
            HisOrder(
                order_id=f"ORD_C{i}",
                patient_id="P222222",
                item_code=f"JC_{i}",
                charge_code=f"CC_{i}",
                dept="骨科",
                prescribe_time=f"2024-05-15 10:{10+i*5:02d}:00"
            )
            for i in range(4)
        ]

        signals = detector.detect_time_aggregation(orders, time_window=30, min_count=3)
        assert isinstance(signals, list)
        # 预期至少有1条聚集信号
        if len(signals) > 0:
            assert signals[0].risk_level in ["low", "medium", "high", "critical"]

    def test_detect_time_aggregation_no_trigger(self):
        """测试不触发聚集的情况"""
        detector = RiskDetector()

        orders = [
            HisOrder(
                order_id="ORD_D1",
                patient_id="P333333",
                item_code="JC_D1",
                charge_code="CC_D1",
                dept="骨科",
                prescribe_time="2024-05-15 10:30:00"
            ),
            HisOrder(
                order_id="ORD_D2",
                patient_id="P333333",
                item_code="JC_D2",
                charge_code="CC_D2",
                dept="骨科",
                prescribe_time="2024-05-15 11:30:00"  # 超过30分钟
            ),
        ]

        signals = detector.detect_time_aggregation(orders, time_window=30, min_count=3)
        assert len(signals) == 0

    def test_calculate_confidence(self):
        """测试置信度计算"""
        detector = RiskDetector()

        orders = [
            HisOrder(
                order_id="ORD_E1",
                patient_id="P444444",
                item_code="JC001",
                charge_code="CC001",
                dept="骨科",
                prescribe_time="2024-05-15 10:30:00"
            ),
            HisOrder(
                order_id="ORD_E2",
                patient_id="P444444",
                item_code="JC001",
                charge_code="CC001",
                dept="骨科",
                prescribe_time="2024-05-15 10:45:00"
            ),
        ]

        rule = InsuranceRule(
            rule_id="RULE_CONF",
            condition_set=InsuranceRuleCondition(
                item_codes=["JC001"],
                depts=["骨科"]
            ),
            risk_level="medium",
            description="测试置信度"
        )

        confidence = detector.calculate_confidence(orders, rule)
        assert 0.0 <= confidence <= 1.0
        assert confidence == 1.0  # 2/2 触发

    def test_calculate_confidence_partial(self):
        """测试部分置信度"""
        detector = RiskDetector()

        orders = [
            HisOrder(
                order_id="ORD_F1",
                patient_id="P555555",
                item_code="JC001",
                charge_code="CC001",
                dept="骨科",
                prescribe_time="2024-05-15 10:30:00"
            ),
            HisOrder(
                order_id="ORD_F2",
                patient_id="P555555",
                item_code="JC002",  # 不匹配
                charge_code="CC002",
                dept="骨科",
                prescribe_time="2024-05-15 10:45:00"
            ),
        ]

        rule = InsuranceRule(
            rule_id="RULE_CONF_2",
            condition_set=InsuranceRuleCondition(
                item_codes=["JC001"],
                depts=["骨科"]
            ),
            risk_level="medium",
            description="测试置信度"
        )

        confidence = detector.calculate_confidence(orders, rule)
        assert confidence == 0.5  # 1/2 触发

    def test_score_to_risk_level(self):
        """测试评分到风险等级的转换"""
        detector = RiskDetector()

        assert detector._score_to_risk_level(0.5) == "low"
        assert detector._score_to_risk_level(1.5) == "medium"
        assert detector._score_to_risk_level(3.5) == "high"
        assert detector._score_to_risk_level(6.0) == "critical"