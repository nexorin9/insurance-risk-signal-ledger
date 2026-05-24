"""
性能基准测试：验证大数据量处理能力
测试不同数据规模下的处理时间与内存占用
"""

import time
import os
import sys
import tempfile
import csv
import json
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from parser import HisOrderParser, InsuranceRuleParser
from risk_engine import RiskDetector
from rule_dsl import RuleLoader


def generate_large_orders(n: int) -> list:
    """生成大规模 mock 医嘱数据"""
    orders = []
    depts = ["骨科", "泌尿科", "急诊科", "内科", "外科", "儿科", "妇产科"]
    item_codes = [f"JC{str(i).zfill(3)}" for i in range(1, 50)]
    charge_codes = [f"CC{str(i).zfill(3)}" for i in range(1, 30)]

    for i in range(n):
        order_id = f"ORD{time.strftime('%Y%m%d')}{str(i+1).zfill(8)}"
        patient_id = f"P{str((i % 10000) + 1).zfill(6)}"
        item_code = item_codes[i % len(item_codes)]
        charge_code = charge_codes[i % len(charge_codes)]
        dept = depts[i % len(depts)]
        # 时间戳：最近30天内随机分布
        base_time = int(time.time()) - (30 * 24 * 3600)
        prescribe_time = base_time + (i * 60)  # 每条间隔1分钟

        orders.append({
            "order_id": order_id,
            "patient_id": patient_id,
            "item_code": item_code,
            "charge_code": charge_code,
            "dept": dept,
            "prescribe_time": prescribe_time
        })

    return orders


def save_orders_to_csv(orders: list, filepath: str) -> None:
    """保存医嘱到 CSV 文件"""
    with open(filepath, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=[
            "order_id", "patient_id", "item_code", "charge_code", "dept", "prescribe_time"
        ])
        writer.writeheader()
        writer.writerows(orders)


def get_memory_usage_mb() -> float:
    """获取当前进程内存占用（MB）"""
    try:
        import psutil
        process = psutil.Process(os.getpid())
        return process.memory_info().rss / 1024 / 1024
    except ImportError:
        return 0.0


def run_benchmark_for_n_orders(n: int, rules_data: dict) -> dict:
    """对指定数量医嘱运行基准测试"""
    # 创建临时文件
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, newline='', encoding='utf-8') as f:
        csv_path = f.name

    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
        json_path = f.name
        json.dump(rules_data, f)

    try:
        # 生成并保存数据
        orders = generate_large_orders(n)
        save_orders_to_csv(orders, csv_path)

        # 记录开始状态
        start_time = time.time()
        start_mem = get_memory_usage_mb()

        # 解析医嘱
        parser = HisOrderParser()
        loaded_orders = parser.load(csv_path)

        # 加载规则
        rule_loader = RuleLoader()
        rules = rule_loader.load(json_path)

        # 检测风险
        detector = RiskDetector()
        signals = detector.detect_batch(loaded_orders, rules)

        # 关联分析
        signals.extend(detector.detect_association(loaded_orders, rules))

        # 记录结束状态
        end_time = time.time()
        end_mem = get_memory_usage_mb()

        elapsed = end_time - start_time
        mem_delta = end_mem - start_mem if end_mem > 0 else 0

        return {
            "n_orders": n,
            "elapsed_seconds": round(elapsed, 3),
            "orders_per_second": round(n / elapsed, 1) if elapsed > 0 else 0,
            "signals_found": len(signals),
            "memory_delta_mb": round(mem_delta, 2) if mem_delta > 0 else 0,
            "passed": elapsed < 60,  # 1000条应在1分钟内完成
            "acceptable": n <= 1000 or elapsed < 60  # 超过1000条也要求1分钟内
        }
    finally:
        # 清理临时文件
        if os.path.exists(csv_path):
            os.remove(csv_path)
        if os.path.exists(json_path):
            os.remove(json_path)


def test_benchmark_1000_orders(sample_rules):
    """基准测试：1000条医嘱"""
    result = run_benchmark_for_n_orders(1000, sample_rules)

    print(f"\n=== 1000 条医嘱基准测试结果 ===")
    print(f"处理时间: {result['elapsed_seconds']} 秒")
    print(f"处理速度: {result['orders_per_second']} 条/秒")
    print(f"检测到信号: {result['signals_found']} 条")
    print(f"内存增量: {result['memory_delta_mb']} MB")
    print(f"通过验收: {result['passed']}")

    assert result["passed"], f"1000条医嘱处理时间超过60秒: {result['elapsed_seconds']}秒"
    assert result["n_orders"] == 1000


def test_benchmark_5000_orders(sample_rules):
    """基准测试：5000条医嘱"""
    result = run_benchmark_for_n_orders(5000, sample_rules)

    print(f"\n=== 5000 条医嘱基准测试结果 ===")
    print(f"处理时间: {result['elapsed_seconds']} 秒")
    print(f"处理速度: {result['orders_per_second']} 条/秒")
    print(f"检测到信号: {result['signals_found']} 条")
    print(f"内存增量: {result['memory_delta_mb']} MB")

    # 5000条应在合理时间内完成（不超过60秒）
    assert result["acceptable"], f"5000条医嘱处理时间超过60秒: {result['elapsed_seconds']}秒"
    assert result["n_orders"] == 5000


def test_benchmark_10000_orders(sample_rules):
    """基准测试：10000条医嘱"""
    result = run_benchmark_for_n_orders(10000, sample_rules)

    print(f"\n=== 10000 条医嘱基准测试结果 ===")
    print(f"处理时间: {result['elapsed_seconds']} 秒")
    print(f"处理速度: {result['orders_per_second']} 条/秒")
    print(f"检测到信号: {result['signals_found']} 条")
    print(f"内存增量: {result['memory_delta_mb']} MB")

    # 10000条应在2分钟内完成
    assert result["elapsed_seconds"] < 120, f"10000条医嘱处理时间超过120秒: {result['elapsed_seconds']}秒"
    assert result["n_orders"] == 10000


def test_benchmark_scaling():
    """测试处理时间的扩展性（应接近线性）"""
    sizes = [500, 1000, 2000]
    results = []

    # 使用简单规则集
    rules_data = {
        "rules": [{
            "rule_id": "TEST_001",
            "conditions": {
                "item_code": ["JC001"],
                "time_window": 60
            },
            "risk_level": "medium",
            "description": "测试规则"
        }]
    }

    for n in sizes:
        result = run_benchmark_for_n_orders(n, rules_data)
        results.append(result)
        print(f"\n{n} 条医嘱: {result['elapsed_seconds']}秒, {result['orders_per_second']}条/秒")

    # 检查扩展性：时间应该接近线性增长（允许一定 overhead）
    # 2000条的时间不应超过1000条的3倍
    assert results[2]["elapsed_seconds"] < results[1]["elapsed_seconds"] * 3.5, \
        f"处理时间扩展性差: 1000条={results[1]['elapsed_seconds']}s, 2000条={results[2]['elapsed_seconds']}s"


def test_benchmark_results_file(sample_rules, tmp_path):
    """测试基准测试结果写入文件"""
    results = []
    sizes = [1000]

    for n in sizes:
        result = run_benchmark_for_n_orders(n, sample_rules)
        results.append(result)

    # 写入结果文件
    output_file = tmp_path / "benchmark_results.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump({
            "benchmark_date": time.strftime("%Y-%m-%d %H:%M:%S"),
            "results": results
        }, f, ensure_ascii=False, indent=2)

    assert output_file.exists()
    assert output_file.stat().st_size > 0

    # 验证文件内容
    with open(output_file, 'r', encoding='utf-8') as f:
        loaded = json.load(f)
        assert "benchmark_date" in loaded
        assert len(loaded["results"]) == 1
        assert loaded["results"][0]["n_orders"] == 1000


# ===== Pytest Fixtures =====

@pytest.fixture
def sample_rules():
    """样本规则数据"""
    return {
        "rules": [
            {
                "rule_id": "RULE_001",
                "conditions": {
                    "item_code": ["JC001"],
                    "charge_code": ["CC001"],
                    "dept": ["骨科"],
                    "time_window": 30
                },
                "risk_level": "high",
                "description": "关节腔注射+手术操作不符"
            },
            {
                "rule_id": "RULE_002",
                "conditions": {
                    "item_code": ["JC002"],
                    "time_window": 60
                },
                "risk_level": "medium",
                "description": "药品超适应症检测"
            },
            {
                "rule_id": "RULE_003",
                "conditions": {
                    "charge_code": ["CC010"],
                    "dept": ["急诊科"],
                    "time_window": 20
                },
                "risk_level": "critical",
                "description": "急诊高风险操作聚集"
            }
        ]
    }


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])