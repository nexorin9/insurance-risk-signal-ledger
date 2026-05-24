"""FastAPI REST API 服务：提供风险检测接口"""
from datetime import datetime
from typing import List, Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from parser import HisOrderParser, InsuranceRuleParser
from risk_engine import RiskDetector
from output import RiskSignalWriter
from rule_dsl import RuleLoader


# Pydantic 请求/响应模型
class HisOrderInput(BaseModel):
    """HIS 医嘱输入模型"""
    order_id: str = Field(..., description="医嘱唯一标识")
    patient_id: str = Field(..., description="患者ID（脱敏格式 PXXXXXX）")
    item_code: str = Field(..., description="项目代码")
    charge_code: str = Field(..., description="计费代码")
    dept: str = Field(..., description="科室")
    prescribe_time: str = Field(..., description="开嘱时间（格式：YYYY-MM-DD HH:MM:SS）")


class DetectRequest(BaseModel):
    """风险检测请求"""
    orders: List[HisOrderInput] = Field(..., description="医嘱列表")
    rules_path: Optional[str] = Field(None, description="医保规则 JSON 文件路径（可选）")
    rules_data: Optional[List[dict]] = Field(None, description="医保规则数据（可选）")


class RiskSignalOutput(BaseModel):
    """风险信号输出模型"""
    order_id: str
    risk_type: str
    risk_level: str
    detected_at: str
    suggestion: str


class DetectResponse(BaseModel):
    """风险检测响应"""
    signals: List[RiskSignalOutput]
    total_count: int
    high_risk_count: int
    detected_at: str


class HealthResponse(BaseModel):
    """健康检查响应"""
    status: str
    timestamp: str
    version: str = "1.0.0"


class WebhookTestRequest(BaseModel):
    """Webhook 测试请求"""
    card_data: dict = Field(..., description="卡片数据")


class WebhookTestResponse(BaseModel):
    """Webhook 测试响应"""
    success: bool
    message: str
    returned_data: Optional[dict] = None


# 全局变量
_detector = None
_rule_loader = None
_rules = None


def get_detector():
    """获取或创建风险检测器实例"""
    global _detector
    if _detector is None:
        _detector = RiskDetector()
    return _detector


def get_rules(rules_path=None, rules_data=None):
    """获取医保规则"""
    global _rules, _rule_loader

    if rules_data:
        from models import InsuranceRule
        return [InsuranceRule(**r) for r in rules_data]

    if _rules is not None:
        return _rules

    if rules_path:
        if _rule_loader is None:
            _rule_loader = RuleLoader()
        return _rule_loader.load(rules_path)

    return []


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _detector
    global _rule_loader
    global _rules
    _rule_loader = RuleLoader()
    default_rules_path = "data/insurance_rules_sample.json"
    try:
        _rules = _rule_loader.load(default_rules_path)
    except FileNotFoundError:
        _rules = []
    yield
    _detector = None
    _rule_loader = None
    _rules = None


app = FastAPI(
    title="Insurance Risk Signal Ledger API",
    description="医疗保险风险信号检测 REST API",
    version="1.0.0",
    lifespan=lifespan
)


@app.get("/health", response_model=HealthResponse, tags=["健康检查"])
async def health():
    return HealthResponse(
        status="ok",
        timestamp=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    )


@app.post("/detect", response_model=DetectResponse, tags=["风险检测"])
async def detect(request: DetectRequest):
    from models import HisOrder
    orders = [HisOrder(**o.model_dump()) for o in request.orders]
    rules = get_rules(request.rules_path, request.rules_data)

    if not rules:
        raise HTTPException(
            status_code=400,
            detail="未提供有效的医保规则，请检查 rules_path 或 rules_data"
        )

    try:
        detector = get_detector()
        signals = detector.detect_batch(orders, rules)
        association_signals = detector.detect_association(orders, rules)
        signals.extend(association_signals)

        signal_outputs = [
            RiskSignalOutput(
                order_id=s.order_id,
                risk_type=s.risk_type,
                risk_level=s.risk_level,
                detected_at=s.detected_at,
                suggestion=s.suggestion
            )
            for s in signals
        ]

        high_risk_count = sum(
            1 for s in signals if s.risk_level in ['high', 'critical']
        )

        return DetectResponse(
            signals=signal_outputs,
            total_count=len(signals),
            high_risk_count=high_risk_count,
            detected_at=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/webhook/test", response_model=WebhookTestResponse, tags=["Webhook测试"])
async def test_webhook(request: WebhookTestRequest):
    try:
        card_data = request.card_data
        required_fields = ['title', 'description', 'risk_level']
        missing = [f for f in required_fields if f not in card_data]

        if missing:
            return WebhookTestResponse(
                success=False,
                message=f"缺少必要字段: {', '.join(missing)}"
            )

        return WebhookTestResponse(
            success=True,
            message="Webhook 数据格式验证通过",
            returned_data=card_data
        )

    except Exception as e:
        return WebhookTestResponse(
            success=False,
            message=f"测试失败: {str(e)}"
        )


@app.get("/", tags=["根路径"])
async def root():
    return {
        "name": "Insurance Risk Signal Ledger API",
        "version": "1.0.0",
        "docs_url": "/docs",
        "endpoints": {
            "health": "/health",
            "detect": "POST /detect",
            "webhook_test": "POST /webhook/test"
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)