"""HTML 报告生成器测试"""
import pytest
import tempfile
from pathlib import Path

from src.html_report import HtmlReportGenerator
from src.models import RiskSignal


class TestHtmlReportGenerator:
    """HtmlReportGenerator 测试类"""

    def _create_signals(self):
        """创建测试用风险信号"""
        return [
            RiskSignal(
                order_id="ORD001",
                risk_type="外延违规",
                risk_level="high",
                detected_at="2024-05-15 08:30:00",
                suggestion="建议联系科室"
            ),
            RiskSignal(
                order_id="ORD002",
                risk_type="时间聚集",
                risk_level="medium",
                detected_at="2024-05-15 09:00:00",
                suggestion="建议关注"
            ),
        ]

    def test_generate_report(self):
        """测试生成 HTML 报告"""
        signals = self._create_signals()
        generator = HtmlReportGenerator(signals, title="测试报告")

        with tempfile.NamedTemporaryFile(mode='w', suffix='.html', delete=False, encoding='utf-8') as f:
            output_path = f.name

        try:
            generator.generate(output_path)
            assert Path(output_path).exists()

            with open(output_path, 'r', encoding='utf-8') as f:
                content = f.read()
                assert "测试报告" in content
                assert "风险信号" in content
                assert "ORD001" in content
        finally:
            Path(output_path).unlink(missing_ok=True)

    def test_generate_inline(self):
        """测试生成内联 HTML"""
        signals = self._create_signals()
        generator = HtmlReportGenerator(signals)
        html = generator.generate_inline()

        assert "风险信号检测报告" in html
        assert "外延违规" in html
        assert "ORD001" in html

    def test_empty_signals(self):
        """测试空信号列表"""
        generator = HtmlReportGenerator([], title="空报告")
        html = generator.generate_inline()

        assert "空报告" in html
        assert "未检测到风险信号" in html

    def test_report_structure(self):
        """测试报告结构"""
        signals = self._create_signals()
        generator = HtmlReportGenerator(signals)
        html = generator.generate_inline()

        # 验证关键结构元素
        assert "<!DOCTYPE html>" in html
        assert "<html" in html
        assert "<head>" in html
        assert "<body>" in html
        assert "风险信号详情" in html
        assert "风险等级分布" in html

    def test_risk_badge_classes(self):
        """测试风险标签样式"""
        signals = [
            RiskSignal(
                order_id="ORD001",
                risk_type="外延违规",
                risk_level="high",
                detected_at="2024-05-15 08:30:00",
                suggestion="建议"
            ),
        ]
        generator = HtmlReportGenerator(signals)
        html = generator.generate_inline()

        assert "risk-high" in html
        assert "HIGH" in html


if __name__ == "__main__":
    pytest.main([__file__, "-v"])