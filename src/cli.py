"""CLI 入口模块：insurance-risk-signal-ledger 命令行工具"""
import sys
from pathlib import Path
from typing import Optional

import click
from rich.console import Console
from rich.table import Table

try:
    from .parser import HisOrderParser, InsuranceRuleParser
    from .risk_engine import RiskDetector
    from .output import RiskSignalWriter
    from .rule_dsl import RuleLoader
except ImportError:
    from parser import HisOrderParser, InsuranceRuleParser
    from risk_engine import RiskDetector
    from output import RiskSignalWriter
    from rule_dsl import RuleLoader

console = Console()


@click.command()
@click.option('--orders', required=True, help='HIS 医嘱 CSV 文件路径')
@click.option('--rules', required=True, help='医保规则 JSON 文件路径')
@click.option('--output', default='risk_signals.csv', help='输出 CSV 路径')
@click.option('--format', 'output_format', default='csv', type=click.Choice(['csv', 'json']), help='输出格式')
@click.option('--verbose', is_flag=True, help='显示详细处理过程')
@click.option('--log-file', 'log_file', default=None, help='日志文件路径')
@click.option('--no-color', is_flag=True, help='禁用彩色输出')
def main(
    orders: str,
    rules: str,
    output: str,
    output_format: str,
    verbose: bool,
    log_file: Optional[str],
    no_color: bool
):
    """医疗保险风险信号检测工具

    读取 HIS 医嘱数据和医保规则，检测潜在的外延违规信号。
    """
    if no_color:
        console.color = False

    if verbose:
        console.print(f"[cyan]开始处理...[/cyan]")
        console.print(f"  医嘱文件: {orders}")
        console.print(f"  规则文件: {rules}")
        console.print(f"  输出文件: {output}")

    # 解析 HIS 医嘱
    try:
        order_parser = HisOrderParser()
        order_list = order_parser.load(orders)
        if verbose:
            console.print(f"[green]✓[/green] 成功加载 {len(order_list)} 条医嘱")
    except FileNotFoundError as e:
        console.print(f"[red]✗[/red] 文件不存在: {e}")
        sys.exit(1)
    except Exception as e:
        console.print(f"[red]✗[/red] 解析医嘱文件失败: {e}")
        sys.exit(1)

    # 解析医保规则
    try:
        rule_parser = InsuranceRuleParser()
        rule_list = rule_parser.load(rules)
        if verbose:
            console.print(f"[green]✓[/green] 成功加载 {len(rule_list)} 条规则")
    except FileNotFoundError as e:
        console.print(f"[red]✗[/red] 文件不存在: {e}")
        sys.exit(1)
    except Exception as e:
        console.print(f"[red]✗[/red] 解析规则文件失败: {e}")
        sys.exit(1)

    # 检测风险信号
    try:
        detector = RiskDetector()
        signals = detector.detect_batch(order_list, rule_list)
        if verbose:
            console.print(f"[green]✓[/green] 检测到 {len(signals)} 个风险信号")
    except Exception as e:
        console.print(f"[red]✗[/red] 风险检测失败: {e}")
        sys.exit(1)

    # 输出风险信号
    try:
        writer = RiskSignalWriter()
        if output_format == 'csv':
            writer.write_csv(signals, output)
        else:
            writer.write_json(signals, output)
        if verbose:
            console.print(f"[green]✓[/green] 结果已输出到 {output}")
    except Exception as e:
        console.print(f"[red]✗[/red] 输出失败: {e}")
        sys.exit(1)

    # 显示风险信号列表
    if signals:
        table = Table(title="风险信号列表")
        table.add_column("医嘱ID", style="cyan")
        table.add_column("风险类型", style="yellow")
        table.add_column("风险等级", style="red")
        table.add_column("建议", max_width=40)

        for signal in signals:
            level_color = {
                'low': 'green',
                'medium': 'yellow',
                'high': 'red',
                'critical': 'bold red'
            }.get(signal.risk_level, 'white')
            table.add_row(
                signal.order_id,
                signal.risk_type,
                f"[{level_color}]{signal.risk_level}[/{level_color}]",
                signal.suggestion
            )
        console.print(table)

        # 显示汇总统计
        summary = RiskSignalWriter.summary_report(signals)
        console.print(f"\n[bold]汇总统计[/bold]")
        console.print(f"  总数: {summary['total_count']}")
        for level, count in summary['by_level'].items():
            console.print(f"  {level}: {count}")
        console.print(f"  高风险: {summary['high_risk_count']}")
    else:
        console.print("[green]未检测到风险信号[/green]")

    console.print(f"\n[bold green]处理完成![/bold green]")


if __name__ == '__main__':
    main()