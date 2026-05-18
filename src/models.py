"""
病历数据模型
定义飞行检查质控沙盘推演器的核心数据结构
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional, Dict, Any
from enum import Enum


class Gender(Enum):
    """性别枚举"""
    MALE = "男"
    FEMALE = "女"
    UNKNOWN = "未知"


class DiagnosisType(Enum):
    """诊断类型枚举"""
    MAIN = "主诊断"           # 主诊断
    SECONDARY = "次诊断"       # 次诊断
    SUSPICIOUS = "可疑诊断"    # 可疑诊断


class Severity(Enum):
    """严重程度枚举"""
    HIGH = "高"
    MEDIUM = "中"
    LOW = "低"


@dataclass
class Diagnosis:
    """诊断类"""
    diagnosis_name: str                    # 诊断名称
    diagnosis_type: DiagnosisType = DiagnosisType.MAIN  # 诊断类型
    icd_code: Optional[str] = None          # ICD编码
    onset_date: Optional[str] = None        # 发病日期
    remarks: Optional[str] = None          # 备注

    def __post_init__(self):
        if isinstance(self.diagnosis_type, str):
            for dt in DiagnosisType:
                if dt.value == self.diagnosis_type:
                    self.diagnosis_type = dt
                    break


@dataclass
class Procedure:
    """手术/操作类"""
    procedure_name: str                     # 手术/操作名称
    procedure_code: Optional[str] = None    # 手术编码
    procedure_date: Optional[str] = None   # 手术日期
    surgeon: Optional[str] = None           # 主刀医生
    assistant: Optional[str] = None        # 助手
    anesthesiologist: Optional[str] = None # 麻醉医生
    operating_room: Optional[str] = None   # 手术室
    duration_minutes: Optional[int] = None # 手术时长（分钟）
    postop_notes: Optional[str] = None     # 术后记录


@dataclass
class Medication:
    """用药类"""
    drug_name: str                          # 药品名称
    dosage: Optional[str] = None            # 剂量（如 "500mg"）
    route: Optional[str] = None             # 途径（口服/静脉/肌注等）
    frequency: Optional[str] = None          # 频率（每日X次）
    start_date: Optional[str] = None        # 开始日期
    end_date: Optional[str] = None         # 结束日期
    indication: Optional[str] = None        # 适应证
    prescriber: Optional[str] = None         # 开方医生


@dataclass
class NursingRecord:
    """护理记录类"""
    record_time: str                        # 记录时间
    content: str                            # 记录内容
    record_type: Optional[str] = None       # 记录类型
    nurse: Optional[str] = None             # 护士姓名
    vital_signs: Optional[Dict[str, Any]] = None  # 生命体征


@dataclass
class InformedConsent:
    """知情同意类"""
    consent_type: str                       # 同意类型（如 "手术知情同意"）
    signer: str                              # 签署人
    signing_date: Optional[str] = None      # 签署日期
    relationship: Optional[str] = None      # 与患者关系
    is_guardian: bool = False                # 是否监护人签署
    remarks: Optional[str] = None           # 备注


@dataclass
class LabResult:
    """检验结果类"""
    test_item: str                          # 检验项目
    test_value: Optional[str] = None        # 检验值
    unit: Optional[str] = None              # 单位
    reference_range: Optional[str] = None   # 参考范围
    test_date: Optional[str] = None         # 检验日期
    is_abnormal: bool = False               # 是否异常
    clinical_action: Optional[str] = None  # 临床处理


@dataclass
class PatientRecord:
    """病历主记录类"""
    patient_id: str                         # 患者ID
    name: str                               # 姓名
    age: int                                # 年龄
    admission_date: str                      # 入院日期
    gender: Gender = Gender.UNKNOWN          # 性别
    discharge_date: Optional[str] = None    # 出院日期
    department: Optional[str] = None        # 科室
    ward: Optional[str] = None              # 病区
    bed_number: Optional[str] = None        # 床号
    attending_physician: Optional[str] = None  # 主治医师
    diagnoses: List[Diagnosis] = field(default_factory=list)      # 诊断列表
    procedures: List[Procedure] = field(default_factory=list)    # 手术/操作列表
    medications: List[Medication] = field(default_factory=list)   # 用药列表
    nursing_records: List[NursingRecord] = field(default_factory=list)  # 护理记录列表
    informed_consents: List[InformedConsent] = field(default_factory=list)  # 知情同意列表
    lab_results: List[LabResult] = field(default_factory=list)    # 检验结果列表
    extra: Dict[str, Any] = field(default_factory=dict)  # 扩展字段（用于兼容性）

    def __post_init__(self):
        """数据验证"""
        if not self.patient_id:
            raise ValueError("patient_id 不能为空")
        if not self.name:
            raise ValueError("name 不能为空")
        if self.age < 0 or self.age > 150:
            raise ValueError(f"age 值异常: {self.age}")
        if isinstance(self.gender, str):
            for g in Gender:
                if g.value == self.gender:
                    self.gender = g
                    break

    def get_main_diagnosis(self) -> Optional[Diagnosis]:
        """获取主诊断"""
        for d in self.diagnoses:
            if d.diagnosis_type == DiagnosisType.MAIN:
                return d
        return self.diagnoses[0] if self.diagnoses else None

    def get_procedures_for_diagnosis(self, diagnosis_name: str) -> List[Procedure]:
        """获取与某诊断相关的手术"""
        # 简化逻辑：返回所有手术（实际应关联）
        return self.procedures

    def has_consent_type(self, consent_type: str) -> bool:
        """检查是否有特定类型的知情同意"""
        return any(c.consent_type == consent_type for c in self.informed_consents)

    def validate(self) -> List[str]:
        """返回验证问题列表（返回空列表表示验证通过）"""
        issues = []
        if not self.diagnoses:
            issues.append("无诊断记录")
        if not self.procedures and len(self.diagnoses) > 1:
            issues.append("多诊断无手术记录")
        return issues


def patient_to_dict(p: PatientRecord) -> Dict[str, Any]:
    """将 PatientRecord 转换为字典"""
    return {
        "patient_id": p.patient_id,
        "name": p.name,
        "age": p.age,
        "gender": p.gender.value if isinstance(p.gender, Gender) else p.gender,
        "admission_date": p.admission_date,
        "discharge_date": p.discharge_date,
        "department": p.department,
        "ward": p.ward,
        "bed_number": p.bed_number,
        "attending_physician": p.attending_physician,
        "diagnoses": [
            {
                "diagnosis_name": d.diagnosis_name,
                "diagnosis_type": d.diagnosis_type.value if isinstance(d.diagnosis_type, DiagnosisType) else d.diagnosis_type,
                "icd_code": d.icd_code,
                "onset_date": d.onset_date,
                "remarks": d.remarks
            }
            for d in p.diagnoses
        ],
        "procedures": [
            {
                "procedure_name": pr.procedure_name,
                "procedure_code": pr.procedure_code,
                "procedure_date": pr.procedure_date,
                "surgeon": pr.surgeon,
                "assistant": pr.assistant,
                "anesthesiologist": pr.anesthesiologist,
                "operating_room": pr.operating_room,
                "duration_minutes": pr.duration_minutes,
                "postop_notes": pr.postop_notes
            }
            for pr in p.procedures
        ],
        "medications": [
            {
                "drug_name": m.drug_name,
                "dosage": m.dosage,
                "route": m.route,
                "frequency": m.frequency,
                "start_date": m.start_date,
                "end_date": m.end_date,
                "indication": m.indication,
                "prescriber": m.prescriber
            }
            for m in p.medications
        ],
        "nursing_records": [
            {
                "record_time": nr.record_time,
                "record_type": nr.record_type,
                "content": nr.content,
                "nurse": nr.nurse,
                "vital_signs": nr.vital_signs
            }
            for nr in p.nursing_records
        ],
        "informed_consents": [
            {
                "consent_type": ic.consent_type,
                "signing_date": ic.signing_date,
                "signer": ic.signer,
                "relationship": ic.relationship,
                "is_guardian": ic.is_guardian,
                "remarks": ic.remarks
            }
            for ic in p.informed_consents
        ],
        "lab_results": [
            {
                "test_item": lr.test_item,
                "test_value": lr.test_value,
                "unit": lr.unit,
                "reference_range": lr.reference_range,
                "test_date": lr.test_date,
                "is_abnormal": lr.is_abnormal,
                "clinical_action": lr.clinical_action
            }
            for lr in p.lab_results
        ]
    }


def dict_to_patient(d: Dict[str, Any]) -> PatientRecord:
    """从字典创建 PatientRecord"""
    diagnoses = []
    for diag in d.get("diagnoses", []):
        diagnoses.append(Diagnosis(
            diagnosis_name=diag.get("diagnosis_name", ""),
            diagnosis_type=diag.get("diagnosis_type", "主诊断"),
            icd_code=diag.get("icd_code"),
            onset_date=diag.get("onset_date"),
            remarks=diag.get("remarks")
        ))

    procedures = []
    for proc in d.get("procedures", []):
        procedures.append(Procedure(
            procedure_name=proc.get("procedure_name", ""),
            procedure_code=proc.get("procedure_code"),
            procedure_date=proc.get("procedure_date"),
            surgeon=proc.get("surgeon"),
            assistant=proc.get("assistant"),
            anesthesiologist=proc.get("anesthesiologist"),
            operating_room=proc.get("operating_room"),
            duration_minutes=proc.get("duration_minutes"),
            postop_notes=proc.get("postop_notes")
        ))

    medications = []
    for med in d.get("medications", []):
        medications.append(Medication(
            drug_name=med.get("drug_name", ""),
            dosage=med.get("dosage"),
            route=med.get("route"),
            frequency=med.get("frequency"),
            start_date=med.get("start_date"),
            end_date=med.get("end_date"),
            indication=med.get("indication"),
            prescriber=med.get("prescriber")
        ))

    nursing_records = []
    for nr in d.get("nursing_records", []):
        nursing_records.append(NursingRecord(
            record_time=nr.get("record_time", ""),
            record_type=nr.get("record_type"),
            content=nr.get("content", ""),
            nurse=nr.get("nurse"),
            vital_signs=nr.get("vital_signs")
        ))

    informed_consents = []
    for ic in d.get("informed_consents", []):
        informed_consents.append(InformedConsent(
            consent_type=ic.get("consent_type", ""),
            signing_date=ic.get("signing_date"),
            signer=ic.get("signer", ""),
            relationship=ic.get("relationship"),
            is_guardian=ic.get("is_guardian", False),
            remarks=ic.get("remarks")
        ))

    lab_results = []
    for lr in d.get("lab_results", []):
        lab_results.append(LabResult(
            test_item=lr.get("test_item", ""),
            test_value=lr.get("test_value"),
            unit=lr.get("unit"),
            reference_range=lr.get("reference_range"),
            test_date=lr.get("test_date"),
            is_abnormal=lr.get("is_abnormal", False),
            clinical_action=lr.get("clinical_action")
        ))

    gender_str = d.get("gender", "未知")
    gender = Gender.UNKNOWN
    for g in Gender:
        if g.value == gender_str:
            gender = g
            break

    return PatientRecord(
        patient_id=d.get("patient_id", ""),
        name=d.get("name", ""),
        age=d.get("age", 0),
        gender=gender,
        admission_date=d.get("admission_date", ""),
        discharge_date=d.get("discharge_date"),
        department=d.get("department"),
        ward=d.get("ward"),
        bed_number=d.get("bed_number"),
        attending_physician=d.get("attending_physician"),
        diagnoses=diagnoses,
        procedures=procedures,
        medications=medications,
        nursing_records=nursing_records,
        informed_consents=informed_consents,
        lab_results=lab_results
    )