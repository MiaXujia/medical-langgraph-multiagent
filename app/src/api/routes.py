"""
API route definitions.

Endpoints:
  POST /api/v1/clinical/analyze   — Run full pipeline on raw patient text
  POST /api/v1/clinical/intake    — Run intake agent only
  GET  /api/v1/clinical/icd10     — Search ICD-10 codes
  GET  /api/v1/clinical/ddi       — Check drug interactions
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from ..graph.clinical_pipeline import get_pipeline
from ..graph.state import ClinicalState
from ..services.icd10_service import search_icd10_by_text, lookup_icd10, get_drg_group
from ..services.drug_interaction import check_interactions, enrich_interactions_for_display

router = APIRouter(tags=["Clinical Decision"])


@lru_cache(maxsize=1)
def _sample_descriptions() -> frozenset[str]:
    path = Path(__file__).resolve().parents[2] / "data" / "sample_patients.json"
    cases = json.loads(path.read_text(encoding="utf-8"))
    return frozenset(case["description"].strip() for case in cases)


# ---- Request / Response models ----

class AnalyzeRequest(BaseModel):
    patient_description: str = Field(
        ...,
        min_length=10,
        description="患者病情自由文本描述，支持中文优先输入，也兼容英文输入",
        examples=[
            "45岁男性，发热39.2℃3天，咳黄色脓痰，伴右侧胸痛。"
            "有2型糖尿病和高血压病史。"
            "当前用药：二甲双胍500mg，每日2次；赖诺普利10mg，每日1次。"
            "青霉素过敏，表现为皮疹。"
            "化验：白细胞15000/μL，CRP 85 mg/L；胸片提示右下肺浸润。"
        ],
    )
    thread_id: str = Field(default="default", description="会话线程 ID，用于状态保存和断点续跑")


class AnalyzeResponse(BaseModel):
    patient_info: dict | None = None
    diagnosis: dict | None = None
    treatment_plan: dict | None = None
    coding_result: dict | None = None
    audit_result: dict | None = None
    needs_more_info: bool = False
    is_sample_case: bool = False
    errors: list[str] = Field(default_factory=list)


class ICD10SearchRequest(BaseModel):
    query: str = Field(..., min_length=2, description="ICD-10 搜索关键词，支持中文和英文")


class DDICheckRequest(BaseModel):
    new_drugs: list[str] = Field(..., min_length=1, description="拟新增处方药，支持中文药名和英文通用名")
    current_drugs: list[str] = Field(default_factory=list, description="患者当前用药，支持中文药名和英文通用名")


# ---- Endpoints ----

@router.post("/clinical/analyze", response_model=AnalyzeResponse)
def analyze_patient(req: AnalyzeRequest):
    """
    Run the full 5-agent clinical decision pipeline.

    1. Intake Agent → structured patient info
    2. Diagnosis Agent → differential diagnosis
    3. Treatment Agent → evidence-based treatment plan
    4. Coding Agent → ICD-10 codes + DRGs
    5. Audit Agent → HIPAA compliance report
    """
    pipeline = get_pipeline()

    try:
        state = ClinicalState(
            raw_input=req.patient_description,
            is_sample_case=req.patient_description.strip() in _sample_descriptions(),
        )
        result = pipeline.invoke(
            state.model_dump(),
            config={"configurable": {"thread_id": req.thread_id}},
        )
        return AnalyzeResponse(
            patient_info=result.get("patient_info"),
            diagnosis=result.get("diagnosis"),
            treatment_plan=result.get("treatment_plan"),
            coding_result=result.get("coding_result"),
            audit_result=result.get("audit_result"),
            needs_more_info=result.get("needs_more_info", False),
            is_sample_case=state.is_sample_case,
            errors=result.get("errors", []),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Pipeline error: {str(e)}")


@router.post("/clinical/icd10/search")
async def search_icd10(req: ICD10SearchRequest):
    """Search ICD-10 codes by text description."""
    results = search_icd10_by_text(req.query)
    return {"query": req.query, "results": results, "count": len(results)}


@router.get("/clinical/icd10/{code}")
async def get_icd10(code: str):
    """Look up a specific ICD-10 code."""
    result = lookup_icd10(code)
    if not result:
        raise HTTPException(status_code=404, detail=f"ICD-10 code {code} not found")
    drg = get_drg_group(code)
    return {"icd10": result, "drg_group": drg}


@router.post("/clinical/ddi/check")
async def check_ddi(req: DDICheckRequest):
    """Check drug-drug interactions."""
    interactions = enrich_interactions_for_display(check_interactions(req.new_drugs, req.current_drugs))
    return {
        "new_drugs": req.new_drugs,
        "current_drugs": req.current_drugs,
        "interactions": interactions,
        "interaction_count": len(interactions),
        "has_major_interaction": any(i["severity"] in ("major", "contraindicated") for i in interactions),
    }
