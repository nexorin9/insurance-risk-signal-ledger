"""输出生成模块测试"""
import os
import tempfile
import pytest
from datetime import datetime
from src.models import RiskSignal
from src.output import RiskSignalWriter


class TestRiskSignalWriter:
    """测试 RiskSignalWriter 类"""

    @pytest.fixture
    def writer(self):
        return RiskSignalWriter()

    @pytest.fixture
    def sample_signals(self):
        return [
            RiskSignal(
                order_id="ORD001",
                risk_type="外延违规-关联不符",
                risk_level="high",
                detected_at="2024-05-15 14:30:00",
                suggestion="联系科室核实"
            ),
            RiskSignal(
                order_id="ORD002",
                risk_type="超适应症用药",
                risk_level="medium",
                detected_at="2024-05-15 15:00:00",
                suggestion="建议审核处方"
            ),
            RiskSignal(
                order_id="ORD003",
                risk_type="剂量异常",
                risk_level="low",
                detected_at="2024-05-15 16:00:00",
                suggestion="关注"
            ),
        ]

    def test_write_csv(self, writer, sample_signals):
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.csv', encoding='utf-8') as f:
            output_path = f.name
        try:
            writer.write_csv(sample_signals, output_path)
            assert os.path.exists(output_path)

            with open(output_path, 'r', encoding='utf-8') as f:
                content = f.read()
            assert 'order_id,risk_type,risk_level,detected_at,suggestion' in content
            assert 'ORD001' in content
            assert '外延违规-关联不符' in content
            assert 'high' in content
        finally:
            if os.path.exists(output_path):
                os.unlink(output_path)

    def test_write_json(self, writer, sample_signals):
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json', encoding='utf-8') as f:
            output_path = f.name
        try:
            writer.write_json(sample_signals, output_path)
            assert os.path.exists(output_path)

            import json
            with open(output_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            assert data['total_count'] == 3
            assert len(data['signals']) == 3
            assert data['signals'][0]['order_id'] == 'ORD001'
        finally:
            if os.path.exists(output_path):
                os.unlink(output_path)

    def test_summary_report(self, writer, sample_signals):
        report = writer.summary_report(sample_signals)

        assert report['total_count'] == 3
        assert report['by_level']['low'] == 1
        assert report['by_level']['medium'] == 1
        assert report['by_level']['high'] == 1
        assert report['by_level']['critical'] == 0
        assert report['high_risk_count'] == 1
        assert '外延违规-关联不符' in report['by_type']
        assert report['by_type']['外延违规-关联不符'] == 1

    def test_summary_report_empty(self, writer):
        report = writer.summary_report([])

        assert report['total_count'] == 0
        assert report['by_level']['low'] == 0
        assert report['by_level']['medium'] == 0
        assert report['by_level']['high'] == 0
        assert report['by_level']['critical'] == 0
        assert report['high_risk_count'] == 0
        assert report['by_type'] == {}