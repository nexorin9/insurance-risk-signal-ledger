"""规则 DSL 求值引擎：多条件组合判断与阈值可配置"""
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any

try:
    from .models import HisOrder, InsuranceRule, InsuranceRuleCondition, RiskSignal, RISK_LEVEL_WEIGHTS
except ImportError:
    from models import HisOrder, InsuranceRule, InsuranceRuleCondition, RiskSignal, RISK_LEVEL_WEIGHTS


class RuleEvaluator:
    """规则 DSL 求值引擎"""

    def __init__(self):
        self._triggered_rules: List[tuple] = []  # (rule, order)

    def evaluate(self, order: HisOrder, rule: InsuranceRule) -> bool:
        """
        判断单条医嘱是否触发规则

        Args:
            order: HIS 医嘱
            rule: 医保规则

        Returns:
            是否触发规则
        """
        conditions = rule.condition_set
        matched = True

        # 检查 item_codes 条件
        if conditions.item_codes and len(conditions.item_codes) > 0:
            if order.item_code not in conditions.item_codes:
                matched = False

        # 检查 charge_codes 条件
        if matched and conditions.charge_codes and len(conditions.charge_codes) > 0:
            if order.charge_code not in conditions.charge_codes:
                matched = False

        # 检查 depts 条件
        if matched and conditions.depts and len(conditions.depts) > 0:
            if order.dept not in conditions.depts:
                matched = False

        # 检查 min_count 条件（需要配合时间窗口）
        # 此条件在单条医嘱评估时不适用，在 detect_association 中处理

        return matched

    def evaluate_batch(self, orders: List[HisOrder], rules: List[InsuranceRule]) -> List[tuple]:
        """
        批量评估医嘱列表

        Args:
            orders: 医嘱列表
            rules: 规则列表

        Returns:
            触发列表 [(order, rule), ...]
        """
        triggered = []
        for order in orders:
            for rule in rules:
                if self.evaluate(order, rule):
                    triggered.append((order, rule))
        return triggered

    def calculate_risk_level(self, triggered_rules: List[InsuranceRule]) -> str:
        """
        基于触发规则的数量和级别计算风险等级

        Args:
            triggered_rules: 触发的规则列表

        Returns:
            风险等级 (low/medium/high/critical)
        """
        if not triggered_rules:
            return 'low'

        # 计算加权总分
        total_score = 0.0
        for rule in triggered_rules:
            weight = RISK_LEVEL_WEIGHTS.get(rule.risk_level, 1.0)
            total_score += weight

        # 基于分数计算风险等级
        # low: <1.0, medium: >=1.0 to <3.0, high: >=3.0 to <5.0, critical: >=5.0
        if total_score >= 5.0:
            return 'critical'
        elif total_score >= 3.0:
            return 'high'
        elif total_score >= 1.0:
            return 'medium'
        else:
            return 'low'

    def generate_suggestion(self, rule: InsuranceRule) -> str:
        """
        根据规则生成建议

        Args:
            rule: 触发的规则

        Returns:
            建议文本
        """
        return f"根据规则 {rule.rule_id}：{rule.description}"