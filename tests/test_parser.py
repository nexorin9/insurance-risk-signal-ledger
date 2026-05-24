"""解析模块单元测试：CSV/JSON 解析与字段校验"""
import pytest
import csv
import json
import tempfile
from pathlib import Path

from src.parser import HisOrderParser, InsuranceRuleParser
from src.models import HisOrder, InsuranceRule


class TestHisOrderParser:
    """HIS 医嘱解析器测试"""

    def test_parse_valid_csv(self):
        """测试解析正常 CSV 文件"""
        csv_content = """order_id,patient_id,item_code,charge_code,dept,prescribe_time
ORD001,P123456,JC001,CC001,骨科,2024-05-15 10:30:00
ORD002,P234567,JC002,CC002,内科,2024-05-15 11:00:00"""

        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write(csv_content)
            csv_path = f.name

        try:
            parser = HisOrderParser()
            orders = parser.load(csv_path)

            assert len(orders) == 2
            assert orders[0].order_id == 'ORD001'
            assert orders[0].patient_id == 'P123456'
            assert orders[0].item_code == 'JC001'
            assert orders[0].dept == '骨科'
        finally:
            Path(csv_path).unlink()

    def test_load_from_string(self):
        """测试从字符串加载"""
        csv_content = """order_id,patient_id,item_code,charge_code,dept,prescribe_time
ORD001,P123456,JC001,CC001,骨科,2024-05-15 10:30:00"""

        parser = HisOrderParser()
        orders = parser.load_from_string(csv_content)

        assert len(orders) == 1
        assert orders[0].order_id == 'ORD001'

    def test_parse_with_whitespace(self):
        """测试字段去除空白"""
        csv_content = """order_id,patient_id,item_code,charge_code,dept,prescribe_time
ORD001,  P123456  ,JC001,CC001,骨科,2024-05-15 10:30:00"""

        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write(csv_content)
            csv_path = f.name

        try:
            parser = HisOrderParser()
            orders = parser.load(csv_path)

            assert orders[0].patient_id == 'P123456'
        finally:
            Path(csv_path).unlink()

    def test_get_by_patient(self):
        """测试按患者 ID 筛选"""
        csv_content = """order_id,patient_id,item_code,charge_code,dept,prescribe_time
ORD001,P123456,JC001,CC001,骨科,2024-05-15 10:30:00
ORD002,P123456,JC002,CC002,骨科,2024-05-15 10:35:00
ORD003,P234567,JC001,CC001,内科,2024-05-15 11:00:00"""

        parser = HisOrderParser()
        parser.load_from_string(csv_content)

        patient_orders = parser.get_by_patient('P123456')
        assert len(patient_orders) == 2

    def test_get_by_dept(self):
        """测试按科室筛选"""
        csv_content = """order_id,patient_id,item_code,charge_code,dept,prescribe_time
ORD001,P123456,JC001,CC001,骨科,2024-05-15 10:30:00
ORD002,P234567,JC002,CC002,内科,2024-05-15 11:00:00"""

        parser = HisOrderParser()
        parser.load_from_string(csv_content)

        dept_orders = parser.get_by_dept('骨科')
        assert len(dept_orders) == 1
        assert dept_orders[0].dept == '骨科'


class TestInsuranceRuleParser:
    """医保规则解析器测试"""

    def test_parse_valid_json(self):
        """测试解析正常 JSON 文件"""
        json_content = """{
            "rules": [
                {
                    "rule_id": "RULE001",
                    "condition_set": {
                        "item_codes": ["JC001"],
                        "charge_codes": ["CC001"],
                        "depts": ["骨科"],
                        "time_window": 60,
                        "min_count": 2
                    },
                    "risk_level": "high",
                    "description": "关节腔注射+手术操作不符"
                }
            ]
        }"""

        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
            f.write(json_content)
            json_path = f.name

        try:
            parser = InsuranceRuleParser()
            rules = parser.load(json_path)

            assert len(rules) == 1
            assert rules[0].rule_id == 'RULE001'
            assert rules[0].risk_level == 'high'
            assert rules[0].condition_set.item_codes == ['JC001']
        finally:
            Path(json_path).unlink()

    def test_load_from_string(self):
        """测试从字符串加载"""
        json_content = """{
            "rules": [
                {
                    "rule_id": "RULE001",
                    "condition_set": {
                        "item_codes": ["JC001"]
                    },
                    "risk_level": "medium",
                    "description": "测试规则"
                }
            ]
        }"""

        parser = InsuranceRuleParser()
        rules = parser.load_from_string(json_content)

        assert len(rules) == 1
        assert rules[0].rule_id == 'RULE001'

    def test_parse_list_format(self):
        """测试列表格式 JSON"""
        json_content = """[
            {
                "rule_id": "RULE001",
                "condition_set": {"item_codes": ["JC001"]},
                "risk_level": "low",
                "description": "规则1"
            }
        ]"""

        parser = InsuranceRuleParser()
        rules = parser.load_from_string(json_content)

        assert len(rules) == 1

    def test_get_by_level(self):
        """测试按风险等级筛选"""
        json_content = """{
            "rules": [
                {"rule_id": "R1", "condition_set": {}, "risk_level": "high", "description": "高风险"},
                {"rule_id": "R2", "condition_set": {}, "risk_level": "low", "description": "低风险"}
            ]
        }"""

        parser = InsuranceRuleParser()
        parser.load_from_string(json_content)

        high_rules = parser.get_by_level('high')
        assert len(high_rules) == 1
        assert high_rules[0].rule_id == 'R1'

    def test_get_by_id(self):
        """测试按规则 ID 获取"""
        json_content = """{
            "rules": [
                {"rule_id": "RULE001", "condition_set": {}, "risk_level": "high", "description": "测试"}
            ]
        }"""

        parser = InsuranceRuleParser()
        parser.load_from_string(json_content)

        rule = parser.get_by_id('RULE001')
        assert rule is not None
        assert rule.rule_id == 'RULE001'

        not_found = parser.get_by_id('NOTEXIST')
        assert not_found is None