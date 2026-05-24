"""规则 DSL 模块测试：加载、校验、冲突检测"""
import pytest
import json
import tempfile
from pathlib import Path
from src.rule_dsl import RuleLoader, RuleConflict, RuleValidationError
from src.models import InsuranceRule, InsuranceRuleCondition


class TestRuleLoader:
    """RuleLoader 测试类"""

    def _create_temp_json(self, data) -> str:
        """创建临时 JSON 文件"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
            json.dump(data, f)
            return f.name

    def test_load_rules_normal(self):
        """测试正常加载规则"""
        rules_data = {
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
                },
                {
                    "rule_id": "RULE002",
                    "condition_set": {
                        "item_codes": ["JC002"],
                        "depts": ["内科"]
                    },
                    "risk_level": "medium",
                    "description": "药品超适应症"
                }
            ]
        }
        path = self._create_temp_json(rules_data)
        try:
            loader = RuleLoader()
            rules = loader.load(path)
            assert len(rules) == 2
            assert rules[0].rule_id == "RULE001"
            assert rules[1].rule_id == "RULE002"
            assert rules[0].risk_level == "high"
            assert rules[1].risk_level == "medium"
        finally:
            Path(path).unlink(missing_ok=True)

    def test_load_rules_empty_list(self):
        """测试加载空规则列表"""
        path = self._create_temp_json([])
        try:
            loader = RuleLoader()
            rules = loader.load(path)
            assert len(rules) == 0
        finally:
            Path(path).unlink(missing_ok=True)

    def test_load_rules_file_not_found(self):
        """测试文件不存在"""
        loader = RuleLoader()
        with pytest.raises(FileNotFoundError):
            loader.load("/nonexistent/path/rules.json")

    def test_load_from_string(self):
        """测试从字符串加载"""
        rules_json = '{"rules":[{"rule_id":"RULE001","condition_set":{"item_codes":["JC001"]},"risk_level":"high","description":"test"}]}'
        loader = RuleLoader()
        rules = loader.load_from_string(rules_json)
        assert len(rules) == 1
        assert rules[0].rule_id == "RULE001"


class TestRuleValidation:
    """规则校验测试类"""

    def test_validate_complete_rule(self):
        """测试完整规则校验"""
        rules_data = {
            "rules": [
                {
                    "rule_id": "RULE001",
                    "condition_set": {
                        "item_codes": ["JC001"],
                        "charge_codes": ["CC001"]
                    },
                    "risk_level": "high",
                    "description": "完整规则"
                }
            ]
        }
        path = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8')
        json.dump(rules_data, path.file)
        path.close()
        try:
            loader = RuleLoader()
            loader.load(path.name)
            errors = loader.validate()
            assert len(errors) == 0
        finally:
            Path(path.name).unlink(missing_ok=True)

    def test_validate_missing_rule_id(self):
        """测试缺少 rule_id 的校验：规则在加载阶段会被跳过（无法解析）"""
        rules_data = {
            "rules": [
                {
                    "condition_set": {"item_codes": ["JC001"]},
                    "risk_level": "high",
                    "description": "缺少 rule_id"
                }
            ]
        }
        path = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8')
        json.dump(rules_data, path.file)
        path.close()
        try:
            loader = RuleLoader()
            loaded_rules = loader.load(path.name)
            # 缺少 rule_id 的规则在加载阶段会被跳过（无法解析）
            assert len(loaded_rules) == 0
        finally:
            Path(path.name).unlink(missing_ok=True)

    def test_validate_empty_condition_set(self):
        """测试空 condition_set 的校验"""
        rules_data = {
            "rules": [
                {
                    "rule_id": "RULE001",
                    "condition_set": {},
                    "risk_level": "high",
                    "description": "空条件集"
                }
            ]
        }
        path = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8')
        json.dump(rules_data, path.file)
        path.close()
        try:
            loader = RuleLoader()
            loader.load(path.name)
            errors = loader.validate()
            assert len(errors) > 0
            assert any('condition_set' in e.message.lower() or e.field == 'condition_set' for e in errors)
        finally:
            Path(path.name).unlink(missing_ok=True)


class TestConflictDetection:
    """规则冲突检测测试类"""

    def test_detect_duplicate_rule_id(self):
        """测试重复 rule_id 检测"""
        rules_data = {
            "rules": [
                {"rule_id": "RULE001", "condition_set": {"item_codes": ["JC001"]}, "risk_level": "high", "description": "规则1"},
                {"rule_id": "RULE001", "condition_set": {"item_codes": ["JC002"]}, "risk_level": "medium", "description": "规则2"}
            ]
        }
        path = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8')
        json.dump(rules_data, path.file)
        path.close()
        try:
            loader = RuleLoader()
            loader.load(path.name)
            conflicts = loader.detect_conflicts()
            assert len(conflicts) > 0
            assert any(c.conflict_type == 'duplicate_id' for c in conflicts)
        finally:
            Path(path.name).unlink(missing_ok=True)

    def test_detect_contradictory_conditions(self):
        """测试矛盾条件检测"""
        rules_data = {
            "rules": [
                {
                    "rule_id": "RULE001",
                    "condition_set": {"item_codes": ["JC001"], "depts": ["骨科"]},
                    "risk_level": "high",
                    "description": "规则1"
                },
                {
                    "rule_id": "RULE002",
                    "condition_set": {"item_codes": ["JC001"], "depts": ["骨科"]},
                    "risk_level": "low",  # 矛盾：相同条件但不同风险等级
                    "description": "规则2"
                }
            ]
        }
        path = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8')
        json.dump(rules_data, path.file)
        path.close()
        try:
            loader = RuleLoader()
            loader.load(path.name)
            conflicts = loader.detect_conflicts()
            assert len(conflicts) > 0
            assert any(c.conflict_type == 'contradictory_condition' for c in conflicts)
        finally:
            Path(path.name).unlink(missing_ok=True)

    def test_no_conflicts(self):
        """测试无冲突情况"""
        rules_data = {
            "rules": [
                {"rule_id": "RULE001", "condition_set": {"item_codes": ["JC001"]}, "risk_level": "high", "description": "规则1"},
                {"rule_id": "RULE002", "condition_set": {"item_codes": ["JC002"]}, "risk_level": "medium", "description": "规则2"}
            ]
        }
        path = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8')
        json.dump(rules_data, path.file)
        path.close()
        try:
            loader = RuleLoader()
            loader.load(path.name)
            conflicts = loader.detect_conflicts()
            # 不应有冲突
            duplicate_conflicts = [c for c in conflicts if c.conflict_type == 'duplicate_id']
            assert len(duplicate_conflicts) == 0
        finally:
            Path(path.name).unlink(missing_ok=True)

    def test_has_errors(self):
        """测试 has_errors 方法"""
        rules_data = {
            "rules": [
                {"rule_id": "RULE001", "condition_set": {"item_codes": ["JC001"]}, "risk_level": "high", "description": "规则1"}
            ]
        }
        path = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8')
        json.dump(rules_data, path.file)
        path.close()
        try:
            loader = RuleLoader()
            loader.load(path.name)
            loader.validate()
            loader.detect_conflicts()
            assert loader.has_errors() == False
        finally:
            Path(path.name).unlink(missing_ok=True)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])