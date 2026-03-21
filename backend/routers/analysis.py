"""
智能分析路由
GET  /api/analysis        - 规则引擎实时分析
POST /api/analysis/ai     - AI 深度诊断（需要 Anthropic API key）
"""
from fastapi import APIRouter, Depends, BackgroundTasks
from pydantic import BaseModel
from typing import List

from core.security import require_auth
from core.analyzer import analyze, ai_analyze
from models.user import User
from routers.stats import get_stats

router = APIRouter(prefix="/api/analysis", tags=["analysis"])


class IssueOut(BaseModel):
    level: str
    category: str
    title: str
    detail: str
    suggestion: str
    value: float

class TrendOut(BaseModel):
    cpu: str
    mem: str
    disk: str

class AnalysisOut(BaseModel):
    issues: List[IssueOut]
    score: int
    summary: str
    trend: TrendOut
    ai_report: str
    timestamp: float


@router.get("", response_model=AnalysisOut)
def get_analysis(current_user: User = Depends(require_auth)):
    """规则引擎实时分析（无需 AI，毫秒级响应）"""
    stats = get_stats(current_user)
    result = analyze(stats.model_dump())

    return AnalysisOut(
        issues=[IssueOut(**{
            "level": i.level,
            "category": i.category,
            "title": i.title,
            "detail": i.detail,
            "suggestion": i.suggestion,
            "value": i.value,
        }) for i in result.issues],
        score=result.score,
        summary=result.summary,
        trend=TrendOut(**result.trend),
        ai_report="",
        timestamp=result.timestamp,
    )


@router.post("/ai", response_model=AnalysisOut)
async def get_ai_analysis(current_user: User = Depends(require_auth)):
    """AI 深度诊断（调用 Claude，需要 ANTHROPIC_API_KEY）"""
    stats = get_stats(current_user)
    stats_dict = stats.model_dump()
    result = analyze(stats_dict)

    # 调用 AI
    ai_report = await ai_analyze(stats_dict, result.issues)

    return AnalysisOut(
        issues=[IssueOut(**{
            "level": i.level,
            "category": i.category,
            "title": i.title,
            "detail": i.detail,
            "suggestion": i.suggestion,
            "value": i.value,
        }) for i in result.issues],
        score=result.score,
        summary=result.summary,
        trend=TrendOut(**result.trend),
        ai_report=ai_report,
        timestamp=result.timestamp,
    )
