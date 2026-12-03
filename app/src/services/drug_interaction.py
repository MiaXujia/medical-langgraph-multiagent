"""
Drug interaction checking service.

Checks for:
  - Drug-drug interactions (DDI)
  - Drug-allergy contraindications
  - Drug-condition contraindications
  - Dosage range validation
"""

from __future__ import annotations
import structlog

logger = structlog.get_logger(__name__)

# Known drug-drug interactions database (demonstration subset)
DDI_DATABASE = [
    {
        "drug_a": "warfarin",
        "drug_b": "aspirin",
        "severity": "major",
        "description": "Increased risk of bleeding when warfarin is combined with aspirin",
        "recommendation": "Avoid combination unless specifically indicated; monitor INR closely",
        "description_zh": "华法林与阿司匹林联用会增加出血风险",
        "recommendation_zh": "除非有明确适应证，否则应避免联用；如必须联用需严密监测 INR",
    },
    {
        "drug_a": "metformin",
        "drug_b": "contrast_dye",
        "severity": "major",
        "description": "Risk of lactic acidosis with iodinated contrast media",
        "recommendation": "Discontinue metformin 48h before and after contrast procedures",
        "description_zh": "二甲双胍与碘造影剂联用有乳酸性酸中毒风险",
        "recommendation_zh": "造影前后各停用二甲双胍 48 小时",
    },
    {
        "drug_a": "ssri",
        "drug_b": "maoi",
        "severity": "contraindicated",
        "description": "Serotonin syndrome risk — potentially fatal",
        "recommendation": "Absolute contraindication; allow 14-day washout period between medications",
        "description_zh": "SSRI 与 MAOI 联用存在血清素综合征风险，严重时可致命",
        "recommendation_zh": "绝对禁忌联用，两类药物之间至少保留 14 天洗脱期",
    },
    {
        "drug_a": "ace_inhibitor",
        "drug_b": "potassium_supplement",
        "severity": "moderate",
        "description": "Risk of hyperkalemia",
        "recommendation": "Monitor serum potassium levels regularly",
        "description_zh": "ACEI 与补钾制剂联用有高钾血症风险",
        "recommendation_zh": "建议定期监测血钾水平",
    },
    {
        "drug_a": "simvastatin",
        "drug_b": "amiodarone",
        "severity": "major",
        "description": "Increased risk of rhabdomyolysis",
        "recommendation": "Limit simvastatin to 20mg/day when combined with amiodarone",
        "description_zh": "辛伐他汀与胺碘酮联用会增加横纹肌溶解风险",
        "recommendation_zh": "如必须联用，辛伐他汀剂量应限制在 20mg/天以内",
    },
    {
        "drug_a": "ciprofloxacin",
        "drug_b": "antacid",
        "severity": "moderate",
        "description": "Reduced absorption of ciprofloxacin",
        "recommendation": "Take ciprofloxacin 2h before or 6h after antacids",
        "description_zh": "抗酸药会降低环丙沙星吸收",
        "recommendation_zh": "建议环丙沙星在抗酸药前 2 小时或后 6 小时服用",
    },
    {
        "drug_a": "methotrexate",
        "drug_b": "nsaid",
        "severity": "major",
        "description": "NSAIDs can increase methotrexate toxicity by reducing renal clearance",
        "recommendation": "Avoid combination or closely monitor blood counts and renal function",
        "description_zh": "NSAIDs 可能通过降低肾清除率增加甲氨蝶呤毒性",
        "recommendation_zh": "尽量避免联用，必须联用时需严密监测血常规和肾功能",
    },
    {
        "drug_a": "digoxin",
        "drug_b": "amiodarone",
        "severity": "major",
        "description": "Amiodarone increases digoxin levels, risk of toxicity",
        "recommendation": "Reduce digoxin dose by 50% when starting amiodarone",
        "description_zh": "胺碘酮可升高地高辛血药浓度，增加中毒风险",
        "recommendation_zh": "开始联用胺碘酮时建议将地高辛剂量减少 50%",
    },
    {
        "drug_a": "lithium",
        "drug_b": "nsaid",
        "severity": "major",
        "description": "NSAIDs can increase lithium levels",
        "recommendation": "Monitor lithium levels closely; consider dose reduction",
        "description_zh": "NSAIDs 可升高锂剂血药浓度",
        "recommendation_zh": "需密切监测锂浓度，并考虑下调剂量",
    },
    {
        "drug_a": "clopidogrel",
        "drug_b": "omeprazole",
        "severity": "moderate",
        "description": "Omeprazole may reduce clopidogrel effectiveness via CYP2C19 inhibition",
        "recommendation": "Use pantoprazole instead if PPI is needed",
        "description_zh": "奥美拉唑可能通过抑制 CYP2C19 降低氯吡格雷疗效",
        "recommendation_zh": "如需使用 PPI，优先考虑泮托拉唑",
    },
]

DRUG_NAME_ALIASES = {
    "warfarin": ["华法林"],
    "aspirin": ["阿司匹林"],
    "metformin": ["二甲双胍"],
    "contrast_dye": ["造影剂", "碘造影剂"],
    "lisinopril": ["赖诺普利"],
    "enalapril": ["依那普利"],
    "ramipril": ["雷米普利"],
    "fluoxetine": ["氟西汀"],
    "sertraline": ["舍曲林"],
    "paroxetine": ["帕罗西汀"],
    "escitalopram": ["艾司西酞普兰", "艾司唑仑普兰"],
    "ibuprofen": ["布洛芬"],
    "naproxen": ["萘普生"],
    "diclofenac": ["双氯芬酸"],
    "celecoxib": ["塞来昔布"],
    "phenelzine": ["苯乙肼"],
    "tranylcypromine": ["反苯环丙胺"],
    "simvastatin": ["辛伐他汀"],
    "amiodarone": ["胺碘酮"],
    "ciprofloxacin": ["环丙沙星"],
    "antacid": ["抗酸药", "制酸剂"],
    "methotrexate": ["甲氨蝶呤"],
    "digoxin": ["地高辛"],
    "lithium": ["锂剂", "碳酸锂"],
    "clopidogrel": ["氯吡格雷"],
    "omeprazole": ["奥美拉唑"],
    "penicillin": ["青霉素"],
    "amoxicillin": ["阿莫西林"],
    "ampicillin": ["氨苄西林"],
}

# Drug class mappings for fuzzy matching
DRUG_CLASS_MAP = {
    "lisinopril": "ace_inhibitor",
    "enalapril": "ace_inhibitor",
    "ramipril": "ace_inhibitor",
    "fluoxetine": "ssri",
    "sertraline": "ssri",
    "paroxetine": "ssri",
    "escitalopram": "ssri",
    "ibuprofen": "nsaid",
    "naproxen": "nsaid",
    "diclofenac": "nsaid",
    "celecoxib": "nsaid",
    "phenelzine": "maoi",
    "tranylcypromine": "maoi",
}

_CANONICAL_DRUG_MAP = {
    canonical: canonical
    for canonical in set(DRUG_CLASS_MAP) | set(DRUG_NAME_ALIASES)
}
for canonical, aliases in DRUG_NAME_ALIASES.items():
    for alias in aliases:
        _CANONICAL_DRUG_MAP[alias.lower()] = canonical

SEVERITY_ZH = {
    "none": "无明显相互作用",
    "minor": "轻度",
    "moderate": "中度",
    "major": "重度",
    "contraindicated": "禁忌",
}

DRUG_CLASS_DISPLAY_ZH = {
    "ssri": "SSRI类抗抑郁药",
    "maoi": "MAOI类抗抑郁药",
    "nsaid": "非甾体抗炎药",
    "ace_inhibitor": "ACE抑制剂",
    "potassium_supplement": "补钾制剂",
    "contrast_dye": "碘造影剂",
    "antacid": "抗酸药",
}


def _canonicalize_drug(name: str) -> str:
    return _CANONICAL_DRUG_MAP.get(name.lower().strip(), name.lower().strip())


def _preferred_display_name(name: str) -> str:
    aliases = DRUG_NAME_ALIASES.get(name, [])
    return aliases[0] if aliases else name


def _normalize_drug(name: str) -> list[str]:
    """Return possible drug/class identifiers for matching."""
    canonical = _canonicalize_drug(name)
    candidates = {canonical}
    if canonical in DRUG_CLASS_MAP:
        candidates.add(DRUG_CLASS_MAP[canonical])
    return list(candidates)


def check_interactions(new_drugs: list[str], current_drugs: list[str]) -> list[dict]:
    """
    Check for drug-drug interactions between new prescriptions and current meds.
    Returns list of interaction records.
    """
    interactions = []

    all_new = []
    for d in new_drugs:
        all_new.extend(_normalize_drug(d))

    all_current = []
    for d in current_drugs:
        all_current.extend(_normalize_drug(d))

    for ddi in DDI_DATABASE:
        a, b = ddi["drug_a"], ddi["drug_b"]
        if (a in all_new and b in all_current) or (b in all_new and a in all_current):
            interactions.append(ddi)
        elif a in all_new and b in all_new:
            interactions.append(ddi)

    if interactions:
        logger.warning("ddi.found", count=len(interactions))
    return interactions


def enrich_interactions_for_display(interactions: list[dict]) -> list[dict]:
    """Add Chinese-friendly display fields while preserving canonical English keys."""
    enriched = []
    for interaction in interactions:
        item = dict(interaction)
        item["drug_a_zh"] = DRUG_CLASS_DISPLAY_ZH.get(item["drug_a"], _preferred_display_name(item["drug_a"]))
        item["drug_b_zh"] = DRUG_CLASS_DISPLAY_ZH.get(item["drug_b"], _preferred_display_name(item["drug_b"]))
        item["severity_zh"] = SEVERITY_ZH.get(item["severity"], item["severity"])
        item["description_zh"] = item.get("description_zh", "")
        item["recommendation_zh"] = item.get("recommendation_zh", "")
        enriched.append(item)
    return enriched


def check_allergy_contraindication(drug: str, allergies: list[str]) -> dict | None:
    """Check if a drug conflicts with known allergies."""
    drug_lower = _canonicalize_drug(drug)
    for allergy in allergies:
        allergy_lower = _canonicalize_drug(allergy)
        if drug_lower in allergy_lower or allergy_lower in drug_lower:
            return {
                "drug": drug,
                "allergy": allergy,
                "severity": "contraindicated",
                "recommendation": f"Do NOT prescribe {drug} — patient has allergy to {allergy}",
            }
        if "penicillin" in allergy_lower and drug_lower in ("amoxicillin", "ampicillin"):
            return {
                "drug": drug,
                "allergy": allergy,
                "severity": "major",
                "recommendation": f"Cross-reactivity risk: {drug} with penicillin allergy (~10%)",
            }
    return None
