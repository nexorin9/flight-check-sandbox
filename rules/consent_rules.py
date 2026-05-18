"""
知情同意相关检测规则
检测病历中知情同意相关的缺陷点
"""

from datetime import datetime
from rules.base_rule import Rule, RuleMetadata, RuleResult, RuleCategory, RuleSeverity
from src.models import PatientRecord, InformedConsent, Procedure


# 特殊检查/操作类型，需要额外知情同意
SPECIAL_EXAM_CONSENT_TYPES = [
    "手术知情同意",
    "麻醉知情同意",
    "输血知情同意",
    "有创操作知情同意",
    "特殊检查知情同意",
    "临床试验知情同意",
    "自费项目知情同意",
    "病危病重知情同意",
    "尸检知情同意"
]

# 知情同意缺少时的默认规则
REQUIRED_CONSENT_TYPES_BASED_ON_HOSPITAL = [
    ("手术", "手术知情同意"),
    ("麻醉", "麻醉知情同意"),
    ("输血", "输血知情同意"),
    ("有创", "有创操作知情同意"),
]


class Rule_Consent_Missing(Rule):
    """知情同意缺失检测：检查是否缺少必要的知情同意书"""

    def __init__(self):
        super().__init__(RuleMetadata(
            name="知情同意缺失",
            description="缺少必要的知情同意书",
            category=RuleCategory.CONSENT,
            severity=RuleSeverity.HIGH
        ))

    def _get_required_consents(self, patient_record: PatientRecord) -> list[tuple[str, str]]:
        """根据患者诊疗过程确定需要的知情同意类型"""
        required = []

        # 手术需要手术知情同意和麻醉知情同意
        if patient_record.procedures:
            required.append(("手术", "手术知情同意"))
            required.append(("麻醉", "麻醉知情同意"))

        # 检查用药中是否有输血
        for med in patient_record.medications:
            if med.drug_name and "血" in med.drug_name:
                required.append(("输血", "输血知情同意"))
                break

        # 有创操作（通过关键词判断）
        for proc in patient_record.procedures:
            if proc.procedure_name:
                for kw in ["内镜", "穿刺", "活检", "导管", "引流", "切开", "介入"]:
                    if kw in proc.procedure_name:
                        required.append(("有创操作", "有创操作知情同意"))
                        break

        return required

    def _check_missing_consents(self, patient_record: PatientRecord) -> list[dict]:
        """检测缺失的知情同意"""
        missing = []
        existing_types = {c.consent_type for c in patient_record.informed_consents}

        required = self._get_required_consents(patient_record)

        for reason, consent_type in required:
            if consent_type not in existing_types:
                missing.append({
                    "reason": reason,
                    "consent_type": consent_type
                })

        return missing

    def execute(self, patient_record: PatientRecord) -> RuleResult | None:
        """检测知情同意是否缺失"""
        if not patient_record.informed_consents:
            # 完全没有任何知情同意书
            required = self._get_required_consents(patient_record)
            if not required:
                # 没有需要知情同意的项目，不报错
                return None

            return RuleResult(
                rule_name=self.name,
                rule_description=self.description,
                patient_id=patient_record.patient_id,
                patient_name=patient_record.name,
                category=self.category.value,
                severity=self.severity.value,
                defect_details="该患者无任何知情同意记录，且存在需要知情同意的诊疗项目",
                suggestion="立即补充所有必要的知情同意书，包括手术知情同意、麻醉知情同意等",
                related_records=[f"需要但缺失的知情同意: {r['consent_type']}" for r in self._check_missing_consents(patient_record)]
            )

        missing = self._check_missing_consents(patient_record)
        if not missing:
            return None

        missing_types = [m["consent_type"] for m in missing]
        return RuleResult(
            rule_name=self.name,
            rule_description=self.description,
            patient_id=patient_record.patient_id,
            patient_name=patient_record.name,
            category=self.category.value,
            severity=self.severity.value,
            defect_details=f"缺少以下知情同意书：{', '.join(missing_types)}",
            suggestion="补充缺失的知情同意书，确保每项诊疗操作都有对应的知情同意记录",
            related_records=[f"缺失原因: {m['reason']} - {m['consent_type']}" for m in missing]
        )


class Rule_Consent_Time_Abnormal(Rule):
    """知情同意签署时间异常检测：检查知情同意签署时间是否合理"""

    def __init__(self):
        super().__init__(RuleMetadata(
            name="知情同意时间异常",
            description="知情同意签署时间与诊疗时间不匹配",
            category=RuleCategory.CONSENT,
            severity=RuleSeverity.MEDIUM
        ))

    def _parse_time(self, time_str: str) -> datetime | None:
        """解析时间字符串"""
        if not time_str:
            return None
        formats = [
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d %H:%M",
            "%Y-%m-%d",
        ]
        for fmt in formats:
            try:
                return datetime.strptime(time_str, fmt)
            except ValueError:
                continue
        return None

    def _check_consent_time_issues(self, patient_record: PatientRecord) -> list[dict]:
        """检测知情同意时间异常"""
        issues = []
        admission_time = self._parse_time(patient_record.admission_date)
        discharge_time = self._parse_time(patient_record.discharge_date) if patient_record.discharge_date else None

        for consent in patient_record.informed_consents:
            consent_time = self._parse_time(consent.signing_date)
            if not consent_time:
                continue

            # 检查1：知情同意签署时间早于入院时间
            if admission_time and consent_time < admission_time:
                issues.append({
                    "consent_type": consent.consent_type,
                    "signer": consent.signer,
                    "issue": f"签署时间({consent.signing_date})早于入院时间({patient_record.admission_date})"
                })
                continue

            # 检查2：知情同意签署时间晚于出院时间（手术后补签的正常情况需要结合手术时间判断）
            if discharge_time and consent_time > discharge_time:
                # 如果是手术知情同意且手术在出院前，不算异常（可能是补签）
                is_preop_consent = False
                for proc in patient_record.procedures:
                    proc_time = self._parse_time(proc.procedure_date)
                    if proc_time and proc_time <= discharge_time and consent_time >= proc_time:
                        is_preop_consent = True
                        break
                if not is_preop_consent:
                    issues.append({
                        "consent_type": consent.consent_type,
                        "signer": consent.signer,
                        "issue": f"签署时间({consent.signing_date})晚于出院时间({patient_record.discharge_date})"
                    })
                continue

            # 检查3：手术知情同意签署时间是否在手术之前
            for proc in patient_record.procedures:
                proc_time = self._parse_time(proc.procedure_date)
                if proc_time and consent_time > proc_time:
                    # 手术后的知情同意（允许补签但需要标注）
                    hours_after = (consent_time - proc_time).total_seconds() / 3600
                    if hours_after > 24:
                        issues.append({
                            "consent_type": consent.consent_type,
                            "signer": consent.signer,
                            "issue": f"{proc.procedure_name}的知情同意签署于手术后{int(hours_after)}小时（超过24小时）"
                        })

        return issues

    def execute(self, patient_record: PatientRecord) -> RuleResult | None:
        """检测知情同意时间异常"""
        if not patient_record.informed_consents:
            return None

        issues = self._check_consent_time_issues(patient_record)
        if not issues:
            return None

        return RuleResult(
            rule_name=self.name,
            rule_description=self.description,
            patient_id=patient_record.patient_id,
            patient_name=patient_record.name,
            category=self.category.value,
            severity=self.severity.value,
            defect_details="; ".join([i["issue"] for i in issues[:3]]),
            suggestion="核实知情同意签署时间的准确性，如为补签应注明原因",
            related_records=[f"{i['consent_type']}: {i['issue']}" for i in issues[:3]]
        )


class Rule_Consent_Minor_No_Guardian(Rule):
    """未成年人无监护人签署检测：检查未成年患者是否有监护人签署"""

    # 未成年人年龄上限
    MINOR_AGE_THRESHOLD = 18

    def __init__(self):
        super().__init__(RuleMetadata(
            name="未成年人无监护人签署",
            description="未成年患者知情同意缺少监护人签署",
            category=RuleCategory.CONSENT,
            severity=RuleSeverity.HIGH
        ))

    def _is_minor(self, patient_record: PatientRecord) -> bool:
        """判断是否为未成年患者"""
        return patient_record.age < self.MINOR_AGE_THRESHOLD

    def _check_guardian_consent(self, patient_record: PatientRecord) -> dict | None:
        """检查监护人签署情况"""
        if not self._is_minor(patient_record):
            return None

        has_guardian_consent = False
        guardian_info = None

        for consent in patient_record.informed_consents:
            if consent.is_guardian:
                has_guardian_consent = True
                guardian_info = {
                    "signer": consent.signer,
                    "relationship": consent.relationship
                }
                break

        if not has_guardian_consent:
            return {
                "patient_age": patient_record.age,
                "has_guardian_consent": False
            }

        return None

    def execute(self, patient_record: PatientRecord) -> RuleResult | None:
        """检测未成年人是否缺少监护人签署"""
        if not self._is_minor(patient_record):
            return None

        result = self._check_guardian_consent(patient_record)
        if result is None:
            return None

        return RuleResult(
            rule_name=self.name,
            rule_description=self.description,
            patient_id=patient_record.patient_id,
            patient_name=patient_record.name,
            category=self.category.value,
            severity=self.severity.value,
            defect_details=f"患者年龄{result['patient_age']}岁，属于未成年人，但所有知情同意书均无监护人签署",
            suggestion="未成年患者知情同意必须由监护人签署，若监护人拒绝签署应注明原因并由主管医生确认",
            related_records=[f"患者年龄: {result['patient_age']}岁"]
        )


class Rule_Consent_Special_Exam_Missing(Rule):
    """特殊检查无知情同意检测：检查特殊检查/操作是否缺少知情同意"""

    # 特殊检查/操作关键词
    SPECIAL_EXAM_KEYWORDS = [
        "胃镜", "肠镜", "结肠镜", "支气管镜", "喉镜",
        "穿刺", "活检", "骨髓穿刺",
        "CT", "MRI", "增强CT", "增强MRI", "PET-CT",
        "介入", "导管", "支架",
        "手术", "麻醉",
        "输血", "透析", "放疗", "化疗",
        "自费", "临床试验"
    ]

    def __init__(self):
        super().__init__(RuleMetadata(
            name="特殊检查无知情同意",
            description="特殊检查或操作缺少对应的知情同意书",
            category=RuleCategory.CONSENT,
            severity=RuleSeverity.MEDIUM
        ))

    def _find_special_exams(self, patient_record: PatientRecord) -> list[str]:
        """从诊疗记录中查找特殊检查/操作"""
        special_exams = []
        existing_consents = {c.consent_type for c in patient_record.informed_consents}

        # 从诊断中查找
        for diag in patient_record.diagnoses:
            diag_name = diag.diagnosis_name or ""
            for keyword in self.SPECIAL_EXAM_KEYWORDS:
                if keyword in diag_name and "知情同意" not in diag_name:
                    if not any(kw in diag_name for kw in ["常规", "普通"]):
                        special_exams.append(diag_name)
                    break

        # 从手术/操作中查找
        for proc in patient_record.procedures:
            proc_name = proc.procedure_name or ""
            for keyword in self.SPECIAL_EXAM_KEYWORDS:
                if keyword in proc_name:
                    special_exams.append(proc_name)
                    break

        return list(set(special_exams))

    def _find_missing_special_consents(self, patient_record: PatientRecord) -> list[dict]:
        """检测缺失的特殊检查知情同意"""
        missing = []
        existing_consent_types = {c.consent_type for c in patient_record.informed_consents}

        # 需要知情同意的特殊检查类型
        required_special_consents = {
            "手术": "手术知情同意",
            "麻醉": "麻醉知情同意",
            "输血": "输血知情同意",
            "介入": "有创操作知情同意",
            "CT增强": "特殊检查知情同意",
            "MRI增强": "特殊检查知情同意",
            "PET-CT": "特殊检查知情同意",
            "胃镜": "特殊检查知情同意",
            "肠镜": "特殊检查知情同意",
            "支气管镜": "特殊检查知情同意",
            "穿刺": "有创操作知情同意",
            "活检": "有创操作知情同意",
            "骨髓穿刺": "有创操作知情同意",
            "自费": "自费项目知情同意",
            "临床试验": "临床试验知情同意"
        }

        # 从诊断中检测
        for diag in patient_record.diagnoses:
            diag_name = diag.diagnosis_name or ""
            for keyword, consent_type in required_special_consents.items():
                if keyword in diag_name:
                    if consent_type not in existing_consent_types:
                        missing.append({
                            "item": diag_name,
                            "required_consent": consent_type
                        })

        # 从手术/操作中检测
        for proc in patient_record.procedures:
            proc_name = proc.procedure_name or ""
            for keyword, consent_type in required_special_consents.items():
                if keyword in proc_name:
                    if consent_type not in existing_consent_types:
                        missing.append({
                            "item": proc_name,
                            "required_consent": consent_type
                        })

        # 去重
        seen = set()
        unique_missing = []
        for m in missing:
            key = (m["item"], m["required_consent"])
            if key not in seen:
                seen.add(key)
                unique_missing.append(m)

        return unique_missing

    def execute(self, patient_record: PatientRecord) -> RuleResult | None:
        """检测特殊检查是否缺少知情同意"""
        missing = self._find_missing_special_consents(patient_record)
        if not missing:
            return None

        items = [m["item"] for m in missing]
        consents = [m["required_consent"] for m in missing]

        return RuleResult(
            rule_name=self.name,
            rule_description=self.description,
            patient_id=patient_record.patient_id,
            patient_name=patient_record.name,
            category=self.category.value,
            severity=self.severity.value,
            defect_details=f"以下特殊检查/操作缺少对应知情同意：{', '.join(items)}",
            suggestion="补充特殊检查/操作的知情同意书，确保合规开展诊疗活动",
            related_records=[
                f"缺失知情同意类型: {', '.join(set(consents))}",
                *[f"{m['item']} 需要 {m['required_consent']}" for m in missing[:3]]
            ]
        )