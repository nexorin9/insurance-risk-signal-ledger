"""配置管理模块：支持 YAML 配置文件"""
import os
from pathlib import Path
from typing import Optional, Dict, Any
from dataclasses import dataclass, field

try:
    from .logger import get_logger
except ImportError:
    from logger import get_logger

logger = get_logger()


@dataclass
class RiskConfig:
    """风险检测配置"""
    # 风险等级阈值
    low_threshold: float = 1.0
    medium_threshold: float = 3.0
    high_threshold: float = 5.0

    # 时间窗口默认值（分钟）
    default_time_window: int = 60

    # 最小医嘱数量阈值
    min_order_count: int = 2


@dataclass
class WebhookConfig:
    """Webhook 配置"""
    enabled: bool = False
    url: str = ""
    timeout: int = 10


@dataclass
class OutputConfig:
    """输出配置"""
    default_format: str = "csv"
    default_output_path: str = "risk_signals.csv"
    include_timestamp: bool = True


@dataclass
class Config:
    """全局配置类"""
    # 风险检测配置
    risk: RiskConfig = field(default_factory=RiskConfig)

    # Webhook 配置
    webhook: WebhookConfig = field(default_factory=WebhookConfig)

    # 输出配置
    output: OutputConfig = field(default_factory=OutputConfig)

    # 日志配置
    log_level: str = "INFO"
    log_file: Optional[str] = None

    # 数据配置
    data_dir: str = "data"

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Config":
        """从字典创建配置"""
        config = cls()

        if "risk" in data:
            risk_data = data["risk"]
            config.risk = RiskConfig(
                low_threshold=risk_data.get("low_threshold", config.risk.low_threshold),
                medium_threshold=risk_data.get("medium_threshold", config.risk.medium_threshold),
                high_threshold=risk_data.get("high_threshold", config.risk.high_threshold),
                default_time_window=risk_data.get("default_time_window", config.risk.default_time_window),
                min_order_count=risk_data.get("min_order_count", config.risk.min_order_count),
            )

        if "webhook" in data:
            webhook_data = data["webhook"]
            config.webhook = WebhookConfig(
                enabled=webhook_data.get("enabled", config.webhook.enabled),
                url=webhook_data.get("url", config.webhook.url),
                timeout=webhook_data.get("timeout", config.webhook.timeout),
            )

        if "output" in data:
            output_data = data["output"]
            config.output = OutputConfig(
                default_format=output_data.get("default_format", config.output.default_format),
                default_output_path=output_data.get("default_output_path", config.output.default_output_path),
                include_timestamp=output_data.get("include_timestamp", config.output.include_timestamp),
            )

        if "log" in data:
            log_data = data["log"]
            config.log_level = log_data.get("level", config.log_level)
            config.log_file = log_data.get("file", config.log_file)

        if "data" in data:
            config.data_dir = data["data"].get("dir", config.data_dir)

        return config


def load_config(config_path: Optional[str] = None) -> Config:
    """加载配置文件

    Args:
        config_path: 配置文件路径（可选）

    Returns:
        Config 实例
    """
    if config_path is None:
        # 尝试从默认路径加载
        default_paths = [
            "config.yaml",
            "config.yml",
            ".config.yaml",
            ".insurance-risk-signal-ledger.yaml",
        ]
        for path in default_paths:
            if Path(path).exists():
                config_path = path
                break

    if config_path is None:
        logger.info("未找到配置文件，使用默认配置")
        return Config()

    logger.info(f"加载配置文件: {config_path}")

    try:
        import yaml
        with open(config_path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)

        if data is None:
            return Config()

        return Config.from_dict(data)
    except ImportError:
        logger.warning("PyYAML 未安装，无法解析配置文件，使用默认配置")
        return Config()
    except Exception as e:
        logger.error(f"加载配置文件失败: {e}，使用默认配置")
        return Config()


def save_default_config(output_path: str = "config.yaml.example") -> None:
    """生成默认配置文件示例

    Args:
        output_path: 输出路径
    """
    config = Config()

    content = f"""# 保险风险信号台账配置文件
# ================================

# 风险检测配置
risk:
  # 风险等级阈值
  low_threshold: {config.risk.low_threshold}
  medium_threshold: {config.risk.medium_threshold}
  high_threshold: {config.risk.high_threshold}
  # 默认时间窗口（分钟）
  default_time_window: {config.risk.default_time_window}
  # 最小医嘱数量
  min_order_count: {config.risk.min_order_count}

# Webhook 配置
webhook:
  enabled: {config.webhook.enabled}
  url: "{config.webhook.url}"
  timeout: {config.webhook.timeout}

# 输出配置
output:
  default_format: "{config.output.default_format}"
  default_output_path: "{config.output.default_output_path}"
  include_timestamp: {config.output.include_timestamp}

# 日志配置
log:
  level: "{config.log_level}"
  file: {config.log_file if config.log_file else "null"}

# 数据配置
data:
  dir: "{config.data_dir}"
"""

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(content)

    logger.info(f"默认配置已保存到: {output_path}")