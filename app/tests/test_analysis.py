import json
from importlib import import_module
from pathlib import Path
from types import SimpleNamespace

from fastapi.testclient import TestClient

from src.api.main import app
from src.graph import clinical_pipeline
from src.services.fhir_service import patient_to_fhir


def test_intake_accepts_unknown_age(monkeypatch):
    intake = import_module("src.agents.intake_agent")
    response = {
        "name": "Unknown",
        "age": None,
        "gender": "unknown",
        "chief_complaint": "Synthetic test",
    }
    model = SimpleNamespace(invoke=lambda _: SimpleNamespace(content=json.dumps(response)))
    monkeypatch.setattr(intake, "build_chat_llm", lambda **_: model)

    result = intake.intake_agent(SimpleNamespace(raw_input="Synthetic test", errors=[]))

    assert result["patient_info"]["age"] is None


def test_unknown_age_has_no_fhir_birth_date():
    resource = patient_to_fhir({"age": None})

    assert "birthDate" not in resource


def test_failed_intake_stops_graph(monkeypatch):
    monkeypatch.setattr(
        clinical_pipeline,
        "intake_agent",
        lambda _: {"patient_info": None, "errors": ["Invalid model output"]},
    )
    graph = clinical_pipeline.build_clinical_pipeline()

    result = graph.invoke(
        {"raw_input": "Synthetic test"},
        {"configurable": {"thread_id": "failed"}, "recursion_limit": 6},
    )

    assert result["errors"] == ["Invalid model output"]


def test_follow_up_returns_partial_result_for_same_thread(monkeypatch):
    def intake(state):
        return {"patient_info": {"name": state.raw_input}}

    def diagnose(state):
        return {
            "diagnosis": {"clinical_notes": "Synthetic result"},
            "needs_more_info": state.raw_input == "Synthetic case needs more information",
        }

    monkeypatch.setattr(clinical_pipeline, "intake_agent", intake)
    monkeypatch.setattr(clinical_pipeline, "diagnosis_agent", diagnose)
    monkeypatch.setattr(clinical_pipeline, "treatment_agent", lambda _: {"treatment_plan": {"ready": True}})
    monkeypatch.setattr(clinical_pipeline, "coding_agent", lambda _: {"coding_result": {"ready": True}})
    monkeypatch.setattr(clinical_pipeline, "audit_agent", lambda _: {"audit_result": {"ready": True}})
    graph = clinical_pipeline.build_clinical_pipeline()
    original_invoke = graph.invoke
    monkeypatch.setattr(graph, "invoke", lambda inputs, config: original_invoke(inputs, {**config, "recursion_limit": 6}))
    monkeypatch.setattr("src.api.routes.get_pipeline", lambda: graph)

    with TestClient(app) as client:
        payload = {"patient_description": "Synthetic complete case", "thread_id": "shared"}
        first = client.post("/api/v1/clinical/analyze", json=payload)
        payload["patient_description"] = "Synthetic case needs more information"
        follow_up = client.post("/api/v1/clinical/analyze", json=payload)

    assert first.json()["treatment_plan"] == {"ready": True}
    assert follow_up.status_code == 200
    assert follow_up.json()["needs_more_info"] is True
    assert follow_up.json()["treatment_plan"] is None
    assert follow_up.json()["coding_result"] is None
    assert follow_up.json()["audit_result"] is None


def test_only_original_builtin_case_continues_with_missing_information(monkeypatch):
    monkeypatch.setattr(clinical_pipeline, "intake_agent", lambda _: {"patient_info": {"name": "Unknown"}})
    monkeypatch.setattr(
        clinical_pipeline,
        "diagnosis_agent",
        lambda _: {"diagnosis": {"clinical_notes": "Missing a finding"}, "needs_more_info": True},
    )
    monkeypatch.setattr(clinical_pipeline, "treatment_agent", lambda _: {"treatment_plan": {"ready": True}})
    monkeypatch.setattr(clinical_pipeline, "coding_agent", lambda _: {"coding_result": {"ready": True}})
    monkeypatch.setattr(clinical_pipeline, "audit_agent", lambda _: {"audit_result": {"ready": True}})
    graph = clinical_pipeline.build_clinical_pipeline()
    monkeypatch.setattr("src.api.routes.get_pipeline", lambda: graph)
    sample_path = Path(__file__).resolve().parents[1] / "data" / "sample_patients.json"
    description = json.loads(sample_path.read_text(encoding="utf-8"))[0]["description"]

    with TestClient(app) as client:
        payload = {"patient_description": description, "thread_id": "sample"}
        response = client.post("/api/v1/clinical/analyze", json=payload)
        payload["patient_description"] += " This text was edited."
        edited = client.post("/api/v1/clinical/analyze", json=payload)

    assert response.status_code == 200
    sample = response.json()
    assert sample["needs_more_info"] is True
    assert sample["treatment_plan"] == {"ready": True}
    assert sample["coding_result"] == {"ready": True}
    assert sample["audit_result"] == {"ready": True}
    assert sample["is_sample_case"] is True
    assert edited.status_code == 200
    assert edited.json()["is_sample_case"] is False
    assert edited.json()["treatment_plan"] is None
