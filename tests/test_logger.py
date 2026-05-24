"""日志模块测试"""
import pytest
import tempfile
import logging
from pathlib import Path

from src.logger import Logger, get_logger, reset_logger


class TestLogger:
    """Logger 测试类"""

    def test_logger_init(self):
        """测试 Logger 初始化"""
        logger = Logger(name="test_logger", level="INFO")
        assert logger.name == "test_logger"
        assert logger._level == logging.INFO

    def test_logger_verbose(self):
        """测试 verbose 模式"""
        logger = Logger(name="test_logger", verbose=True)
        assert logger.verbose == True

    def test_logger_debug(self):
        """测试 debug 日志"""
        logger = Logger(name="test_logger", level="DEBUG")
        # 不应抛出异常
        logger.debug("Debug message")

    def test_logger_info(self):
        """测试 info 日志"""
        logger = Logger(name="test_logger", level="INFO")
        logger.info("Info message")

    def test_logger_warning(self):
        """测试 warning 日志"""
        logger = Logger(name="test_logger", level="WARNING")
        logger.warning("Warning message")

    def test_logger_error(self):
        """测试 error 日志"""
        logger = Logger(name="test_logger", level="ERROR")
        logger.error("Error message")

    def test_logger_with_file(self):
        """测试文件日志"""
        import os
        import time
        # 创建临时文件路径
        temp_dir = tempfile.gettempdir()
        log_file = os.path.join(temp_dir, f"test_logger_{int(time.time())}.log")

        try:
            logger = Logger(name="test_logger", level="DEBUG", log_file=log_file)
            logger.info("Test message to file")

            # 验证日志文件存在且内容正确
            assert os.path.exists(log_file), f"Log file {log_file} was not created"
            with open(log_file, 'r', encoding='utf-8') as f:
                content = f.read()
                assert "Test message to file" in content
        finally:
            if os.path.exists(log_file):
                # 等待文件释放
                try:
                    os.unlink(log_file)
                except PermissionError:
                    pass  # 忽略 Windows 文件锁定

    def test_get_logger(self):
        """测试 get_logger 工厂方法"""
        logger = get_logger(name="test_get_logger")
        assert isinstance(logger, Logger)

    def test_get_logger_same_instance(self):
        """测试 get_logger 返回同一实例"""
        logger1 = get_logger(name="test_same")
        logger2 = get_logger(name="test_same")
        assert logger1 is logger2

    def test_reset_logger(self):
        """测试重置全局 logger"""
        logger1 = get_logger(name="test_reset")
        reset_logger()
        logger2 = get_logger(name="test_reset")
        # 重置后，新实例应该不同
        assert logger1 is not logger2

    def test_logger_level_filtering(self):
        """测试日志级别过滤"""
        logger = Logger(name="test_level", level="WARNING")
        # 低于 WARNING 的日志不应记录（这里只验证不抛异常）
        logger.warning("Warning message")
        logger.error("Error message")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])