"""CLI 模块测试"""
import pytest
from click.testing import CliRunner
import tempfile
import os
import sys

# 添加 src 目录到 path 以便导入
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

# 现在导入 cli 模块（修复相对导入问题）
import cli
main = cli.main


class TestCLI:
    """CLI 测试类"""

    def setup_method(self):
        """每个测试方法前设置"""
        self.runner = CliRunner()

    def test_cli_help(self):
        """测试 CLI 帮助信息"""
        result = self.runner.invoke(main, ['--help'])
        assert result.exit_code == 0
        assert '医疗保险风险信号检测工具' in result.output

    def test_cli_missing_orders(self):
        """测试缺少医嘱文件参数"""
        result = self.runner.invoke(main, ['--rules', 'rules.json'])
        assert result.exit_code == 2
        assert 'Missing option' in result.output

    def test_cli_missing_rules(self):
        """测试缺少规则文件参数"""
        result = self.runner.invoke(main, ['--orders', 'orders.csv'])
        assert result.exit_code == 2
        assert 'Missing option' in result.output

    def test_cli_file_not_found(self):
        """测试文件不存在"""
        result = self.runner.invoke(main, [
            '--orders', 'nonexistent_orders.csv',
            '--rules', 'nonexistent_rules.json'
        ])
        assert result.exit_code == 1
        assert '文件不存在' in result.output

    def test_cli_no_color(self):
        """测试禁用彩色输出"""
        result = self.runner.invoke(main, [
            '--orders', 'nonexistent_orders.csv',
            '--rules', 'nonexistent_rules.json',
            '--no-color'
        ])
        assert result.exit_code == 1

    def test_cli_with_real_data(self):
        """测试使用真实 mock 数据文件（编码正确）"""
        import tempfile
        import shutil

        # 创建临时目录
        tmpdir = tempfile.mkdtemp()
        try:
            # 创建测试文件 - 使用英文避免编码问题
            orders_content = 'order_id,patient_id,item_code,charge_code,dept,prescribe_time\nORD001,P123456,JC001,CC001,Orthopedic,2024-05-15 10:30:00'
            rules_content = '{"rules": [{"rule_id": "R001", "condition_set": {"item_codes": ["JC999"]}, "risk_level": "high", "description": "Test rule"}]}'

            orders_path = os.path.join(tmpdir, 'orders.csv')
            rules_path = os.path.join(tmpdir, 'rules.json')

            with open(orders_path, 'w', encoding='utf-8') as f:
                f.write(orders_content)
            with open(rules_path, 'w', encoding='utf-8') as f:
                f.write(rules_content)

            result = self.runner.invoke(main, [
                '--orders', orders_path,
                '--rules', rules_path,
                '--verbose'
            ])
            # 无匹配规则，不应有风险信号
            assert '未检测到风险信号' in result.output or result.exit_code == 0
        finally:
            shutil.rmtree(tmpdir)