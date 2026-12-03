from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import httpx
import streamlit as st


st.set_page_config(
    page_title="多Agent临床医学智能助手",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="expanded",
)

DEFAULT_API_BASE_URL = os.getenv("STREAMLIT_API_BASE_URL", "http://localhost:8000").rstrip("/")


def load_sample_cases() -> list[dict[str, Any]]:
    data_path = Path(__file__).parent / "data" / "sample_patients.json"
    return json.loads(data_path.read_text(encoding="utf-8"))


def api_post(base_url: str, path: str, payload: dict[str, Any]) -> dict[str, Any]:
    with httpx.Client(timeout=120) as client:
        response = client.post(f"{base_url}{path}", json=payload)
        response.raise_for_status()
        return response.json()


def api_get(base_url: str, path: str) -> dict[str, Any]:
    with httpx.Client(timeout=30) as client:
        response = client.get(f"{base_url}{path}")
        response.raise_for_status()
        return response.json()


def render_json_block(title: str, payload: Any) -> None:
    st.markdown(f"#### {title}")
    if payload is None:
        st.caption("暂无结果")
    else:
        st.json(payload, expanded=2)


def parse_list_input(raw_text: str) -> list[str]:
    normalized = raw_text.replace("、", ",").replace("，", ",").replace("\n", ",")
    return [item.strip() for item in normalized.split(",") if item.strip()]


def summarize_agent_outputs(result: dict[str, Any]) -> list[dict[str, str]]:
    patient_info = result.get("patient_info") or {}
    diagnosis = result.get("diagnosis") or {}
    treatment = result.get("treatment_plan") or {}
    coding = result.get("coding_result") or {}
    audit = result.get("audit_result") or {}

    return [
        {
            "name": "接诊 Agent",
            "status": "已完成" if patient_info else "未执行",
            "summary": patient_info.get("chief_complaint", "未生成患者结构化信息"),
        },
        {
            "name": "诊断 Agent",
            "status": "已完成" if diagnosis else "未执行",
            "summary": diagnosis.get("primary_diagnosis", {}).get("disease_name", "未生成诊断结果"),
        },
        {
            "name": "治疗 Agent",
            "status": "已完成" if treatment else "未执行",
            "summary": treatment.get("diagnosis_addressed", "未生成治疗方案"),
        },
        {
            "name": "编码 Agent",
            "status": "已完成" if coding else "未执行",
            "summary": coding.get("primary_icd10", {}).get("code", "未生成编码结果"),
        },
        {
            "name": "审计 Agent",
            "status": "已完成" if audit else "未执行",
            "summary": audit.get("overall_risk_level", "未生成审计结果"),
        },
    ]


def render_workflow_timeline(result: dict[str, Any]) -> None:
    st.markdown("### 多智能体协同过程")
    steps = summarize_agent_outputs(result)
    cols = st.columns(len(steps))
    for idx, (col, step) in enumerate(zip(cols, steps), start=1):
        with col:
            st.markdown(
                f"""
                <div style="
                    border: 1px solid #d7e3d4;
                    border-radius: 18px;
                    padding: 16px;
                    min-height: 170px;
                    background: linear-gradient(180deg, #fbf7ef 0%, #ffffff 100%);
                    box-shadow: 0 8px 24px rgba(34, 53, 40, 0.06);
                ">
                    <div style="font-size: 13px; color: #6f7b73;">Step {idx}</div>
                    <div style="font-size: 20px; font-weight: 700; color: #203126; margin-top: 6px;">{step["name"]}</div>
                    <div style="display: inline-block; margin-top: 12px; padding: 4px 10px; border-radius: 999px; background: #e7f4e4; color: #1b5e20; font-size: 12px; font-weight: 600;">
                        {step["status"]}
                    </div>
                    <div style="margin-top: 14px; color: #3f4c43; line-height: 1.6;">
                        {step["summary"]}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )


def render_agent_collaboration_guide() -> None:
    with st.expander("查看 5 个 Agent 的协同分工", expanded=True):
        guide_cols = st.columns(5)
        guide_items = [
            ("接诊", "解析中文病历", "抽取主诉、症状、病史、用药与检验结果"),
            ("诊断", "生成鉴别诊断", "结合症状和知识图谱，给出主要诊断与证据"),
            ("治疗", "制定治疗方案", "给出处方建议，并同步检查药物相互作用"),
            ("编码", "标准编码映射", "输出 ICD-10 和 DRG 等标准化结果"),
            ("审计", "合规与风险检查", "检查敏感信息、审计日志和整体风险等级"),
        ]
        for col, (title, output, desc) in zip(guide_cols, guide_items):
            with col:
                st.markdown(f"**{title} Agent**")
                st.caption(output)
                st.write(desc)


def render_analysis_tab(base_url: str, sample_cases: list[dict[str, Any]]) -> None:
    st.markdown("### 多Agent协同分析")
    st.caption("输入中文病例描述，系统会依次完成接诊、诊断、治疗、编码和审计。")

    sample_labels = {
        f"{case['id']} · {case['expected_diagnosis']}": case["description"]
        for case in sample_cases
    }

    selected_label = st.selectbox("选择一个中文测试病例", ["手动输入"] + list(sample_labels))
    default_text = sample_labels.get(selected_label, "")

    with st.form("analyze_form"):
        patient_description = st.text_area(
            "患者描述",
            value=default_text,
            height=220,
            placeholder="请输入中文病例描述，例如：45岁男性，发热39.2℃3天，咳黄色脓痰……",
        )
        thread_id = st.text_input("会话线程 ID", value="streamlit-demo")
        submitted = st.form_submit_button("开始多Agent分析", use_container_width=True)

    if submitted:
        if not patient_description.strip():
            st.warning("请先输入患者描述。")
            return

        with st.spinner("多Agent 正在协同分析，请稍候..."):
            try:
                result = api_post(
                    base_url,
                    "/api/v1/clinical/analyze",
                    {"patient_description": patient_description, "thread_id": thread_id},
                )
            except httpx.HTTPError as exc:
                st.error(f"调用分析接口失败：{exc}")
                return

        is_sample_case = result.get("is_sample_case", False)
        if is_sample_case and result.get("needs_more_info"):
            st.info("内置模拟病例。诊断结果保留了待补充信息，后续步骤仅作流程演示。")
        elif is_sample_case:
            st.caption("内置模拟病例，仅用于流程演示。")

        if result.get("needs_more_info") and not is_sample_case:
            st.warning("还需要补充病例信息。请查看下方诊断结果中的说明，补充后重新提交。")
        elif result.get("errors"):
            st.warning("部分分析步骤失败，请查看下方错误信息。")
        else:
            st.success("分析完成")
        render_workflow_timeline(result)
        render_agent_collaboration_guide()

        left, right = st.columns([1.05, 0.95])
        with left:
            render_json_block("接诊结果", result.get("patient_info"))
            render_json_block("诊断结果", result.get("diagnosis"))
            render_json_block("治疗方案", result.get("treatment_plan"))
        with right:
            render_json_block("编码结果", result.get("coding_result"))
            render_json_block("审计结果", result.get("audit_result"))
            if result.get("errors"):
                st.markdown("#### 错误信息")
                for error in result["errors"]:
                    st.error(error)

        st.download_button(
            "下载完整分析结果 JSON",
            data=json.dumps(result, ensure_ascii=False, indent=2),
            file_name="clinical_analysis_result.json",
            mime="application/json",
            use_container_width=True,
        )


def render_icd10_tab(base_url: str) -> None:
    st.markdown("### ICD-10 中文检索")
    with st.form("icd10_form"):
        query = st.text_input("输入疾病关键词", value="肺炎")
        submitted = st.form_submit_button("查询 ICD-10", use_container_width=True)

    if submitted:
        try:
            result = api_post(base_url, "/api/v1/clinical/icd10/search", {"query": query})
        except httpx.HTTPError as exc:
            st.error(f"调用 ICD-10 搜索接口失败：{exc}")
            return

        st.metric("命中结果数", result.get("count", 0))
        render_json_block("搜索结果", result)


def render_ddi_tab(base_url: str) -> None:
    st.markdown("### 药物交互检查")
    st.caption("支持中文药名输入，也保留英文标准字段用于规则匹配。")
    with st.form("ddi_form"):
        new_drugs = st.text_input("拟新增处方药", value="华法林")
        current_drugs = st.text_input("当前用药", value="阿司匹林")
        submitted = st.form_submit_button("检查药物交互", use_container_width=True)

    if submitted:
        payload = {
            "new_drugs": parse_list_input(new_drugs),
            "current_drugs": parse_list_input(current_drugs),
        }
        try:
            result = api_post(base_url, "/api/v1/clinical/ddi/check", payload)
        except httpx.HTTPError as exc:
            st.error(f"调用 DDI 接口失败：{exc}")
            return

        st.metric("交互条数", result.get("interaction_count", 0))
        st.metric("是否存在高风险交互", "是" if result.get("has_major_interaction") else "否")
        render_json_block("交互检查结果", result)


def render_health_tab(base_url: str) -> None:
    st.markdown("### 服务健康检查")
    if st.button("检查 API 服务状态", use_container_width=True):
        try:
            result = api_get(base_url, "/health")
        except httpx.HTTPError as exc:
            st.error(f"调用健康检查接口失败：{exc}")
            return
        render_json_block("健康检查结果", result)


def main() -> None:
    st.markdown(
        """
        <style>
        .stApp {
            background:
                radial-gradient(circle at top left, rgba(235, 244, 226, 0.95) 0, rgba(235, 244, 226, 0.65) 22%, rgba(255,255,255,1) 58%),
                linear-gradient(180deg, #f8f4ec 0%, #ffffff 100%);
        }
        div[data-testid="stForm"] {
            border: 1px solid #d8e4d4;
            border-radius: 18px;
            padding: 14px 16px;
            background: rgba(255, 255, 255, 0.86);
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    sample_cases = load_sample_cases()

    st.title("多Agent临床医学智能助手")
    st.markdown("用中文病历输入，直观看到接诊、诊断、治疗、编码、审计 5 个 Agent 的协同结果。")

    with st.sidebar:
        st.header("连接配置")
        base_url = st.text_input("FastAPI 地址", value=DEFAULT_API_BASE_URL)
        st.caption("本地运行默认连接 `localhost:8000`；Docker 部署可通过环境变量自动切到容器内地址。")
        st.markdown("---")
        st.markdown("### 页面能力")
        st.markdown("- 多Agent协同分析")
        st.markdown("- ICD-10 中文搜索")
        st.markdown("- 药物交互检查")
        st.markdown("- API 健康检查")
        st.markdown("---")
        st.markdown("### 协同流程")
        st.markdown("接诊 → 诊断 → 治疗 → 编码 → 审计")

    analysis_tab, icd10_tab, ddi_tab, health_tab = st.tabs(
        ["多Agent协同分析", "ICD-10搜索", "药物交互检查", "服务健康检查"]
    )

    with analysis_tab:
        render_analysis_tab(base_url, sample_cases)
    with icd10_tab:
        render_icd10_tab(base_url)
    with ddi_tab:
        render_ddi_tab(base_url)
    with health_tab:
        render_health_tab(base_url)


if __name__ == "__main__":
    main()
