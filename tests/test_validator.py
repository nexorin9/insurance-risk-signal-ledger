"""数据校验模块测试"""
import pytest
from datetime import datetime

from src.validator import (
    HisOrderValidator,
    InsuranceRuleValidator,
    ValidationError,
    validate_data_contract
)
from src.models import HisOrder, InsuranceRule, InsuranceRuleCondition


class TestHisOrderValidator:
    """HisOrderValidator 测试类"""

    def test_validate_valid_order(self):
        """测试校验有效医嘱"""
        order = HisOrder(
            order_id="ORD001",
            patient_id="P123456",
            item_code="JC001",
            charge_code="CC001",
            dept="骨科",
            prescribe_time="2024-05-15 08:30:00"
        )
        errors = HisOrderValidator.validate(order)
        assert len(errors) == 0

    def test_validate_missing_order_id(self):
        """测试缺少 order_id"""
        order = HisOrder(
            order_id="",
            patient_id="P123456",
            item_code="JC001",
            charge_code="CC001",
            dept="骨科",
            prescribe_time="2024-05-15 08:30:00"
        )
        errors = HisOrderValidator.validate(order)
        assert len(errors) > 0
        assert any(e.field == "order_id" for e in errors)

    def test_validate_invalid_time_format(self):
        """测试时间格式错误（被模型层拦截）"""
        # pydantic 模型会在构造时校验时间格式
        # 这里测试的是解析阶段的异常处理
        with pytest.raises(Exception):  # pydantic ValidationError
            HisOrder(
                order_id="ORD001",
                patient_id="P123456",
                item_code="JC001",
                charge_code="CC001",
                dept="骨科",
                prescribe_time="2024/05/15 08:30:00"  # 错误的分隔符
            )

    def test_validate_batch(self):
        """测试批量校验"""
        orders = [
            HisOrder(
                order_id="ORD001",
                patient_id="P123456",
                item_code="JC001",
                charge_code="CC001",
                dept="骨科",
                prescribe_time="2024-05-15 08:30:00"
            ),
            HisOrder(
                order_id="",
                patient_id="P234567",
                item_code="JC002",
                charge_code="CC002",
                dept="内科",
                prescribe_time="2024-05-15 09:00:00"
            ),
        ]
        valid, invalid = HisOrderValidator.validate_batch(orders)
        assert len(valid) == 1
        assert len(invalid) == 1


class TestInsuranceRuleValidator:
    """InsuranceRuleValidator 测试类"""

    def test_validate_valid_rule(self):
        """测试校验有效规则"""
        rule = InsuranceRule(
            rule_id="RULE001",
            condition_set=InsuranceRuleCondition(item_codes=["JC001"]),
            risk_level="high",
            description="测试规则"
        )
        errors = InsuranceRuleValidator.validate(rule)
        assert len(errors) == 0

    def test_validate_invalid_risk_level(self):
        """测试无效的风险等级（被模型层拦截）"""
        # pydantic 模型会在构造时校验 risk_level
        with pytest.raises(Exception):  # pydantic ValidationError
            InsuranceRule(
                rule_id="RULE001",
                condition_set=InsuranceRuleCondition(item_codes=["JC001"]),
                risk_level="invalid",
                description="测试规则"
            )

    def test_validate_missing_description(self):
        """测试缺少描述"""
        rule = InsuranceRule(
            rule_id="RULE001",
            condition_set=InsuranceRuleCondition(item_codes=["JC001"]),
            risk_level="high",
            description=""
        )
        errors = InsuranceRuleValidator.validate(rule)
        assert len(errors) > 0
        assert any(e.field == "description" for e in errors)

    def test_validate_batch(self):
        """测试批量校验"""
        rules = [
            InsuranceRule(
                rule_id="RULE001",
                condition_set=InsuranceRuleCondition(item_codes=["JC001"]),
                risk_level="high",
                description="有效规则"
            ),
        ]
        valid, invalid = InsuranceRuleValidator.validate_batch(rules)
        assert len(valid) == 1
        assert len(invalid) == 0


class TestValidateDataContract:
    """数据契约校验测试类"""

    def test_validate_empty_orders(self):
        """测试空医嘱列表"""
        rules = [
            InsuranceRule(
                rule_id="RULE001",
                condition_set=InsuranceRuleCondition(item_codes=["JC001"]),
                risk_level="high",
                description="测试规则"
            )
        ]
        passed, errors = validate_data_contract([], rules)
        assert not passed
        assert "医嘱列表为空" in errors

    def test_validate_empty_rules(self):
        """测试空规则列表"""
        orders = [
            HisOrder(
                order_id="ORD001",
                patient_id="P123456",
                item_code="JC001",
                charge_code="CC001",
                dept="骨科",
                prescribe_time="2024-05-15 08:30:00"
            )
        ]
        passed, errors = validate_data_contract(orders, [])
        assert not passed
        assert "规则列表为空" in errors

    def test_validate_valid_contract(self):
        """测试有效数据契约"""
        orders = [
            HisOrder(
                order_id="ORD001",
                patient_id="P123456",
                item_code="JC001",
                charge_code="CC001",
                dept="骨科",
                prescribe_time="2024-05-15 08:30:00"
            )
        ]
        rules = [
            InsuranceRule(
                rule_id="RULE001",
                condition_set=InsuranceRuleCondition(item_codes=["JC001"]),
                risk_level="high",
                description="测试规则"
            )
        ]
        passed, errors = validate_data_contract(orders, rules)
        assert passed
        assert len(errors) == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])