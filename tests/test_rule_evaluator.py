"""规则 DSL 求值引擎测试"""
import pytest
from datetime import datetime

from src.models import HisOrder, InsuranceRule, InsuranceRuleCondition
from src.rule_evaluator import RuleEvaluator


class TestRuleEvaluator:
    """规则求值引擎测试类"""

    def setup_method(self):
        """每个测试方法前的 setup"""
        self.evaluator = RuleEvaluator()

    def _create_order(
        self,
        order_id: str = "ORD001",
        patient_id: str = "P123456",
        item_code: str = "JC001",
        charge_code: str = "CC001",
        dept: str = "骨科",
        prescribe_time: str = "2024-05-15 10:30:00"
    ) -> HisOrder:
        """创建测试用医嘱"""
        return HisOrder(
            order_id=order_id,
            patient_id=patient_id,
            item_code=item_code,
            charge_code=charge_code,
            dept=dept,
            prescribe_time=prescribe_time
        )

    def _create_rule(
        self,
        rule_id: str = "RULE001",
        item_codes: list = None,
        charge_codes: list = None,
        depts: list = None,
        risk_level: str = "medium",
        description: str = "测试规则"
    ) -> InsuranceRule:
        """创建测试用规则"""
        if item_codes is None:
            item_codes = ["JC001"]
        if charge_codes is None:
            charge_codes = ["CC001"]
        if depts is None:
            depts = ["骨科"]

        condition = InsuranceRuleCondition(
            item_codes=item_codes,
            charge_codes=charge_codes,
            depts=depts,
            time_window=None,
            min_count=None
        )
        return InsuranceRule(
            rule_id=rule_id,
            condition_set=condition,
            risk_level=risk_level,
            description=description
        )

    def test_evaluate_single_condition_item_code(self):
        """测试单条件判断：item_code IN [...]"""
        order = self._create_order(item_code="JC001")
        rule = self._create_rule(item_codes=["JC001", "JC002"])

        assert self.evaluator.evaluate(order, rule) is True

        # 不匹配的情况
        order2 = self._create_order(item_code="JC999")
        assert self.evaluator.evaluate(order2, rule) is False

    def test_evaluate_multi_condition_all_match(self):
        """测试多条件组合判断：item_code AND charge_code AND dept"""
        order = self._create_order(
            item_code="JC001",
            charge_code="CC001",
            dept="骨科"
        )
        rule = self._create_rule(
            item_codes=["JC001"],
            charge_codes=["CC001"],
            depts=["骨科"]
        )

        assert self.evaluator.evaluate(order, rule) is True

    def test_evaluate_multi_condition_partial_match(self):
        """测试多条件组合判断：部分匹配应返回 False"""
        order = self._create_order(
            item_code="JC001",
            charge_code="CC999",  # 不匹配
            dept="骨科"
        )
        rule = self._create_rule(
            item_codes=["JC001"],
            charge_codes=["CC001"],  # 需要 CC001
            depts=["骨科"]
        )

        assert self.evaluator.evaluate(order, rule) is False

    def test_evaluate_time_window_condition(self):
        """测试时间窗口条件判断"""
        # 时间窗口在关联分析中处理，单条评估时始终匹配
        order = self._create_order()
        condition = InsuranceRuleCondition(
            item_codes=["JC001"],
            charge_codes=None,
            depts=None,
            time_window=60,
            min_count=None
        )
        rule = InsuranceRule(
            rule_id="RULE_TIME",
            condition_set=condition,
            risk_level="high",
            description="时间窗口测试"
        )

        # 单条评估不检查时间窗口
        assert self.evaluator.evaluate(order, rule) is True

    def test_calculate_risk_level_low(self):
        """测试风险等级计算：low（无规则触发时）"""
        # 无规则触发时为 low
        level = self.evaluator.calculate_risk_level([])
        assert level == "low"

    def test_calculate_risk_level_single_low(self):
        """测试风险等级计算：单条 low 规则"""
        rules = [
            self._create_rule(rule_id="R1", risk_level="low")
        ]
        # low 权重为 1.0，单条触发后 total_score=1.0 落入 medium
        # 注：单条 low 规则不会输出 low（按权重计算）
        level = self.evaluator.calculate_risk_level(rules)
        assert level == "medium"

    def test_calculate_risk_level_medium(self):
        """测试风险等级计算：medium"""
        rules = [
            self._create_rule(rule_id="R1", risk_level="medium")
        ]
        level = self.evaluator.calculate_risk_level(rules)
        assert level == "medium"

    def test_calculate_risk_level_high(self):
        """测试风险等级计算：high"""
        rules = [
            self._create_rule(rule_id="R1", risk_level="high")
        ]
        level = self.evaluator.calculate_risk_level(rules)
        assert level == "high"

    def test_calculate_risk_level_critical(self):
        """测试风险等级计算：critical"""
        rules = [
            self._create_rule(rule_id="R1", risk_level="critical")
        ]
        level = self.evaluator.calculate_risk_level(rules)
        assert level == "critical"

    def test_calculate_risk_level_empty(self):
        """测试风险等级计算：空列表"""
        level = self.evaluator.calculate_risk_level([])
        assert level == "low"

    def test_calculate_risk_level_multiple_rules(self):
        """测试风险等级计算：多条规则叠加"""
        rules = [
            self._create_rule(rule_id="R1", risk_level="medium"),
            self._create_rule(rule_id="R2", risk_level="medium"),
        ]
        level = self.evaluator.calculate_risk_level(rules)
        # medium(2.0) + medium(2.0) = 4.0 -> high (>=3.0)
        assert level == "high"

    def test_calculate_risk_level_mixed_levels(self):
        """测试风险等级计算：混合级别"""
        rules = [
            self._create_rule(rule_id="R1", risk_level="low"),
            self._create_rule(rule_id="R2", risk_level="high"),
        ]
        level = self.evaluator.calculate_risk_level(rules)
        # low(1.0) + high(3.0) = 4.0 -> high
        assert level == "high"

    def test_evaluate_batch(self):
        """测试批量评估"""
        orders = [
            self._create_order(order_id="ORD001", item_code="JC001"),
            self._create_order(order_id="ORD002", item_code="JC002"),
            self._create_order(order_id="ORD003", item_code="JC999"),
        ]
        rules = [
            self._create_rule(rule_id="R1", item_codes=["JC001"]),
        ]

        triggered = self.evaluator.evaluate_batch(orders, rules)
        assert len(triggered) == 1
        assert triggered[0][0].order_id == "ORD001"

    def test_generate_suggestion(self):
        """测试建议生成"""
        rule = self._create_rule(
            rule_id="RULE001",
            description="关节腔注射+手术操作不符"
        )
        suggestion = self.evaluator.generate_suggestion(rule)
        assert "RULE001" in suggestion
        assert "关节腔注射+手术操作不符" in suggestion