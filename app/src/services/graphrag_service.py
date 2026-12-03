"""
GraphRAG service — Medical knowledge graph retrieval.

Integrates with Neo4j to provide:
  - Symptom-to-disease relationship queries
  - Disease-to-treatment pathway lookups
  - Multi-hop reasoning across medical ontologies (UMLS, SNOMED, ICD)
  - Evidence retrieval for clinical decision support
"""

from __future__ import annotations
from pathlib import Path
from typing import Optional
import structlog

from ..config.settings import get_settings

logger = structlog.get_logger(__name__)

SEED_MARKER_NAME = "medical_demo_graph_v1"

# Pre-built knowledge base for demonstration (offline mode)
SYMPTOM_DISEASE_MAP = {
    "fever": ["Influenza", "Pneumonia", "COVID-19", "Sepsis", "Malaria", "UTI"],
    "cough": ["Pneumonia", "Bronchitis", "Asthma", "COPD", "Lung Cancer", "COVID-19"],
    "headache": ["Migraine", "Tension Headache", "Meningitis", "Hypertension", "Brain Tumor"],
    "chest_pain": ["Acute MI", "Angina", "Pulmonary Embolism", "Pneumothorax", "GERD"],
    "abdominal_pain": ["Appendicitis", "Cholecystitis", "Pancreatitis", "Peptic Ulcer", "IBS"],
    "shortness_of_breath": ["Asthma", "COPD", "Heart Failure", "Pneumonia", "Pulmonary Embolism"],
    "fatigue": ["Anemia", "Hypothyroidism", "Depression", "Diabetes", "Heart Failure"],
    "nausea": ["Gastroenteritis", "Pregnancy", "Appendicitis", "Migraine", "Hepatitis"],
    "dizziness": ["BPPV", "Hypotension", "Anemia", "Stroke", "Arrhythmia"],
    "joint_pain": ["Rheumatoid Arthritis", "Osteoarthritis", "Gout", "SLE", "Lyme Disease"],
}

DISEASE_ICD10_MAP = {
    "Pneumonia": {"code": "J18.9", "desc": "Pneumonia, unspecified organism"},
    "Influenza": {"code": "J11.1", "desc": "Influenza with other respiratory manifestations"},
    "COVID-19": {"code": "U07.1", "desc": "COVID-19, virus identified"},
    "Acute MI": {"code": "I21.9", "desc": "Acute myocardial infarction, unspecified"},
    "Asthma": {"code": "J45.909", "desc": "Unspecified asthma, uncomplicated"},
    "Type 2 Diabetes": {"code": "E11.9", "desc": "Type 2 diabetes mellitus without complications"},
    "Hypertension": {"code": "I10", "desc": "Essential (primary) hypertension"},
    "Heart Failure": {"code": "I50.9", "desc": "Heart failure, unspecified"},
    "COPD": {"code": "J44.1", "desc": "COPD with acute exacerbation"},
    "Appendicitis": {"code": "K35.80", "desc": "Unspecified acute appendicitis"},
    "Migraine": {"code": "G43.909", "desc": "Migraine, unspecified, not intractable"},
    "Anemia": {"code": "D64.9", "desc": "Anemia, unspecified"},
    "UTI": {"code": "N39.0", "desc": "Urinary tract infection, site not specified"},
    "Depression": {"code": "F32.9", "desc": "Major depressive disorder, single episode, unspecified"},
    "Sepsis": {"code": "A41.9", "desc": "Sepsis, unspecified organism"},
}

SYMPTOM_ALIASES = {
    "发热": "fever",
    "咳嗽": "cough",
    "头痛": "headache",
    "胸痛": "chest_pain",
    "腹痛": "abdominal_pain",
    "呼吸困难": "shortness_of_breath",
    "气促": "shortness_of_breath",
    "乏力": "fatigue",
    "疲劳": "fatigue",
    "恶心": "nausea",
    "头晕": "dizziness",
    "关节痛": "joint_pain",
}

DISEASE_ALIASES = {
    "肺炎": "Pneumonia",
    "流感": "Influenza",
    "新冠": "COVID-19",
    "新型冠状病毒感染": "COVID-19",
    "急性心肌梗死": "Acute MI",
    "心梗": "Acute MI",
    "哮喘": "Asthma",
    "2型糖尿病": "Type 2 Diabetes",
    "糖尿病": "Type 2 Diabetes",
    "高血压": "Hypertension",
    "心力衰竭": "Heart Failure",
    "心衰": "Heart Failure",
    "慢阻肺": "COPD",
    "阑尾炎": "Appendicitis",
    "偏头痛": "Migraine",
    "贫血": "Anemia",
    "尿路感染": "UTI",
    "抑郁症": "Depression",
    "抑郁": "Depression",
    "败血症": "Sepsis",
    "脓毒症": "Sepsis",
}


class GraphRAGService:
    """
    Medical knowledge graph retrieval service.

    In production, this connects to Neo4j and performs Cypher queries.
    For demo/testing, uses the built-in knowledge maps above.
    """

    def __init__(self, use_neo4j: bool = False, bootstrap_on_startup: bool = True):
        self.use_neo4j = use_neo4j
        self.bootstrap_on_startup = bootstrap_on_startup
        self._driver = None

    @property
    def backend_name(self) -> str:
        return "neo4j" if self.use_neo4j and self._driver else "offline"

    def connect(self):
        if not self.use_neo4j or self._driver:
            return
        try:
            from neo4j import GraphDatabase

            settings = get_settings()
            self._driver = GraphDatabase.driver(
                settings.neo4j_uri,
                auth=(settings.neo4j_user, settings.neo4j_password),
            )
            self._driver.verify_connectivity()
            logger.info("graphrag.neo4j_connected", uri=settings.neo4j_uri)
            if self.bootstrap_on_startup:
                self.bootstrap_graph()
        except Exception as e:
            logger.warning("graphrag.neo4j_fallback", error=str(e))
            self.use_neo4j = False
            self._driver = None

    def bootstrap_graph(self, seed_path: Optional[Path] = None) -> None:
        """Initialize Neo4j with demo graph data using the bundled Cypher seed script."""
        if not self._driver:
            logger.warning("graphrag.neo4j_bootstrap_skipped", reason="not_connected")
            return

        if self._seed_marker_exists():
            logger.info("graphrag.neo4j_bootstrap_skipped", reason="seed_marker_exists", seed_name=SEED_MARKER_NAME)
            return

        if seed_path is None:
            seed_path = Path(__file__).resolve().parents[2] / "data" / "neo4j_seed.cypher"

        if not seed_path.exists():
            logger.warning("graphrag.neo4j_seed_missing", path=str(seed_path))
            return

        statements = [statement.strip() for statement in seed_path.read_text(encoding="utf-8").split(";") if statement.strip()]
        with self._driver.session() as session:
            for statement in statements:
                session.run(statement).consume()
            session.run(
                """
                MERGE (m:GraphSeedMetadata {name: $seed_name})
                SET m.applied_at = datetime(),
                    m.source = $source
                """,
                {"seed_name": SEED_MARKER_NAME, "source": str(seed_path)},
            ).consume()
        logger.info("graphrag.neo4j_bootstrapped", statements=len(statements), seed_path=str(seed_path))

    def _seed_marker_exists(self) -> bool:
        """Check whether the bundled Neo4j demo graph seed has already been applied."""
        rows = self.query_neo4j(
            """
            MATCH (m:GraphSeedMetadata {name: $seed_name})
            RETURN m.name AS seed_name
            LIMIT 1
            """,
            {"seed_name": SEED_MARKER_NAME},
        )
        return bool(rows)

    def _query_neo4j_candidates(self, symptom_keys: list[str]) -> list[dict]:
        if not self._driver:
            return []
        cypher = """
        UNWIND $symptom_keys AS symptom_key
        MATCH (s:Symptom {key: symptom_key})-[:INDICATES]->(d:Disease)
        OPTIONAL MATCH (d)-[:MAPS_TO]->(code:ICD10Code)
        WITH d, code, count(DISTINCT symptom_key) AS symptom_match_count, collect(DISTINCT symptom_key) AS matched_symptoms
        RETURN
          d.name AS disease,
          coalesce(d.display_name, d.name) AS disease_display_name,
          symptom_match_count,
          matched_symptoms,
          coalesce(code.code, "") AS icd10_code,
          coalesce(code.description, "") AS icd10_description,
          coalesce(code.description_zh, "") AS icd10_description_zh
        ORDER BY symptom_match_count DESC, disease ASC
        """
        return self.query_neo4j(cypher, {"symptom_keys": symptom_keys})

    def _offline_find_diseases_by_symptoms(self, symptoms: list[str]) -> list[dict]:
        disease_scores: dict[str, int] = {}
        matched_symptoms_by_disease: dict[str, list[str]] = {}
        for symptom in symptoms:
            key = symptom.lower().replace(" ", "_")
            key = SYMPTOM_ALIASES.get(key, key)
            for disease in SYMPTOM_DISEASE_MAP.get(key, []):
                disease_scores[disease] = disease_scores.get(disease, 0) + 1
                matched_symptoms_by_disease.setdefault(disease, [])
                if key not in matched_symptoms_by_disease[disease]:
                    matched_symptoms_by_disease[disease].append(key)

        ranked = sorted(disease_scores.items(), key=lambda x: x[1], reverse=True)
        results = []
        for disease, score in ranked:
            icd = DISEASE_ICD10_MAP.get(disease, {})
            results.append({
                "disease": disease,
                "disease_display_name": next((alias for alias, canonical in DISEASE_ALIASES.items() if canonical == disease), disease),
                "symptom_match_count": score,
                "matched_symptoms": matched_symptoms_by_disease.get(disease, []),
                "icd10_code": icd.get("code", ""),
                "icd10_description": icd.get("desc", ""),
                "icd10_description_zh": "",
            })
        return results

    def find_diseases_by_symptoms(self, symptoms: list[str]) -> list[dict]:
        """Find candidate diseases given a list of symptom names."""
        normalized_keys = []
        for symptom in symptoms:
            key = symptom.lower().replace(" ", "_")
            normalized_keys.append(SYMPTOM_ALIASES.get(key, key))

        if self.use_neo4j:
            self.connect()
            try:
                results = self._query_neo4j_candidates(normalized_keys)
                if results:
                    return results
                logger.warning("graphrag.neo4j_empty_results", symptom_keys=normalized_keys)
            except Exception as e:
                logger.warning("graphrag.neo4j_query_fallback", error=str(e), symptom_keys=normalized_keys)

        return self._offline_find_diseases_by_symptoms(symptoms)

    def get_icd10(self, disease_name: str) -> Optional[dict]:
        """Look up ICD-10 code for a disease name."""
        canonical_name = DISEASE_ALIASES.get(disease_name, disease_name)
        if self.use_neo4j:
            self.connect()
            if self._driver:
                rows = self.query_neo4j(
                    """
                    MATCH (d:Disease {name: $disease_name})-[:MAPS_TO]->(c:ICD10Code)
                    RETURN c.code AS code, c.description AS desc
                    LIMIT 1
                    """,
                    {"disease_name": canonical_name},
                )
                if rows:
                    return rows[0]
        return DISEASE_ICD10_MAP.get(canonical_name)

    def query_neo4j(self, cypher: str, params: dict = None) -> list[dict]:
        """Execute a Cypher query against Neo4j (production mode)."""
        if not self._driver:
            logger.warning("graphrag.neo4j_not_connected")
            return []
        with self._driver.session() as session:
            result = session.run(cypher, params or {})
            return [record.data() for record in result]

    def close(self):
        if self._driver:
            self._driver.close()
            self._driver = None


_service: Optional[GraphRAGService] = None


def get_graphrag_service() -> GraphRAGService:
    global _service
    if _service is None:
        settings = get_settings()
        _service = GraphRAGService(
            use_neo4j=settings.graphrag_backend.lower() == "neo4j",
            bootstrap_on_startup=settings.neo4j_bootstrap_on_startup,
        )
    return _service
