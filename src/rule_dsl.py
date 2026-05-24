"""规则 DSL 定义与加载器：JSON DSL 规则加载、多条件组合判断、规则冲突检测"""
import json
from pathlib import Path
from typing import Optional, List, Dict, Any, Set, Tuple
from dataclasses import dataclass, field

try:
    from .models import InsuranceRule, InsuranceRuleCondition
except ImportError:
    from models import InsuranceRule, InsuranceRuleCondition


@dataclass
class RuleConflict:
    """规则冲突信息"""
    rule_id_1: str
    rule_id_2: str
    conflict_type: str  # 'duplicate_id' | 'contradictory_condition'
    description: str


@dataclass
class RuleValidationError:
    """规则校验错误"""
    rule_id: str
    field: str
    message: str


class RuleLoader:
    """规则加载器：从 JSON 文件加载规则，支持校验与冲突检测"""

    def __init__(self, json_path: Optional[str] = None):
        self.json_path = json_path
        self._rules: List[InsuranceRule] = []
        self._conflicts: List[RuleConflict] = []
        self._validation_errors: List[RuleValidationError] = []

    def load(self, json_path: Optional[str] = None) -> List[InsuranceRule]:
        """从 JSON 文件加载规则"""
        path = json_path or self.json_path
        if not path:
            raise ValueError("JSON 路径未指定")

        file_path = Path(path)
        if not file_path.exists():
            raise FileNotFoundError(f"医保规则 JSON 文件不存在: {path}")

        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        rules = []
        if isinstance(data, dict) and 'rules' in data:
            rule_list = data['rules']
        elif isinstance(data, list):
            rule_list = data
        else:
            rule_list = [data]

        for item in rule_list:
            try:
                from .parser import InsuranceRuleParser
                parser = InsuranceRuleParser()
                rule = parser._parse_rule(item)
                rules.append(rule)
            except Exception as e:
                continue

        self._rules = rules
        return rules

    def load_from_string(self, json_content: str) -> List[InsuranceRule]:
        """从 JSON 字符串加载规则（降级路径）"""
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
                from .parser import InsuranceRuleParser
                parser = InsuranceRuleParser()
                rule = parser._parse_rule(item)
                rules.append(rule)
            except Exception:
                continue

        self._rules = rules
        return rules

    def validate(self) -> List[RuleValidationError]:
        """校验规则完整性：检查必要字段是否完整"""
        self._validation_errors = []

        for rule in self._rules:
            # 检查 rule_id
            if not rule.rule_id:
                self._validation_errors.append(RuleValidationError(
                    rule_id=getattr(rule, 'rule_id', 'unknown'),
                    field='rule_id',
                    message='rule_id 不能为空'
                ))

            # 检查 condition_set
            if not rule.condition_set:
                self._validation_errors.append(RuleValidationError(
                    rule_id=rule.rule_id,
                    field='condition_set',
                    message='condition_set 不能为空'
                ))
                continue

            cs = rule.condition_set
            # 至少需要一个条件
            has_condition = (
                (cs.item_codes and len(cs.item_codes) > 0) or
                (cs.charge_codes and len(cs.charge_codes) > 0) or
                (cs.depts and len(cs.depts) > 0) or
                cs.time_window is not None or
                cs.min_count is not None
            )
            if not has_condition:
                self._validation_errors.append(RuleValidationError(
                    rule_id=rule.rule_id,
                    field='condition_set',
                    message='condition_set 至少需要一个条件'
                ))

            # 检查 risk_level
            if not rule.risk_level:
                self._validation_errors.append(RuleValidationError(
                    rule_id=rule.rule_id,
                    field='risk_level',
                    message='risk_level 不能为空'
                ))

        return self._validation_errors

    def detect_conflicts(self) -> List[RuleConflict]:
        """检测规则冲突：重复规则 ID、矛盾条件"""
        self._conflicts = []

        # 检测重复 rule_id
        seen_ids: Set[str] = set()
        id_counts: Dict[str, int] = {}
        for rule in self._rules:
            rid = rule.rule_id
            id_counts[rid] = id_counts.get(rid, 0) + 1
            if rid in seen_ids:
                self._conflicts.append(RuleConflict(
                    rule_id_1=rid,
                    rule_id_2=rid,
                    conflict_type='duplicate_id',
                    description=f'规则 ID {rid} 重复出现'
                ))
            seen_ids.add(rid)

        # 检测矛盾条件（同 ID 重复不算矛盾，单独处理）
        for i, rule1 in enumerate(self._rules):
            for rule2 in self._rules[i+1:]:
                if rule1.rule_id == rule2.rule_id:
                    continue

                # 检测矛盾条件：相同 ID 类别 + 完全相同的条件集 + 不同风险等级
                conflict = self._check_contradictory(rule1, rule2)
                if conflict:
                    self._conflicts.append(conflict)

        return self._conflicts

    def _check_contradictory(self, rule1: InsuranceRule, rule2: InsuranceRule) -> Optional[RuleConflict]:
        """检查两条规则是否矛盾"""
        cs1 = rule1.condition_set
        cs2 = rule2.condition_set

        # 提取关键条件
        key1 = self._condition_key(cs1)
        key2 = self._condition_key(cs2)

        if key1 == key2 and rule1.risk_level != rule2.risk_level:
            return RuleConflict(
                rule_id_1=rule1.rule_id,
                rule_id_2=rule2.rule_id,
                conflict_type='contradictory_condition',
                description=f'规则 {rule1.rule_id} 与 {rule2.rule_id} 条件相同但风险等级不同'
            )
        return None

    def _condition_key(self, cond: InsuranceRuleCondition) -> str:
        """生成条件唯一键"""
        parts = []
        if cond.item_codes:
            parts.append('|'.join(sorted(cond.item_codes)))
        if cond.charge_codes:
            parts.append('|'.join(sorted(cond.charge_codes)))
        if cond.depts:
            parts.append('|'.join(sorted(cond.depts)))
        if cond.time_window is not None:
            parts.append(f'tw:{cond.time_window}')
        if cond.min_count is not None:
            parts.append(f'mc:{cond.min_count}')
        return ';'.join(parts)

    @property
    def rules(self) -> List[InsuranceRule]:
        """获取已加载的规则列表"""
        return self._rules

    @property
    def conflicts(self) -> List[RuleConflict]:
        """获取检测到的冲突列表"""
        return self._conflicts

    @property
    def validation_errors(self) -> List[RuleValidationError]:
        """获取校验错误列表"""
        return self._validation_errors

    def has_errors(self) -> bool:
        """是否存在校验错误或冲突"""
        return len(self._validation_errors) > 0 or len(self._conflicts) > 0