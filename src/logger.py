"""日志模块：统一日志记录，支持 console + file 双输出"""
import logging
import sys
from pathlib import Path
from typing import Optional


class Logger:
    """统一日志记录器"""

    def __init__(
        self,
        name: str = "insurance-risk-signal-ledger",
        level: str = "INFO",
        log_file: Optional[str] = None,
        verbose: bool = False
    ):
        """初始化日志记录器

        Args:
            name: 日志记录器名称
            level: 日志级别 (DEBUG/INFO/WARNING/ERROR)
            log_file: 日志文件路径（可选）
            verbose: 是否为 verbose 模式
        """
        self.name = name
        self.verbose = verbose
        self._log_file = log_file

        # 设置日志级别
        numeric_level = getattr(logging, level.upper(), logging.INFO)
        self._level = numeric_level

        # 创建 logger
        self._logger = logging.getLogger(name)
        self._logger.setLevel(numeric_level)
        self._logger.handlers.clear()

        # 设置格式
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )

        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(numeric_level)
        console_handler.setFormatter(formatter)
        self._logger.addHandler(console_handler)

        # File handler（如果指定了日志文件）
        if log_file:
            file_handler = logging.FileHandler(log_file, encoding='utf-8')
            file_handler.setLevel(numeric_level)
            file_handler.setFormatter(formatter)
            self._logger.addHandler(file_handler)

    def debug(self, message: str):
        """记录 DEBUG 日志"""
        self._logger.debug(message)

    def info(self, message: str):
        """记录 INFO 日志"""
        self._logger.info(message)

    def warning(self, message: str):
        """记录 WARNING 日志"""
        self._logger.warning(message)

    def error(self, message: str):
        """记录 ERROR 日志"""
        self._logger.error(message)

    @property
    def logger(self) -> logging.Logger:
        """获取底层 logger 实例"""
        return self._logger


# 全局默认 logger 实例
_default_logger: Optional[Logger] = None


def get_logger(
    name: str = "insurance-risk-signal-ledger",
    level: str = "INFO",
    log_file: Optional[str] = None,
    verbose: bool = False
) -> Logger:
    """获取或创建全局 logger 实例

    Args:
        name: 日志记录器名称
        level: 日志级别
        log_file: 日志文件路径
        verbose: 是否为 verbose 模式

    Returns:
        Logger 实例
    """
    global _default_logger
    if _default_logger is None:
        _default_logger = Logger(name=name, level=level, log_file=log_file, verbose=verbose)
    return _default_logger


def reset_logger():
    """重置全局 logger 实例"""
    global _default_logger
    _default_logger = None