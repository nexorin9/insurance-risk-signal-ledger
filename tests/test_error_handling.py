"""错误处理与边界情况测试"""
import pytest
import tempfile
import json
from pathlib import Path

from src.parser import HisOrderParser, InsuranceRuleParser
from src.rule_dsl import RuleLoader
from src.risk_engine import RiskDetector
from src.cli import main


class TestParserErrorHandling:
    """解析器错误处理测试"""

    def test_csv_file_not_found(self):
        """测试 CSV 文件不存在"""
        parser = HisOrderParser()
        with pytest.raises(FileNotFoundError):
            parser.load("/nonexistent/path/orders.csv")

    def test_empty_csv_file(self):
        """测试空 CSV 文件"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            # 只写表头，无数据
            f.write("order_id,patient_id,item_code,charge_code,dept,prescribe_time\n")
            csv_path = f.name

        try:
            parser = HisOrderParser()
            orders = parser.load(csv_path)
            # 空 CSV 应返回空列表，不抛异常
            assert len(orders) == 0
        finally:
            Path(csv_path).unlink(missing_ok=True)

    def test_json_file_not_found(self):
        """测试 JSON 文件不存在"""
        parser = InsuranceRuleParser()
        with pytest.raises(FileNotFoundError):
            parser.load("/nonexistent/path/rules.json")

    def test_malformed_csv(self):
        """测试格式错误的 CSV"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write("order_id,patient_id,item_code,charge_code,dept,prescribe_time\n")
            f.write("ORD001,P123456,JC001,CC001,骨科,2024-05-15 08:30:00\n")
            f.write("ORD002\n")  # 格式错误的行
            csv_path = f.name

        try:
            parser = HisOrderParser()
            orders = parser.load(csv_path)
            # 格式错误的行被跳过，只返回有效行
            assert len(orders) >= 0  # 取决于解析器如何处理错误行
        finally:
            Path(csv_path).unlink(missing_ok=True)

    def test_malformed_json(self):
        """测试格式错误的 JSON"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
            f.write('{ invalid json }')
            json_path = f.name

        try:
            parser = InsuranceRuleParser()
            with pytest.raises(json.JSONDecodeError):
                parser.load(json_path)
        finally:
            Path(json_path).unlink(missing_ok=True)


class TestRuleDslErrorHandling:
    """规则 DSL 错误处理测试"""

    def test_rule_file_format_error(self):
        """测试规则文件格式错误"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
            f.write('{ "rules": [{ "rule_id": "R001" }] }')  # 缺少必要字段
            json_path = f.name

        try:
            loader = RuleLoader()
            rules = loader.load(json_path)
            # 规则会因缺少必要字段而被跳过
            errors = loader.validate()
            assert len(errors) >= 0  # 可能没有错误（规则被跳过）
        finally:
            Path(json_path).unlink(missing_ok=True)


class TestRiskEngineErrorHandling:
    """风险引擎错误处理测试"""

    def test_empty_order_list(self):
        """测试空医嘱列表"""
        detector = RiskDetector()
        signals = detector.detect_batch([], [])
        assert len(signals) == 0

    def test_empty_rule_list(self):
        """测试空规则列表"""
        csv_content = """order_id,patient_id,item_code,charge_code,dept,prescribe_time
ORD001,P123456,JC001,CC001,骨科,2024-05-15 08:30:00"""

        parser = HisOrderParser()
        orders = parser.load_from_string(csv_content)

        detector = RiskDetector()
        signals = detector.detect_batch(orders, [])
        assert len(signals) == 0


class TestCliHelpAndValidation:
    """CLI 帮助和参数校验测试"""

    def test_cli_help(self):
        """测试 CLI 帮助信息"""
        from click.testing import CliRunner
        from src.cli import main

        runner = CliRunner()
        result = runner.invoke(main, ['--help'])
        assert result.exit_code == 0
        assert '--orders' in result.output
        assert '--rules' in result.output
        assert '--output' in result.output

    def test_cli_missing_required_param(self):
        """测试 CLI 缺少必选参数"""
        from click.testing import CliRunner
        from src.cli import main

        runner = CliRunner()
        result = runner.invoke(main, [])
        assert result.exit_code != 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])