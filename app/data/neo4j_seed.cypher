CREATE CONSTRAINT symptom_key IF NOT EXISTS FOR (s:Symptom) REQUIRE s.key IS UNIQUE;
CREATE CONSTRAINT disease_name IF NOT EXISTS FOR (d:Disease) REQUIRE d.name IS UNIQUE;
CREATE CONSTRAINT icd10_code IF NOT EXISTS FOR (c:ICD10Code) REQUIRE c.code IS UNIQUE;

UNWIND [
  {key: "fever", display_name: "发热", aliases: ["fever", "发热"]},
  {key: "cough", display_name: "咳嗽", aliases: ["cough", "咳嗽"]},
  {key: "headache", display_name: "头痛", aliases: ["headache", "头痛"]},
  {key: "chest_pain", display_name: "胸痛", aliases: ["chest pain", "胸痛"]},
  {key: "abdominal_pain", display_name: "腹痛", aliases: ["abdominal pain", "腹痛"]},
  {key: "shortness_of_breath", display_name: "呼吸困难", aliases: ["shortness of breath", "呼吸困难", "气促"]},
  {key: "fatigue", display_name: "乏力", aliases: ["fatigue", "乏力", "疲劳"]},
  {key: "nausea", display_name: "恶心", aliases: ["nausea", "恶心"]},
  {key: "dizziness", display_name: "头晕", aliases: ["dizziness", "头晕"]},
  {key: "joint_pain", display_name: "关节痛", aliases: ["joint pain", "关节痛"]}
] AS symptom
MERGE (s:Symptom {key: symptom.key})
SET s.display_name = symptom.display_name,
    s.aliases = symptom.aliases,
    s.updated_at = datetime();

UNWIND [
  {name: "Pneumonia", display_name: "肺炎"},
  {name: "Influenza", display_name: "流感"},
  {name: "COVID-19", display_name: "新冠"},
  {name: "Acute MI", display_name: "急性心肌梗死"},
  {name: "Asthma", display_name: "哮喘"},
  {name: "Type 2 Diabetes", display_name: "2型糖尿病"},
  {name: "Hypertension", display_name: "高血压"},
  {name: "Heart Failure", display_name: "心力衰竭"},
  {name: "COPD", display_name: "慢阻肺"},
  {name: "Appendicitis", display_name: "阑尾炎"},
  {name: "Migraine", display_name: "偏头痛"},
  {name: "Anemia", display_name: "贫血"},
  {name: "UTI", display_name: "尿路感染"},
  {name: "Depression", display_name: "抑郁症"},
  {name: "Sepsis", display_name: "脓毒症"},
  {name: "Bronchitis", display_name: "支气管炎"},
  {name: "COPD", display_name: "慢阻肺"},
  {name: "Lung Cancer", display_name: "肺癌"},
  {name: "Malaria", display_name: "疟疾"},
  {name: "GERD", display_name: "胃食管反流"},
  {name: "Angina", display_name: "心绞痛"},
  {name: "Pulmonary Embolism", display_name: "肺栓塞"},
  {name: "Pneumothorax", display_name: "气胸"},
  {name: "Cholecystitis", display_name: "胆囊炎"},
  {name: "Pancreatitis", display_name: "胰腺炎"},
  {name: "Peptic Ulcer", display_name: "消化性溃疡"},
  {name: "IBS", display_name: "肠易激综合征"},
  {name: "Hypothyroidism", display_name: "甲状腺功能减退"},
  {name: "Gastroenteritis", display_name: "胃肠炎"},
  {name: "Pregnancy", display_name: "妊娠"},
  {name: "Hepatitis", display_name: "肝炎"},
  {name: "BPPV", display_name: "良性阵发性位置性眩晕"},
  {name: "Hypotension", display_name: "低血压"},
  {name: "Stroke", display_name: "卒中"},
  {name: "Arrhythmia", display_name: "心律失常"},
  {name: "Rheumatoid Arthritis", display_name: "类风湿关节炎"},
  {name: "Osteoarthritis", display_name: "骨关节炎"},
  {name: "Gout", display_name: "痛风"},
  {name: "SLE", display_name: "系统性红斑狼疮"},
  {name: "Lyme Disease", display_name: "莱姆病"},
  {name: "Meningitis", display_name: "脑膜炎"},
  {name: "Brain Tumor", display_name: "脑肿瘤"}
] AS disease
MERGE (d:Disease {name: disease.name})
SET d.display_name = disease.display_name,
    d.updated_at = datetime();

UNWIND [
  {code: "J18.9", description: "Pneumonia, unspecified organism", description_zh: "肺炎，病原体未特指"},
  {code: "J11.1", description: "Influenza with other respiratory manifestations", description_zh: "流感伴其他呼吸系统表现"},
  {code: "U07.1", description: "COVID-19, virus identified", description_zh: "新型冠状病毒感染"},
  {code: "I21.9", description: "Acute myocardial infarction, unspecified", description_zh: "急性心肌梗死，未特指"},
  {code: "J45.909", description: "Unspecified asthma, uncomplicated", description_zh: "未特指哮喘"},
  {code: "E11.9", description: "Type 2 diabetes mellitus without complications", description_zh: "2型糖尿病，无并发症"},
  {code: "I10", description: "Essential (primary) hypertension", description_zh: "原发性高血压"},
  {code: "I50.9", description: "Heart failure, unspecified", description_zh: "心力衰竭，未特指"},
  {code: "J44.1", description: "COPD with acute exacerbation", description_zh: "慢阻肺急性加重"},
  {code: "K35.80", description: "Unspecified acute appendicitis", description_zh: "急性阑尾炎，未特指"},
  {code: "G43.909", description: "Migraine, unspecified, not intractable", description_zh: "偏头痛，未特指"},
  {code: "D64.9", description: "Anemia, unspecified", description_zh: "贫血，未特指"},
  {code: "N39.0", description: "Urinary tract infection, site not specified", description_zh: "尿路感染，部位未特指"},
  {code: "F32.9", description: "Major depressive disorder, single episode, unspecified", description_zh: "抑郁发作，未特指"},
  {code: "A41.9", description: "Sepsis, unspecified organism", description_zh: "脓毒症，病原体未特指"}
] AS icd
MERGE (c:ICD10Code {code: icd.code})
SET c.description = icd.description,
    c.description_zh = icd.description_zh,
    c.updated_at = datetime();

UNWIND [
  {symptom: "fever", disease: "Influenza"},
  {symptom: "fever", disease: "Pneumonia"},
  {symptom: "fever", disease: "COVID-19"},
  {symptom: "fever", disease: "Sepsis"},
  {symptom: "fever", disease: "Malaria"},
  {symptom: "fever", disease: "UTI"},
  {symptom: "cough", disease: "Pneumonia"},
  {symptom: "cough", disease: "Bronchitis"},
  {symptom: "cough", disease: "Asthma"},
  {symptom: "cough", disease: "COPD"},
  {symptom: "cough", disease: "Lung Cancer"},
  {symptom: "cough", disease: "COVID-19"},
  {symptom: "headache", disease: "Migraine"},
  {symptom: "headache", disease: "Meningitis"},
  {symptom: "headache", disease: "Hypertension"},
  {symptom: "headache", disease: "Brain Tumor"},
  {symptom: "chest_pain", disease: "Acute MI"},
  {symptom: "chest_pain", disease: "Angina"},
  {symptom: "chest_pain", disease: "Pulmonary Embolism"},
  {symptom: "chest_pain", disease: "Pneumothorax"},
  {symptom: "chest_pain", disease: "GERD"},
  {symptom: "abdominal_pain", disease: "Appendicitis"},
  {symptom: "abdominal_pain", disease: "Cholecystitis"},
  {symptom: "abdominal_pain", disease: "Pancreatitis"},
  {symptom: "abdominal_pain", disease: "Peptic Ulcer"},
  {symptom: "abdominal_pain", disease: "IBS"},
  {symptom: "shortness_of_breath", disease: "Asthma"},
  {symptom: "shortness_of_breath", disease: "COPD"},
  {symptom: "shortness_of_breath", disease: "Heart Failure"},
  {symptom: "shortness_of_breath", disease: "Pneumonia"},
  {symptom: "shortness_of_breath", disease: "Pulmonary Embolism"},
  {symptom: "fatigue", disease: "Anemia"},
  {symptom: "fatigue", disease: "Hypothyroidism"},
  {symptom: "fatigue", disease: "Depression"},
  {symptom: "fatigue", disease: "Type 2 Diabetes"},
  {symptom: "fatigue", disease: "Heart Failure"},
  {symptom: "nausea", disease: "Gastroenteritis"},
  {symptom: "nausea", disease: "Pregnancy"},
  {symptom: "nausea", disease: "Appendicitis"},
  {symptom: "nausea", disease: "Migraine"},
  {symptom: "nausea", disease: "Hepatitis"},
  {symptom: "dizziness", disease: "BPPV"},
  {symptom: "dizziness", disease: "Hypotension"},
  {symptom: "dizziness", disease: "Anemia"},
  {symptom: "dizziness", disease: "Stroke"},
  {symptom: "dizziness", disease: "Arrhythmia"},
  {symptom: "joint_pain", disease: "Rheumatoid Arthritis"},
  {symptom: "joint_pain", disease: "Osteoarthritis"},
  {symptom: "joint_pain", disease: "Gout"},
  {symptom: "joint_pain", disease: "SLE"},
  {symptom: "joint_pain", disease: "Lyme Disease"}
] AS rel
MATCH (s:Symptom {key: rel.symptom})
MATCH (d:Disease {name: rel.disease})
MERGE (s)-[:INDICATES]->(d);

UNWIND [
  {disease: "Pneumonia", code: "J18.9"},
  {disease: "Influenza", code: "J11.1"},
  {disease: "COVID-19", code: "U07.1"},
  {disease: "Acute MI", code: "I21.9"},
  {disease: "Asthma", code: "J45.909"},
  {disease: "Type 2 Diabetes", code: "E11.9"},
  {disease: "Hypertension", code: "I10"},
  {disease: "Heart Failure", code: "I50.9"},
  {disease: "COPD", code: "J44.1"},
  {disease: "Appendicitis", code: "K35.80"},
  {disease: "Migraine", code: "G43.909"},
  {disease: "Anemia", code: "D64.9"},
  {disease: "UTI", code: "N39.0"},
  {disease: "Depression", code: "F32.9"},
  {disease: "Sepsis", code: "A41.9"}
] AS rel
MATCH (d:Disease {name: rel.disease})
MATCH (c:ICD10Code {code: rel.code})
MERGE (d)-[:MAPS_TO]->(c);
