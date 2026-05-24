"""风险卡片 HTML 页面测试"""
import pytest
from pathlib import Path


def test_risk_card_html_exists():
    """验证风险卡片 HTML 文件存在"""
    html_path = Path(__file__).parent.parent / "templates" / "risk_card.html"
    assert html_path.exists(), f"risk_card.html not found at {html_path}"


def test_risk_card_html_syntax():
    """验证风险卡片 HTML 语法正确"""
    html_path = Path(__file__).parent.parent / "templates" / "risk_card.html"
    content = html_path.read_text(encoding="utf-8")

    # 基础语法检查
    assert "<!DOCTYPE html>" in content, "Missing DOCTYPE"
    assert "<html" in content, "Missing <html> tag"
    assert "</html>" in content, "Missing </html> tag"
    assert "<head>" in content, "Missing <head> tag"
    assert "</head>" in content, "Missing </head> tag"
    assert "<body>" in content, "Missing <body> tag"
    assert "</body>" in content, "Missing </body> tag"

    # 检查关键元素
    assert 'id="app"' in content, "Missing app container"
    assert "renderCard" in content, "Missing renderCard function"
    assert "signal-item" in content, "Missing signal-item styling"


def test_risk_card_has_required_styles():
    """验证风险卡片包含必要的样式类"""
    html_path = Path(__file__).parent.parent / "templates" / "risk_card.html"
    content = html_path.read_text(encoding="utf-8")

    required_classes = [
        ".card-container",
        ".header",
        ".card-body",
        ".signal-item",
        ".risk-level",
        ".btn-verify",
        ".summary-bar",
        ".empty-state"
    ]

    for cls in required_classes:
        assert cls in content, f"Missing required style class: {cls}"


def test_risk_card_has_responsive_design():
    """验证风险卡片包含响应式设计"""
    html_path = Path(__file__).parent.parent / "templates" / "risk_card.html"
    content = html_path.read_text(encoding="utf-8")

    assert "@media" in content, "Missing responsive media queries"
    assert "max-width: 480px" in content, "Missing mobile breakpoint"


def test_risk_card_risk_levels():
    """验证风险卡片支持所有风险等级"""
    html_path = Path(__file__).parent.parent / "templates" / "risk_card.html"
    content = html_path.read_text(encoding="utf-8")

    risk_levels = ["critical", "high", "medium", "low"]
    for level in risk_levels:
        assert f".risk-level.{level}" in content or f'"{level}"' in content, \
            f"Missing style for risk level: {level}"