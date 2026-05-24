"""HTML 报告生成器：生成 HTML 格式的风险报告"""
import json
from typing import List, Optional
from pathlib import Path
from datetime import datetime

try:
    from .models import RiskSignal
    from .classifier import RiskClassifier
except ImportError:
    from models import RiskSignal
    from classifier import RiskClassifier


class HtmlReportGenerator:
    """HTML 报告生成器"""

    def __init__(self, signals: List[RiskSignal], title: str = "风险信号检测报告"):
        """初始化生成器

        Args:
            signals: 风险信号列表
            title: 报告标题
        """
        self.signals = signals
        self.title = title
        self.classifier = RiskClassifier(signals)

    def generate(self, output_path: str) -> None:
        """生成 HTML 报告

        Args:
            output_path: 输出文件路径
        """
        html_content = self._build_html()
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)

    def _build_html(self) -> str:
        """构建 HTML 内容"""
        summary = self.classifier.get_summary()
        level_dist = self.classifier.get_top_levels()

        html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{self.title}</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif; background: #f5f7fa; padding: 20px; }}
        .container {{ max-width: 1200px; margin: 0 auto; }}
        .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 30px; border-radius: 10px; margin-bottom: 20px; }}
        .header h1 {{ margin-bottom: 10px; }}
        .header .subtitle {{ opacity: 0.9; font-size: 14px; }}
        .cards {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 20px; margin-bottom: 20px; }}
        .card {{ background: white; padding: 20px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
        .card-title {{ color: #666; font-size: 14px; margin-bottom: 10px; }}
        .card-value {{ font-size: 32px; font-weight: bold; color: #333; }}
        .card-value.high {{ color: #e74c3c; }}
        .card-value.medium {{ color: #f39c12; }}
        .card-value.low {{ color: #27ae60; }}
        .card-value.critical {{ color: #8e44ad; }}
        .level-chart {{ display: flex; gap: 10px; height: 30px; margin-top: 10px; border-radius: 5px; overflow: hidden; }}
        .level-segment {{ height: 100%; transition: width 0.3s; }}
        .level-low {{ background: #27ae60; }}
        .level-medium {{ background: #f39c12; }}
        .level-high {{ background: #e74c3c; }}
        .level-critical {{ background: #8e44ad; }}
        .section {{ background: white; padding: 20px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); margin-bottom: 20px; }}
        .section-title {{ font-size: 18px; font-weight: bold; color: #333; margin-bottom: 15px; border-left: 4px solid #667eea; padding-left: 10px; }}
        table {{ width: 100%; border-collapse: collapse; }}
        th, td {{ text-align: left; padding: 12px; border-bottom: 1px solid #eee; }}
        th {{ background: #f8f9fa; color: #666; font-weight: 600; }}
        tr:hover {{ background: #f8f9fa; }}
        .risk-badge {{ display: inline-block; padding: 4px 12px; border-radius: 20px; font-size: 12px; font-weight: bold; }}
        .risk-low {{ background: #d4edda; color: #155724; }}
        .risk-medium {{ background: #fff3cd; color: #856404; }}
        .risk-high {{ background: #f8d7da; color: #721c24; }}
        .risk-critical {{ background: #d6d8db; color: #1b1e21; }}
        .empty {{ text-align: center; padding: 40px; color: #999; }}
        @media (max-width: 768px) {{ table {{ font-size: 14px; }} .cards {{ grid-template-columns: 1fr; }} }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>{self.title}</h1>
            <div class="subtitle">生成时间：{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</div>
        </div>

        <div class="cards">
            <div class="card">
                <div class="card-title">风险信号总数</div>
                <div class="card-value">{summary['total_count']}</div>
            </div>
            <div class="card">
                <div class="card-title">高风险信号</div>
                <div class="card-value high">{summary['high_risk_count']}</div>
            </div>
            <div class="card">
                <div class="card-title">外延违规</div>
                <div class="card-value">{summary['by_type'].get('外延违规', 0)}</div>
            </div>
            <div class="card">
                <div class="card-title">时间聚集</div>
                <div class="card-value">{summary['by_type'].get('时间聚集', 0)}</div>
            </div>
        </div>

        <div class="section">
            <div class="section-title">风险等级分布</div>
            <div class="level-chart">
"""

        # 添加等级分布条
        total = summary['total_count'] or 1
        for level, count in level_dist:
            pct = (count / total) * 100
            html += f'                <div class="level-segment level-{level}" style="width: {pct:.1f}%;" title="{level}: {count}"></div>\n'

        html += """            </div>
        </div>

        <div class="section">
            <div class="section-title">风险信号详情</div>
"""

        if self.signals:
            html += """            <table>
                <thead>
                    <tr>
                        <th>医嘱ID</th>
                        <th>风险类型</th>
                        <th>风险等级</th>
                        <th>检测时间</th>
                        <th>建议</th>
                    </tr>
                </thead>
                <tbody>
"""
            for signal in self.signals:
                badge_class = f"risk-{signal.risk_level}"
                html += f"""                    <tr>
                        <td>{signal.order_id}</td>
                        <td>{signal.risk_type}</td>
                        <td><span class="risk-badge {badge_class}">{signal.risk_level.upper()}</span></td>
                        <td>{signal.detected_at}</td>
                        <td>{signal.suggestion}</td>
                    </tr>
"""
            html += """                </tbody>
            </table>
"""
        else:
            html += """            <div class="empty">未检测到风险信号</div>
"""

        html += """        </div>
    </div>
</body>
</html>"""

        return html

    def generate_inline(self) -> str:
        """生成内联 HTML（不依赖外部文件）

        Returns:
            HTML 字符串
        """
        return self._build_html()