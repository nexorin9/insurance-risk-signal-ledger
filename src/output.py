"""风险信号输出生成器"""
import csv
import json
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime

try:
    from .models import RiskSignal
except ImportError:
    from models import RiskSignal


class RiskSignalWriter:
    """风险信号输出生成器"""

    def __init__(self):
        self._output_path: str = ""

    def write_csv(self, signals: List[RiskSignal], output_path: str) -> None:
        """输出 CSV 台账"""
        self._output_path = output_path
        fieldnames = ['order_id', 'risk_type', 'risk_level', 'detected_at', 'suggestion']

        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for signal in signals:
                writer.writerow({
                    'order_id': signal.order_id,
                    'risk_type': signal.risk_type,
                    'risk_level': signal.risk_level,
                    'detected_at': signal.detected_at,
                    'suggestion': signal.suggestion
                })

    def write_json(self, signals: List[RiskSignal], output_path: str) -> None:
        """输出 JSON（便于 API 调用）"""
        data = {
            'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'total_count': len(signals),
            'signals': [s.model_dump() for s in signals]
        }

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    @staticmethod
    def summary_report(signals: List[RiskSignal]) -> Dict[str, Any]:
        """生成汇总统计（风险等级分布、高频风险类型）"""
        if not signals:
            return {
                'total_count': 0,
                'by_level': {'low': 0, 'medium': 0, 'high': 0, 'critical': 0},
                'by_type': {},
                'high_risk_count': 0
            }

        # 按风险等级统计
        by_level = {'low': 0, 'medium': 0, 'high': 0, 'critical': 0}
        for s in signals:
            level = s.risk_level.lower()
            if level in by_level:
                by_level[level] += 1

        # 按风险类型统计
        by_type: Dict[str, int] = {}
        for s in signals:
            by_type[s.risk_type] = by_type.get(s.risk_type, 0) + 1

        # 按风险类型排序，取前5
        top_types = dict(sorted(by_type.items(), key=lambda x: x[1], reverse=True)[:5])

        return {
            'total_count': len(signals),
            'by_level': by_level,
            'by_type': top_types,
            'high_risk_count': by_level['high'] + by_level['critical']
        }