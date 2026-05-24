"""关联规则风险检测引擎：跨医嘱关联分析、时间窗口聚集检测、非平凡风险评分"""
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any, Tuple

try:
    from .models import HisOrder, InsuranceRule, RiskSignal, RISK_LEVEL_WEIGHTS, get_risk_level_weight
except ImportError:
    from models import HisOrder, InsuranceRule, RiskSignal, RISK_LEVEL_WEIGHTS, get_risk_level_weight
try:
    from .rule_evaluator import RuleEvaluator
except ImportError:
    from rule_evaluator import RuleEvaluator


class RiskDetector:
    """风险检测器"""

    def __init__(self):
        self.evaluator = RuleEvaluator()

    def detect_single(self, order: HisOrder, rules: List[InsuranceRule]) -> List[RiskSignal]:
        """
        检测单条医嘱违规

        Args:
            order: HIS 医嘱
            rules: 医保规则列表

        Returns:
            风险信号列表
        """
        signals = []
        triggered_rules = []

        for rule in rules:
            if self.evaluator.evaluate(order, rule):
                triggered_rules.append(rule)

        if not triggered_rules:
            return signals

        # 计算综合风险等级
        risk_level = self.evaluator.calculate_risk_level(triggered_rules)

        # 生成风险信号（按触发规则合并）
        risk_types = [r.description for r in triggered_rules]
        risk_type = " | ".join(risk_types) if len(risk_types) > 1 else risk_types[0]

        # 生成建议
        suggestions = [self.evaluator.generate_suggestion(r) for r in triggered_rules]
        suggestion = "；".join(suggestions)

        signal = RiskSignal(
            order_id=order.order_id,
            risk_type=risk_type,
            risk_level=risk_level,
            detected_at=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            suggestion=suggestion
        )
        signals.append(signal)

        return signals

    def detect_batch(self, orders: List[HisOrder], rules: List[InsuranceRule]) -> List[RiskSignal]:
        """
        批量检测医嘱列表

        Args:
            orders: 医嘱列表
            rules: 规则列表

        Returns:
            所有风险信号列表
        """
        all_signals = []
        for order in orders:
            signals = self.detect_single(order, rules)
            all_signals.extend(signals)
        return all_signals

    def calculate_base_score(self, rule: InsuranceRule) -> float:
        """
        计算基础风险评分：风险等级 × 权重系数

        Args:
            rule: 触发的规则

        Returns:
            风险评分
        """
        return get_risk_level_weight(rule.risk_level)

    def calculate_association_score(
        self,
        orders: List[HisOrder],
        rules: List[InsuranceRule],
        time_window: int = 60
    ) -> float:
        """
        计算关联风险评分（跨医嘱关联度 × 风险等级 × 时间窗口权重）

        Args:
            orders: 关联医嘱列表
            rules: 规则列表
            time_window: 时间窗口（分钟）

        Returns:
            关联风险评分
        """
        if not orders or not rules:
            return 0.0

        # 时间窗口权重
        time_weight = 1.0
        if time_window > 0:
            # 时间窗口越大，权重越低（最多衰减到 0.5）
            time_weight = max(0.5, 1.0 - (time_window / 1000))

        # 计算关联度（触发规则的医嘱数量 / 总医嘱数量）
        triggered_count = 0
        for order in orders:
            for rule in rules:
                if self.evaluator.evaluate(order, rule):
                    triggered_count += 1
                    break

        association_rate = triggered_count / len(orders) if orders else 0

        # 计算平均风险等级
        total_score = 0.0
        for order in orders:
            for rule in rules:
                if self.evaluator.evaluate(order, rule):
                    total_score += self.calculate_base_score(rule)
                    break

        avg_risk = total_score / triggered_count if triggered_count > 0 else 0

        # 综合评分
        score = association_rate * avg_risk * time_weight
        return score

    def detect_association(
        self,
        orders: List[HisOrder],
        rules: List[InsuranceRule]
    ) -> List[RiskSignal]:
        """
        检测跨医嘱关联违规（外延违规模式）

        Args:
            orders: 医嘱列表
            rules: 规则列表

        Returns:
            关联风险信号列表
        """
        signals = []

        # 按患者分组
        patient_orders: Dict[str, List[HisOrder]] = {}
        for order in orders:
            if order.patient_id not in patient_orders:
                patient_orders[order.patient_id] = []
            patient_orders[order.patient_id].append(order)

        # 按科室分组
        dept_orders: Dict[str, List[HisOrder]] = {}
        for order in orders:
            if order.dept not in dept_orders:
                dept_orders[order.dept] = []
            dept_orders[order.dept].append(order)

        # 检测时间窗口聚集（同一患者短时间多医嘱）
        for patient_id, patient_order_list in patient_orders.items():
            if len(patient_order_list) < 2:
                continue

            # 按时间排序
            sorted_orders = sorted(
                patient_order_list,
                key=lambda o: datetime.strptime(o.prescribe_time, '%Y-%m-%d %H:%M:%S')
            )

            # 检测时间窗口内的聚集
            for i, order in enumerate(sorted_orders):
                for rule in rules:
                    if rule.condition_set.time_window and rule.condition_set.min_count:
                        time_window = rule.condition_set.time_window
                        min_count = rule.condition_set.min_count

                        # 查找时间窗口内的相关医嘱
                        order_time = datetime.strptime(order.prescribe_time, '%Y-%m-%d %H:%M:%S')
                        related = [order]
                        for other in sorted_orders[i+1:]:
                            other_time = datetime.strptime(other.prescribe_time, '%Y-%m-%d %H:%M:%S')
                            delta = (other_time - order_time).total_seconds() / 60
                            if delta <= time_window:
                                # 检查是否满足规则条件
                                if self.evaluator.evaluate(other, rule):
                                    related.append(other)

                        if len(related) >= min_count:
                            # 生成关联风险信号
                            score = self.calculate_association_score(
                                related, [rule], time_window
                            )
                            risk_level = self._score_to_risk_level(score)

                            order_ids = ",".join([o.order_id for o in related])
                            signal = RiskSignal(
                                order_id=order_ids,
                                risk_type=f"外延违规-关联不符: {rule.description}",
                                risk_level=risk_level,
                                detected_at=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                                suggestion=f"患者 {patient_id} 在 {time_window} 分钟内出现 {len(related)} 条关联医嘱，请核实是否存在违规"
                            )
                            signals.append(signal)

        # 检测跨医嘱关联（如关节腔注射+手术操作不符）
        for dept, dept_order_list in dept_orders.items():
            for rule in rules:
                if not rule.condition_set.item_codes:
                    continue

                # 查找匹配规则的医嘱
                matched_orders = []
                for order in dept_order_list:
                    if self.evaluator.evaluate(order, rule):
                        matched_orders.append(order)

                if len(matched_orders) < 2:
                    continue

                # 按患者检查是否有同一患者同时满足多个条件
                patient_matched: Dict[str, List[HisOrder]] = {}
                for order in matched_orders:
                    if order.patient_id not in patient_matched:
                        patient_matched[order.patient_id] = []
                    patient_matched[order.patient_id].append(order)

                for patient_id, pm_orders in patient_matched.items():
                    if len(pm_orders) >= 2:
                        # 跨医嘱关联检测
                        score = self.calculate_association_score(
                            pm_orders, [rule],
                            time_window=rule.condition_set.time_window or 60
                        )
                        risk_level = self._score_to_risk_level(score)

                        order_ids = ",".join([o.order_id for o in pm_orders])
                        signal = RiskSignal(
                            order_id=order_ids,
                            risk_type=f"外延违规-跨医嘱关联: {rule.description}",
                            risk_level=risk_level,
                            detected_at=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                            suggestion=f"患者 {patient_id} 在科室 {dept} 有 {len(pm_orders)} 条关联医嘱触发规则 {rule.rule_id}，请核实外延合规性"
                        )
                        signals.append(signal)

        return signals

    def detect_time_aggregation(
        self,
        orders: List[HisOrder],
        time_window: int = 60,
        min_count: int = 3
    ) -> List[RiskSignal]:
        """
        检测时间窗口聚集：同一患者/同一科室的短时间多医嘱

        Args:
            orders: 医嘱列表
            time_window: 时间窗口（分钟）
            min_count: 最小医嘱数量

        Returns:
            聚集风险信号列表
        """
        signals = []

        # 按患者分组
        patient_orders: Dict[str, List[HisOrder]] = {}
        for order in orders:
            if order.patient_id not in patient_orders:
                patient_orders[order.patient_id] = []
            patient_orders[order.patient_id].append(order)

        for patient_id, order_list in patient_orders.items():
            if len(order_list) < min_count:
                continue

            # 按时间排序
            sorted_orders = sorted(
                order_list,
                key=lambda o: datetime.strptime(o.prescribe_time, '%Y-%m-%d %H:%M:%S')
            )

            # 滑动窗口检测
            for i in range(len(sorted_orders) - min_count + 1):
                window_orders = sorted_orders[i:i+min_count]
                start_time = datetime.strptime(window_orders[0].prescribe_time, '%Y-%m-%d %H:%M:%S')
                end_time = datetime.strptime(window_orders[-1].prescribe_time, '%Y-%m-%d %H:%M:%S')
                delta_minutes = (end_time - start_time).total_seconds() / 60

                if delta_minutes <= time_window:
                    order_ids = ",".join([o.order_id for o in window_orders])
                    signal = RiskSignal(
                        order_id=order_ids,
                        risk_type="时间聚集-短时间多医嘱",
                        risk_level="medium",
                        detected_at=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                        suggestion=f"患者 {patient_id} 在 {delta_minutes:.0f} 分钟内出现 {len(window_orders)} 条医嘱，请关注是否存在过度医疗"
                    )
                    signals.append(signal)

        return signals

    def calculate_confidence(
        self,
        orders: List[HisOrder],
        rule: InsuranceRule
    ) -> float:
        """
        计算关联规则置信度

        Args:
            orders: 关联医嘱列表
            rule: 关联规则

        Returns:
            置信度 (0.0 ~ 1.0)
        """
        if not orders:
            return 0.0

        triggered = sum(1 for o in orders if self.evaluator.evaluate(o, rule))
        confidence = triggered / len(orders) if orders else 0.0
        return confidence

    def _score_to_risk_level(self, score: float) -> str:
        """将评分转换为风险等级"""
        if score >= 5.0:
            return "critical"
        elif score >= 3.0:
            return "high"
        elif score >= 1.0:
            return "medium"
        else:
            return "low"