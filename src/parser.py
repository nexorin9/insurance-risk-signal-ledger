"""数据解析模块：HIS 医嘱 CSV 解析与医保规则 JSON 解析"""
import csv
import json
from pathlib import Path
from typing import Optional, List, Dict, Any, Union
from datetime import datetime

try:
    from .models import HisOrder, InsuranceRule
except ImportError:
    from models import HisOrder, InsuranceRule


class HisOrderParser:
    """HIS 医嘱 CSV 解析器"""

    def __init__(self, csv_path: Optional[str] = None):
        self.csv_path = csv_path
        self._orders: List[HisOrder] = []

    def load(self, csv_path: Optional[str] = None) -> List[HisOrder]:
        """加载 HIS 医嘱 CSV 文件"""
        path = csv_path or self.csv_path
        if not path:
            raise ValueError("CSV 路径未指定")

        file_path = Path(path)
        if not file_path.exists():
            raise FileNotFoundError(f"HIS 医嘱 CSV 文件不存在: {path}")

        orders = []
        with open(file_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                try:
                    order = self._parse_row(row)
                    orders.append(order)
                except Exception as e:
                    # 跳过无效行，记录警告
                    continue
        self._orders = orders
        return orders

    def _parse_row(self, row: Dict[str, str]) -> HisOrder:
        """解析单行 CSV 数据"""
        # 字段映射：CSV 列名 → 模型字段名
        field_mapping = {
            'order_id': 'order_id',
            'patient_id': 'patient_id',
            'item_code': 'item_code',
            'charge_code': 'charge_code',
            'dept': 'dept',
            'prescribe_time': 'prescribe_time',
        }

        parsed = {}
        for csv_col, model_field in field_mapping.items():
            if csv_col in row:
                parsed[model_field] = row[csv_col].strip()

        return HisOrder(**parsed)

    def load_from_string(self, csv_content: str) -> List[HisOrder]:
        """从 CSV 字符串加载（降级路径）"""
        import io
        reader = csv.DictReader(io.StringIO(csv_content))
        orders = []
        for row in reader:
            try:
                order = self._parse_row(row)
                orders.append(order)
            except Exception:
                continue
        self._orders = orders
        return orders

    @property
    def orders(self) -> List[HisOrder]:
        """获取已解析的医嘱列表"""
        return self._orders

    def get_by_patient(self, patient_id: str) -> List[HisOrder]:
        """按患者 ID 筛选医嘱"""
        return [o for o in self._orders if o.patient_id == patient_id]

    def get_by_dept(self, dept: str) -> List[HisOrder]:
        """按科室筛选医嘱"""
        return [o for o in self._orders if o.dept == dept]


class InsuranceRuleParser:
    """医保规则 JSON 解析器"""

    def __init__(self, json_path: Optional[str] = None):
        self.json_path = json_path
        self._rules: List[InsuranceRule] = []

    def load(self, json_path: Optional[str] = None) -> List[InsuranceRule]:
        """加载医保规则 JSON 文件"""
        path = json_path or self.json_path
        if not path:
            raise ValueError("JSON 路径未指定")

        file_path = Path(path)
        if not file_path.exists():
            raise FileNotFoundError(f"医保规则 JSON 文件不存在: {path}")

        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        rules = []
        # 支持单条规则或规则列表
        if isinstance(data, dict) and 'rules' in data:
            rule_list = data['rules']
        elif isinstance(data, list):
            rule_list = data
        else:
            rule_list = [data]

        for item in rule_list:
            try:
                rule = self._parse_rule(item)
                rules.append(rule)
            except Exception as e:
                continue

        self._rules = rules
        return rules

    def _parse_rule(self, item: Dict[str, Any]) -> InsuranceRule:
        """解析单条规则"""
        from .models import InsuranceRuleCondition

        # 处理 condition_set 字段
        condition_data = item.get('condition_set', {})
        condition = InsuranceRuleCondition(
            item_codes=condition_data.get('item_codes'),
            charge_codes=condition_data.get('charge_codes'),
            depts=condition_data.get('depts'),
            time_window=condition_data.get('time_window'),
            min_count=condition_data.get('min_count'),
        )

        return InsuranceRule(
            rule_id=item['rule_id'],
            condition_set=condition,
            risk_level=item['risk_level'],
            description=item['description'],
        )

    def load_from_string(self, json_content: str) -> List[InsuranceRule]:
        """从 JSON 字符串加载（降级路径）"""
        data = json.loads(json_content)
        rules = []

        if isinstance(data, dict) and 'rules' in data:
            rule_list = data['rules']
        elif isinstance(data, list):
            rule_list = data
        else:
            rule_list = [data]

        for item in rule_list:
            try:
                rule = self._parse_rule(item)
                rules.append(rule)
            except Exception:
                continue

        self._rules = rules
        return rules

    @property
    def rules(self) -> List[InsuranceRule]:
        """获取已解析的规则列表"""
        return self._rules

    def get_by_level(self, risk_level: str) -> List[InsuranceRule]:
        """按风险等级筛选规则"""
        return [r for r in self._rules if r.risk_level == risk_level]

    def get_by_id(self, rule_id: str) -> Optional[InsuranceRule]:
        """按规则 ID 获取规则"""
        for rule in self._rules:
            if rule.rule_id == rule_id:
                return rule
        return None