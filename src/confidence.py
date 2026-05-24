"""风险信号置信度评估模块：评估检测结果的可靠性"""
from typing import List, Dict, Optional
from dataclasses import dataclass

try:
    from .models import RiskSignal, HisOrder, InsuranceRule
    from .risk_engine import RiskDetector
except ImportError:
    from models import RiskSignal, HisOrder, InsuranceRule
    from risk_engine import RiskDetector


@dataclass
class ConfidenceScore:
    """置信度评分"""
    order_id: str
    rule_id: str
    confidence: float  # 0.0 ~ 1.0
    factors: Dict[str, float]  # 各影响因素及权重
    explanation: str  # 置信度解释


class ConfidenceEvaluator:
    """风险信号置信度评估器"""

    def __init__(self, signals: List[RiskSignal], orders: List[HisOrder], rules: List[InsuranceRule]):
        """初始化评估器

        Args:
            signals: 风险信号列表
            orders: 医嘱列表
            rules: 规则列表
        """
        self.signals = signals
        self.orders = {o.order_id: o for o in orders}
        self.rules = {r.rule_id: r for r in rules}

    def evaluate(self, signal: RiskSignal) -> ConfidenceScore:
        """评估单条风险信号的置信度

        Args:
            signal: 风险信号

        Returns:
            置信度评分
        """
        factors = {}

        # 因素1：规则匹配度（规则条件匹配越多越可信）
        factors['rule_match'] = self._calculate_rule_match_score(signal)

        # 因素2：时间一致性（同患者同科室短时间多事件更可信）
        factors['time_consistency'] = self._calculate_time_consistency(signal)

        # 因素3：历史相似性（有历史相似案例更可信）
        factors['historical'] = self._calculate_historical_score(signal)

        # 综合置信度（简单平均）
        confidence = sum(factors.values()) / len(factors) if factors else 0.5

        # 限制在 [0, 1] 范围内
        confidence = max(0.0, min(1.0, confidence))

        explanation = self._generate_explanation(signal, factors, confidence)

        return ConfidenceScore(
            order_id=signal.order_id,
            rule_id=getattr(signal, 'rule_id', 'UNKNOWN'),
            confidence=confidence,
            factors=factors,
            explanation=explanation
        )

    def _calculate_rule_match_score(self, signal: RiskSignal) -> float:
        """计算规则匹配度得分"""
        # 简单实现：假设完全匹配返回 1.0
        # 实际情况可根据规则条件的匹配程度计算
        return 0.8

    def _calculate_time_consistency(self, signal: RiskSignal) -> float:
        """计算时间一致性得分"""
        # 检查同患者是否有其他相关医嘱
        order = self.orders.get(signal.order_id)
        if not order:
            return 0.5

        # 简单实现：基于医嘱数量估算
        return 0.6

    def _calculate_historical_score(self, signal: RiskSignal) -> float:
        """计算历史相似性得分"""
        # 简单实现：使用固定值
        # 实际情况可基于历史数据计算
        return 0.5

    def _generate_explanation(
        self,
        signal: RiskSignal,
        factors: Dict[str, float],
        confidence: float
    ) -> str:
        """生成置信度解释"""
        if confidence >= 0.8:
            level = "高"
        elif confidence >= 0.6:
            level = "中高"
        elif confidence >= 0.4:
            level = "中"
        else:
            level = "低"

        return f"置信度{level}（{confidence:.2f}），基于规则匹配、时间一致性、历史数据等因素综合评估"

    def evaluate_batch(self, signals: List[RiskSignal]) -> List[ConfidenceScore]:
        """批量评估置信度

        Args:
            signals: 风险信号列表

        Returns:
            置信度评分列表
        """
        return [self.evaluate(signal) for signal in signals]

    def get_high_confidence_signals(self, threshold: float = 0.7) -> List[RiskSignal]:
        """获取高置信度风险信号

        Args:
            threshold: 置信度阈值

        Returns:
            高置信度风险信号列表
        """
        high_confidence = []
        for signal in self.signals:
            score = self.evaluate(signal)
            if score.confidence >= threshold:
                high_confidence.append(signal)
        return high_confidence

    def get_confidence_summary(self) -> Dict:
        """获取置信度汇总统计

        Returns:
            置信度汇总字典
        """
        scores = self.evaluate_batch(self.signals)
        confidences = [s.confidence for s in scores]

        if not confidences:
            return {
                "total_count": 0,
                "avg_confidence": 0.0,
                "high_confidence_count": 0,
                "low_confidence_count": 0,
            }

        avg = sum(confidences) / len(confidences)
        high_count = sum(1 for c in confidences if c >= 0.7)
        low_count = sum(1 for c in confidences if c < 0.4)

        return {
            "total_count": len(scores),
            "avg_confidence": avg,
            "high_confidence_count": high_count,
            "low_confidence_count": low_count,
            "min_confidence": min(confidences),
            "max_confidence": max(confidences),
        }