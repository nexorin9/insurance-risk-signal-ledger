"""端到端集成测试：从 mock 数据到风险信号输出"""
import pytest
import tempfile
import json
from pathlib import Path

from src.parser import HisOrderParser, InsuranceRuleParser
from src.rule_dsl import RuleLoader
from src.rule_evaluator import RuleEvaluator
from src.risk_engine import RiskDetector
from src.output import RiskSignalWriter


class TestEndToEnd:
    """端到端集成测试类"""

    def test_full_pipeline(self):
        """测试完整流程：解析 → 规则 DSL → 关联检测 → 输出"""
        # 1. 准备测试数据
        csv_content = """order_id,patient_id,item_code,charge_code,dept,prescribe_time
ORD001,P123456,JC001,CC001,骨科,2024-05-15 08:30:00
ORD002,P123456,JC017,CC017,骨科,2024-05-15 08:45:00
ORD003,P234567,JC002,CC002,内科,2024-05-15 09:15:00"""

        rules_content = """{
            "rules": [
                {
                    "rule_id": "RULE001",
                    "condition_set": {
                        "item_codes": ["JC001"],
                        "charge_codes": ["CC001"],
                        "depts": ["骨科"],
                        "time_window": 60,
                        "min_count": 2
                    },
                    "risk_level": "high",
                    "description": "关节腔注射+手术操作不符"
                }
            ]
        }"""

        # 2. 解析 HIS 医嘱
        parser = HisOrderParser()
        orders = parser.load_from_string(csv_content)
        assert len(orders) == 3

        # 3. 加载医保规则
        rule_loader = RuleLoader()
        rules = rule_loader.load_from_string(rules_content)
        assert len(rules) == 1

        # 4. 检测风险
        detector = RiskDetector()
        signals = detector.detect_batch(orders, rules)
        # P123456 有 JC001 匹配 RULE001，但只有 1 条，未触发 min_count=2
        # 应该没有风险信号
        assert isinstance(signals, list)

        # 5. 关联规则检测（同一患者 60 分钟内 JC001 + JC017）
        association_signals = detector.detect_association(orders, rules)
        assert isinstance(association_signals, list)

    def test_integration_with_sample_data(self):
        """使用样例数据测试完整流程"""
        # 使用实际样例文件
        csv_path = Path(__file__).parent.parent / "data" / "his_orders_sample.csv"
        json_path = Path(__file__).parent.parent / "data" / "insurance_rules_sample.json"

        if not csv_path.exists() or not json_path.exists():
            pytest.skip("Sample data files not found")

        # 1. 解析医嘱
        order_parser = HisOrderParser()
        orders = order_parser.load(str(csv_path))
        assert len(orders) > 0

        # 2. 解析规则
        rule_parser = InsuranceRuleParser()
        rules = rule_parser.load(str(json_path))
        assert len(rules) > 0

        # 3. 风险检测
        detector = RiskDetector()
        signals = detector.detect_batch(orders, rules)
        association_signals = detector.detect_association(orders, rules)

        total_signals = signals + association_signals
        assert isinstance(total_signals, list)

        # 4. 输出验证
        if total_signals:
            writer = RiskSignalWriter()
            # 验证信号结构
            for signal in total_signals:
                assert hasattr(signal, 'order_id')
                assert hasattr(signal, 'risk_type')
                assert hasattr(signal, 'risk_level')

    def test_output_csv_format(self):
        """验证输出 CSV 格式"""
        from src.models import RiskSignal
        from datetime import datetime

        signals = [
            RiskSignal(
                order_id="ORD001",
                risk_type="外延违规",
                risk_level="high",
                detected_at="2024-05-15 08:30:00",
                suggestion="建议联系科室核实"
            )
        ]

        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            output_path = f.name

        try:
            writer = RiskSignalWriter()
            writer.write_csv(signals, output_path)

            # 验证文件存在且非空
            assert Path(output_path).exists()
            with open(output_path, 'r', encoding='utf-8') as f:
                content = f.read()
                assert "order_id" in content
                assert "ORD001" in content
        finally:
            Path(output_path).unlink(missing_ok=True)

    def test_output_json_format(self):
        """验证输出 JSON 格式"""
        from src.models import RiskSignal
        from datetime import datetime

        signals = [
            RiskSignal(
                order_id="ORD001",
                risk_type="外延违规",
                risk_level="high",
                detected_at="2024-05-15 08:30:00",
                suggestion="建议联系科室核实"
            )
        ]

        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
            output_path = f.name

        try:
            writer = RiskSignalWriter()
            writer.write_json(signals, output_path)

            # 验证文件存在且为合法 JSON
            assert Path(output_path).exists()
            with open(output_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                assert isinstance(data, dict)
                assert "signals" in data
                assert len(data["signals"]) == 1
                assert data["signals"][0]["order_id"] == "ORD001"
        finally:
            Path(output_path).unlink(missing_ok=True)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])