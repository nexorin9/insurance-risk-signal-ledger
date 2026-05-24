"""风险类型归类器：对检测到的风险进行分类统计"""
from typing import List, Dict
from collections import defaultdict

try:
    from .models import RiskSignal
except ImportError:
    from models import RiskSignal


class RiskClassifier:
    """风险信号分类器"""

    def __init__(self, signals: List[RiskSignal]):
        """初始化分类器

        Args:
            signals: 风险信号列表
        """
        self.signals = signals

    def count_by_type(self) -> Dict[str, int]:
        """按风险类型统计

        Returns:
            风险类型 -> 数量的字典
        """
        counts = defaultdict(int)
        for signal in self.signals:
            counts[signal.risk_type] += 1
        return dict(counts)

    def count_by_level(self) -> Dict[str, int]:
        """按风险等级统计

        Returns:
            风险等级 -> 数量的字典
        """
        counts = defaultdict(int)
        for signal in self.signals:
            counts[signal.risk_level] += 1
        return dict(counts)

    def count_by_dept(self, orders_dict: Dict[str, str]) -> Dict[str, int]:
        """按科室统计风险

        Args:
            orders_dict: order_id -> dept 的映射字典

        Returns:
            科室 -> 数量的字典
        """
        counts = defaultdict(int)
        for signal in self.signals:
            dept = orders_dict.get(signal.order_id, "未知")
            counts[dept] += 1
        return dict(counts)

    def get_top_types(self, n: int = 5) -> List[tuple]:
        """获取高频风险类型

        Args:
            n: 返回前 n 个

        Returns:
            [(风险类型, 数量), ...] 按数量降序
        """
        type_counts = self.count_by_type()
        return sorted(type_counts.items(), key=lambda x: x[1], reverse=True)[:n]

    def get_top_levels(self) -> List[tuple]:
        """获取风险等级分布

        Returns:
            风险等级分布 [(等级, 数量), ...]
        """
        level_order = ["low", "medium", "high", "critical"]
        level_counts = self.count_by_level()
        return [(level, level_counts.get(level, 0)) for level in level_order]

    def get_high_risk_signals(self) -> List[RiskSignal]:
        """获取高风险信号（high/critical）

        Returns:
            高风险信号列表
        """
        return [s for s in self.signals if s.risk_level in ["high", "critical"]]

    def get_summary(self) -> Dict:
        """获取汇总统计

        Returns:
            汇总统计字典
        """
        return {
            "total_count": len(self.signals),
            "high_risk_count": len(self.get_high_risk_signals()),
            "by_level": self.count_by_level(),
            "by_type": self.count_by_type(),
            "top_types": self.get_top_types(),
        }