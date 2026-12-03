"""
ICD-10 coding service — Automated medical code assignment.

Provides:
  - Text-to-ICD-10 code mapping
  - Code validation and hierarchy lookup
  - DRGs grouping logic based on ICD-10 + procedure codes
"""

from __future__ import annotations
import structlog

logger = structlog.get_logger(__name__)

# Comprehensive ICD-10-CM code database (subset for demonstration)
ICD10_DATABASE = {
    "A00-B99": {
        "name": "Certain infectious and parasitic diseases",
        "codes": {
            "A41.9": "Sepsis, unspecified organism",
            "A49.9": "Bacterial infection, unspecified",
            "B34.9": "Viral infection, unspecified",
        },
    },
    "C00-D49": {
        "name": "Neoplasms",
        "codes": {
            "C34.90": "Malignant neoplasm of unspecified part of bronchus or lung",
            "C50.919": "Malignant neoplasm of unspecified site of breast",
        },
    },
    "D50-D89": {
        "name": "Blood diseases",
        "codes": {
            "D64.9": "Anemia, unspecified",
            "D69.6": "Thrombocytopenia, unspecified",
        },
    },
    "E00-E89": {
        "name": "Endocrine, nutritional and metabolic diseases",
        "codes": {
            "E11.9": "Type 2 diabetes mellitus without complications",
            "E11.65": "Type 2 diabetes mellitus with hyperglycemia",
            "E03.9": "Hypothyroidism, unspecified",
            "E78.5": "Hyperlipidemia, unspecified",
        },
    },
    "F01-F99": {
        "name": "Mental and behavioral disorders",
        "codes": {
            "F32.9": "Major depressive disorder, single episode, unspecified",
            "F41.1": "Generalized anxiety disorder",
        },
    },
    "G00-G99": {
        "name": "Nervous system diseases",
        "codes": {
            "G43.909": "Migraine, unspecified, not intractable",
            "G47.00": "Insomnia, unspecified",
        },
    },
    "I00-I99": {
        "name": "Circulatory system diseases",
        "codes": {
            "I10": "Essential (primary) hypertension",
            "I21.9": "Acute myocardial infarction, unspecified",
            "I50.9": "Heart failure, unspecified",
            "I63.9": "Cerebral infarction, unspecified",
            "I25.10": "Atherosclerotic heart disease of native coronary artery",
        },
    },
    "J00-J99": {
        "name": "Respiratory system diseases",
        "codes": {
            "J06.9": "Acute upper respiratory infection, unspecified",
            "J11.1": "Influenza with other respiratory manifestations",
            "J18.1": "Lobar pneumonia, unspecified organism",
            "J18.9": "Pneumonia, unspecified organism",
            "J44.1": "COPD with acute exacerbation",
            "J45.909": "Unspecified asthma, uncomplicated",
        },
    },
    "K00-K95": {
        "name": "Digestive system diseases",
        "codes": {
            "K21.0": "GERD with esophagitis",
            "K35.80": "Unspecified acute appendicitis",
            "K80.20": "Calculus of gallbladder without cholecystitis",
        },
    },
    "N00-N99": {
        "name": "Genitourinary system diseases",
        "codes": {
            "N39.0": "Urinary tract infection, site not specified",
            "N18.9": "Chronic kidney disease, unspecified",
        },
    },
    "U00-U85": {
        "name": "Codes for special purposes",
        "codes": {
            "U07.1": "COVID-19, virus identified",
        },
    },
}

ICD10_CATEGORY_ZH = {
    "A00-B99": "某些传染病和寄生虫病",
    "C00-D49": "肿瘤",
    "D50-D89": "血液及造血器官疾病",
    "E00-E89": "内分泌、营养和代谢性疾病",
    "F01-F99": "精神和行为障碍",
    "G00-G99": "神经系统疾病",
    "I00-I99": "循环系统疾病",
    "J00-J99": "呼吸系统疾病",
    "K00-K95": "消化系统疾病",
    "N00-N99": "泌尿生殖系统疾病",
    "U00-U85": "特殊用途编码",
}

ICD10_DESCRIPTION_ZH = {
    "A41.9": "败血症，未特指病原体",
    "A49.9": "细菌感染，未特指",
    "B34.9": "病毒感染，未特指",
    "C34.90": "支气管或肺部恶性肿瘤，部位未特指",
    "C50.919": "乳腺恶性肿瘤，部位未特指",
    "D64.9": "贫血，未特指",
    "D69.6": "血小板减少，未特指",
    "E11.9": "2型糖尿病，无并发症",
    "E11.65": "2型糖尿病伴高血糖",
    "E03.9": "甲状腺功能减退，未特指",
    "E78.5": "高脂血症，未特指",
    "F32.9": "重性抑郁障碍，单次发作，未特指",
    "F41.1": "广泛性焦虑障碍",
    "G43.909": "偏头痛，未特指，非难治性",
    "G47.00": "失眠，未特指",
    "I10": "原发性高血压",
    "I21.9": "急性心肌梗死，未特指",
    "I50.9": "心力衰竭，未特指",
    "I63.9": "脑梗死，未特指",
    "I25.10": "原生冠状动脉粥样硬化性心脏病",
    "J06.9": "急性上呼吸道感染，未特指",
    "J11.1": "流感伴其他呼吸道表现",
    "J18.1": "大叶性肺炎，病原体未特指",
    "J18.9": "肺炎，病原体未特指",
    "J44.1": "慢性阻塞性肺疾病急性加重",
    "J45.909": "哮喘，未特指，单纯型",
    "K21.0": "伴食管炎的胃食管反流病",
    "K35.80": "急性阑尾炎，未特指",
    "K80.20": "胆囊结石，不伴胆囊炎",
    "N39.0": "尿路感染，部位未特指",
    "N18.9": "慢性肾病，未特指",
    "U07.1": "新型冠状病毒感染，病毒已确认",
}

ICD10_SEARCH_ALIASES = {
    "A41.9": ["sepsis", "败血症", "脓毒症"],
    "A49.9": ["bacterial infection", "细菌感染"],
    "B34.9": ["viral infection", "病毒感染"],
    "D64.9": ["anemia", "贫血"],
    "E11.9": ["type 2 diabetes", "2型糖尿病", "糖尿病"],
    "E03.9": ["hypothyroidism", "甲减", "甲状腺功能减退"],
    "E78.5": ["hyperlipidemia", "高脂血症", "高血脂"],
    "F32.9": ["depression", "抑郁", "抑郁症"],
    "F41.1": ["anxiety", "焦虑", "焦虑症"],
    "G43.909": ["migraine", "偏头痛"],
    "G47.00": ["insomnia", "失眠"],
    "I10": ["hypertension", "高血压"],
    "I21.9": ["myocardial infarction", "acute mi", "心肌梗死", "心梗"],
    "I50.9": ["heart failure", "心力衰竭", "心衰"],
    "I63.9": ["stroke", "cerebral infarction", "脑梗死", "卒中"],
    "J06.9": ["upper respiratory infection", "上呼吸道感染"],
    "J11.1": ["influenza", "流感"],
    "J18.1": ["lobar pneumonia", "大叶性肺炎", "肺炎", "社区获得性肺炎"],
    "J18.9": ["pneumonia", "肺炎", "社区获得性肺炎"],
    "J44.1": ["copd", "慢阻肺", "慢性阻塞性肺疾病"],
    "J45.909": ["asthma", "哮喘"],
    "K21.0": ["gerd", "胃食管反流", "反流性食管炎"],
    "K35.80": ["appendicitis", "阑尾炎", "急性阑尾炎"],
    "K80.20": ["gallstone", "胆囊结石"],
    "N39.0": ["uti", "urinary tract infection", "尿路感染"],
    "N18.9": ["chronic kidney disease", "慢性肾病"],
    "U07.1": ["covid-19", "新冠", "新型冠状病毒感染"],
}

# DRGs grouping reference (MS-DRGs, simplified)
DRG_GROUPS = {
    "J18": {"drg": "193", "desc": "Simple Pneumonia & Pleurisy w MCC", "desc_zh": "简单肺炎和胸膜炎伴 MCC", "weight": 1.4, "los": 4.5},
    "I21": {"drg": "280", "desc": "Acute Myocardial Infarction w MCC", "desc_zh": "急性心肌梗死伴 MCC", "weight": 2.1, "los": 5.2},
    "I50": {"drg": "291", "desc": "Heart Failure & Shock w MCC", "desc_zh": "心力衰竭和休克伴 MCC", "weight": 1.6, "los": 5.0},
    "J44": {"drg": "190", "desc": "COPD w MCC", "desc_zh": "慢阻肺伴 MCC", "weight": 1.3, "los": 4.0},
    "A41": {"drg": "871", "desc": "Septicemia or Severe Sepsis w MCC", "desc_zh": "败血症或重度脓毒症伴 MCC", "weight": 2.3, "los": 6.5},
    "E11": {"drg": "637", "desc": "Diabetes w MCC", "desc_zh": "糖尿病伴 MCC", "weight": 1.2, "los": 3.8},
    "K35": {"drg": "343", "desc": "Appendectomy w/o CC/MCC", "desc_zh": "阑尾切除术不伴 CC/MCC", "weight": 1.5, "los": 2.5},
    "I63": {"drg": "061", "desc": "Ischemic Stroke w Thrombolytic", "desc_zh": "缺血性卒中伴溶栓治疗", "weight": 2.5, "los": 5.8},
    "N39": {"drg": "690", "desc": "Kidney & UTI w/o MCC", "desc_zh": "肾脏疾病和尿路感染不伴 MCC", "weight": 0.8, "los": 3.2},
}


def _build_code_record(category: str, info: dict, code: str, description: str) -> dict:
    return {
        "code": code,
        "description": description,
        "description_zh": ICD10_DESCRIPTION_ZH.get(code, ""),
        "category": info["name"],
        "category_zh": ICD10_CATEGORY_ZH.get(category, ""),
    }


def lookup_icd10(code: str) -> dict | None:
    """Look up an ICD-10 code in the database."""
    for category, info in ICD10_DATABASE.items():
        if code in info["codes"]:
            return _build_code_record(category, info, code, info["codes"][code])
    return None


def search_icd10_by_text(text: str) -> list[dict]:
    """Search ICD-10 codes by bilingual description and alias matching."""
    text_lower = text.lower()
    results = []
    for category, info in ICD10_DATABASE.items():
        for code, desc in info["codes"].items():
            search_terms = [
                code.lower(),
                desc.lower(),
                info["name"].lower(),
                ICD10_DESCRIPTION_ZH.get(code, "").lower(),
                ICD10_CATEGORY_ZH.get(category, "").lower(),
                *[alias.lower() for alias in ICD10_SEARCH_ALIASES.get(code, [])],
            ]
            if any(text_lower in term for term in search_terms if term):
                results.append(_build_code_record(category, info, code, desc))
    return results


def get_drg_group(icd10_code: str) -> dict | None:
    """Get DRGs grouping for a given ICD-10 code prefix."""
    prefix = icd10_code.split(".")[0] if "." in icd10_code else icd10_code[:3]
    drg = DRG_GROUPS.get(prefix)
    if drg:
        return {
            "drg_code": drg["drg"],
            "description": drg["desc"],
            "description_zh": drg.get("desc_zh", ""),
            "weight": drg["weight"],
            "mean_los": drg["los"],
        }
    return None


def validate_icd10_code(code: str) -> bool:
    """Check if an ICD-10 code exists in our database."""
    return lookup_icd10(code) is not None
