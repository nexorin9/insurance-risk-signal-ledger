"""数据校验模块：验证输入数据完整性"""
from typing import List, Optional, Tuple
from datetime import datetime

try:
    from .models import HisOrder, InsuranceRule
except ImportError:
    from models import HisOrder, InsuranceRule


class ValidationError(Exception):
    """校验错误异常"""
    def __init__(self, message: str, field: Optional[str] = None):
        self.message = message
        self.field = field
        super().__init__(self.message)


class HisOrderValidator:
    """医嘱数据校验器"""

    # 科室白名单（可选）
    VALID_DEPTS = None  # None 表示不限制

    # 允许的 item_code 前缀
    VALID_ITEM_PREFIXES = None  # None 表示不限制

    @classmethod
    def validate(cls, order: HisOrder) -> List[ValidationError]:
        """校验单条医嘱

        Args:
            order: 医嘱数据模型

        Returns:
            错误列表（为空表示校验通过）
        """
        errors = []

        # 校验 order_id
        if not order.order_id:
            errors.append(ValidationError("order_id 不能为空", "order_id"))
        elif len(order.order_id) > 50:
            errors.append(ValidationError("order_id 长度不能超过 50", "order_id"))

        # 校验 patient_id 格式（P开头 + 数字）
        if order.patient_id:
            if not order.patient_id.startswith('P'):
                errors.append(ValidationError("patient_id 必须以 P 开头", "patient_id"))
            # 检查是否为数宇格式（允许 P + 数字或 P + 字母数字混合）
            rest = order.patient_id[1:]
            if rest and not rest.replace('X', '0').replace('x', '0').isalnum():
                # 允许的格式：P123456 或 PXXXXXX（脱敏格式）
                pass

        # 校验科室
        if cls.VALID_DEPTS and order.dept not in cls.VALID_DEPTS:
            errors.append(ValidationError(f"科室 {order.dept} 不在白名单中", "dept"))

        # 校验时间格式
        if order.prescribe_time:
            try:
                datetime.strptime(order.prescribe_time, "%Y-%m-%d %H:%M:%S")
            except ValueError:
                try:
                    datetime.strptime(order.prescribe_time, "%Y-%m-%d")
                except ValueError:
                    errors.append(ValidationError(
                        f"时间格式不正确: {order.prescribe_time}，期望格式：YYYY-MM-DD HH:MM:SS",
                        "prescribe_time"
                    ))

        return errors

    @classmethod
    def validate_batch(cls, orders: List[HisOrder]) -> Tuple[List[HisOrder], List[Tuple[HisOrder, List[ValidationError]]]]:
        """批量校验医嘱

        Args:
            orders: 医嘱列表

        Returns:
            (有效医嘱列表, 无效医嘱及错误列表)
        """
        valid_orders = []
        invalid_orders = []

        for order in orders:
            errors = cls.validate(order)
            if errors:
                invalid_orders.append((order, errors))
            else:
                valid_orders.append(order)

        return valid_orders, invalid_orders


class InsuranceRuleValidator:
    """医保规则校验器"""

    VALID_RISK_LEVELS = ["low", "medium", "high", "critical"]

    @classmethod
    def validate(cls, rule: InsuranceRule) -> List[ValidationError]:
        """校验单条规则

        Args:
            rule: 规则数据模型

        Returns:
            错误列表（为空表示校验通过）
        """
        errors = []

        # 校验 rule_id
        if not rule.rule_id:
            errors.append(ValidationError("rule_id 不能为空", "rule_id"))
        elif len(rule.rule_id) > 50:
            errors.append(ValidationError("rule_id 长度不能超过 50", "rule_id"))

        # 校验 risk_level
        if rule.risk_level.lower() not in cls.VALID_RISK_LEVELS:
            errors.append(ValidationError(
                f"risk_level 必须为 {cls.VALID_RISK_LEVELS} 之一",
                "risk_level"
            ))

        # 校验 condition_set 非空
        if not rule.condition_set:
            errors.append(ValidationError("condition_set 不能为空", "condition_set"))

        # 校验描述
        if not rule.description:
            errors.append(ValidationError("description 不能为空", "description"))

        return errors

    @classmethod
    def validate_batch(cls, rules: List[InsuranceRule]) -> Tuple[List[InsuranceRule], List[Tuple[InsuranceRule, List[ValidationError]]]]:
        """批量校验规则

        Args:
            rules: 规则列表

        Returns:
            (有效规则列表, 无效规则及错误列表)
        """
        valid_rules = []
        invalid_rules = []

        for rule in rules:
            errors = cls.validate(rule)
            if errors:
                invalid_rules.append((rule, errors))
            else:
                valid_rules.append(rule)

        return valid_rules, invalid_rules


def validate_data_contract(
    orders: List[HisOrder],
    rules: List[InsuranceRule]
) -> Tuple[bool, List[str]]:
    """数据契约校验

    验证医嘱和规则数据的完整性和一致性

    Args:
        orders: 医嘱列表
        rules: 规则列表

    Returns:
        (是否通过校验, 错误信息列表)
    """
    errors = []

    # 校验医嘱列表
    if not orders:
        errors.append("医嘱列表为空")
    else:
        # 检查是否所有医嘱都有 order_id
        orders_without_id = [o for o in orders if not o.order_id]
        if orders_without_id:
            errors.append(f"{len(orders_without_id)} 条医嘱缺少 order_id")

    # 校验规则列表
    if not rules:
        errors.append("规则列表为空")
    else:
        # 检查规则是否都有 condition_set
        rules_without_condition = [r for r in rules if not r.condition_set]
        if rules_without_condition:
            errors.append(f"{len(rules_without_condition)} 条规则缺少 condition_set")

    return len(errors) == 0, errors