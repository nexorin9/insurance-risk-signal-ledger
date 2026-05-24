"""配置管理模块测试"""
import pytest
import tempfile
import os
from pathlib import Path

from src.config import (
    Config,
    RiskConfig,
    WebhookConfig,
    OutputConfig,
    load_config,
    save_default_config
)


class TestRiskConfig:
    """RiskConfig 测试类"""

    def test_risk_config_defaults(self):
        """测试 RiskConfig 默认值"""
        config = RiskConfig()
        assert config.low_threshold == 1.0
        assert config.medium_threshold == 3.0
        assert config.high_threshold == 5.0
        assert config.default_time_window == 60
        assert config.min_order_count == 2


class TestWebhookConfig:
    """WebhookConfig 测试类"""

    def test_webhook_config_defaults(self):
        """测试 WebhookConfig 默认值"""
        config = WebhookConfig()
        assert config.enabled == False
        assert config.url == ""
        assert config.timeout == 10


class TestOutputConfig:
    """OutputConfig 测试类"""

    def test_output_config_defaults(self):
        """测试 OutputConfig 默认值"""
        config = OutputConfig()
        assert config.default_format == "csv"
        assert config.default_output_path == "risk_signals.csv"
        assert config.include_timestamp == True


class TestConfig:
    """Config 测试类"""

    def test_config_defaults(self):
        """测试 Config 默认值"""
        config = Config()
        assert isinstance(config.risk, RiskConfig)
        assert isinstance(config.webhook, WebhookConfig)
        assert isinstance(config.output, OutputConfig)
        assert config.log_level == "INFO"
        assert config.log_file is None
        assert config.data_dir == "data"

    def test_config_from_dict(self):
        """测试从字典创建配置"""
        data = {
            "risk": {
                "low_threshold": 2.0,
                "medium_threshold": 4.0,
            },
            "webhook": {
                "enabled": True,
                "url": "https://example.com/webhook",
            }
        }
        config = Config.from_dict(data)
        assert config.risk.low_threshold == 2.0
        assert config.risk.medium_threshold == 4.0
        assert config.webhook.enabled == True
        assert config.webhook.url == "https://example.com/webhook"


class TestLoadConfig:
    """load_config 测试类"""

    def test_load_config_file_not_found(self):
        """测试加载不存在的配置文件"""
        config = load_config("/nonexistent/path/config.yaml")
        # 应返回默认配置
        assert isinstance(config, Config)

    def test_load_config_with_yaml(self):
        """测试加载 YAML 配置文件"""
        import yaml

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False, encoding='utf-8') as f:
            yaml.dump({
                "risk": {
                    "low_threshold": 1.5
                }
            }, f)
            config_path = f.name

        try:
            config = load_config(config_path)
            assert config.risk.low_threshold == 1.5
        finally:
            Path(config_path).unlink(missing_ok=True)


class TestSaveDefaultConfig:
    """save_default_config 测试类"""

    def test_save_default_config(self):
        """测试保存默认配置"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False, encoding='utf-8') as f:
            output_path = f.name

        try:
            save_default_config(output_path)
            assert Path(output_path).exists()

            # 验证内容
            with open(output_path, 'r', encoding='utf-8') as f:
                content = f.read()
                assert "risk:" in content
                assert "low_threshold:" in content
        finally:
            Path(output_path).unlink(missing_ok=True)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])