from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, field_validator


class HisOrder(BaseModel):
    """HIS 医嘱数据模型"""
    order_id: str = Field(..., description="医嘱唯一标识")
    patient_id: str = Field(..., description="患者ID（脱敏格式 PXXXXXX）")
    item_code: str = Field(..., description="项目代码")
    charge_code: str = Field(..., description="计费代码")
    dept: str = Field(..., description="科室")
    prescribe_time: str = Field(..., description="开嘱时间（格式：YYYY-MM-DD HH:MM:SS）")

    @field_validator('patient_id')
    @classmethod
    def validate_patient_id(cls, v: str) -> str:
        if not v.startswith('P') or len(v) != 7:
            raise ValueError('patient_id 须为 PXXXXXX 格式')
        return v

    @field_validator('prescribe_time')
    @classmethod
    def validate_prescribe_time(cls, v: str) -> str:
        try:
            datetime.strptime(v, '%Y-%m-%d %H:%M:%S')
        except ValueError:
            raise ValueError('prescribe_time 须为 YYYY-MM-DD HH:MM:SS 格式')
        return v

    def model_dump_json(self) -> str:
        return self.model_dump_json()

    model_config = {
        "json_schema_extra": {
            "example": {
                "order_id": "ORD20240515001",
                "patient_id": "P123456",
                "item_code": "JC001",
                "charge_code": "CC001",
                "dept": "骨科",
                "prescribe_time": "2024-05-15 10:30:00"
            }
        }
    }


class InsuranceRuleCondition(BaseModel):
    """医保规则条件模型"""
    item_codes: Optional[List[str]] = Field(default=None, description="项目代码列表")
    charge_codes: Optional[List[str]] = Field(default=None, description="计费代码列表")
    depts: Optional[List[str]] = Field(default=None, description="科室列表")
    time_window: Optional[int] = Field(default=None, description="时间窗口（分钟）")
    min_count: Optional[int] = Field(default=None, description="最小出现次数")


class InsuranceRule(BaseModel):
    """医保规则数据模型"""
    rule_id: str = Field(..., description="规则唯一标识")
    condition_set: InsuranceRuleCondition = Field(..., description="条件集")
    risk_level: str = Field(..., description="风险等级（low/medium/high/critical）")
    description: str = Field(..., description="规则描述")

    @field_validator('risk_level')
    @classmethod
    def validate_risk_level(cls, v: str) -> str:
        allowed = ['low', 'medium', 'high', 'critical']
        if v.lower() not in allowed:
            raise ValueError(f'risk_level 须为 {allowed} 之一')
        return v.lower()

    model_config = {
        "json_schema_extra": {
            "example": {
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
        }
    }


class RiskSignal(BaseModel):
    """风险信号数据模型"""
    order_id: str = Field(..., description="关联医嘱ID")
    risk_type: str = Field(..., description="风险类型")
    risk_level: str = Field(..., description="风险等级（low/medium/high/critical）")
    detected_at: str = Field(..., description="检测时间（格式：YYYY-MM-DD HH:MM:SS）")
    suggestion: str = Field(..., description="建议")

    @field_validator('risk_level')
    @classmethod
    def validate_risk_level(cls, v: str) -> str:
        allowed = ['low', 'medium', 'high', 'critical']
        if v.lower() not in allowed:
            raise ValueError(f'risk_level 须为 {allowed} 之一')
        return v.lower()

    def to_dict(self) -> Dict[str, Any]:
        return self.model_dump()

    model_config = {
        "json_schema_extra": {
            "example": {
                "order_id": "ORD20240515001",
                "risk_type": "外延违规-关联不符",
                "risk_level": "high",
                "detected_at": "2024-05-15 14:30:00",
                "suggestion": "联系科室核实关节腔注射与手术操作的合规性"
            }
        }
    }


class RiskSignalList(BaseModel):
    """风险信号列表模型"""
    signals: List[RiskSignal] = Field(default_factory=list, description="风险信号列表")
    total_count: int = Field(default=0, description="总数")
    high_risk_count: int = Field(default=0, description="高风险数量")

    @classmethod
    def from_signals(cls, signals: List[RiskSignal]) -> "RiskSignalList":
        high_risk = sum(1 for s in signals if s.risk_level in ['high', 'critical'])
        return cls(
            signals=signals,
            total_count=len(signals),
            high_risk_count=high_risk
        )


# 风险等级权重映射（用于评分计算）
RISK_LEVEL_WEIGHTS = {
    'low': 1.0,
    'medium': 2.0,
    'high': 3.0,
    'critical': 5.0
}


def get_risk_level_weight(level: str) -> float:
    """获取风险等级权重"""
    return RISK_LEVEL_WEIGHTS.get(level.lower(), 1.0)