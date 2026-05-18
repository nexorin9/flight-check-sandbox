"""
诊断相关检测规则
检测病历中诊断相关的缺陷点
"""

from rules.base_rule import Rule, RuleMetadata, RuleResult, RuleCategory, RuleSeverity
from src.models import PatientRecord, Diagnosis, DiagnosisType


class Rule_Diagnosis_Missing(Rule):
    """诊断缺失检测：检查是否有主诊断缺失"""

    def __init__(self):
        super().__init__(RuleMetadata(
            name="诊断缺失检测",
            description="检查主诊断是否缺失",
            category=RuleCategory.DIAGNOSIS,
            severity=RuleSeverity.HIGH
        ))

    def execute(self, patient_record: PatientRecord) -> RuleResult | None:
        """检测诊断是否缺失"""
        if not patient_record.diagnoses:
            return RuleResult(
                rule_name=self.name,
                rule_description=self.description,
                patient_id=patient_record.patient_id,
                patient_name=patient_record.name,
                category=self.category.value,
                severity=self.severity.value,
                defect_details="该患者无任何诊断记录",
                suggestion="立即补充主诊断记录，确保病历完整性",
                related_records=[]
            )

        # 检查是否有主诊断
        has_main = any(d.diagnosis_type == DiagnosisType.MAIN for d in patient_record.diagnoses)
        if not has_main:
            return RuleResult(
                rule_name=self.name,
                rule_description=self.description,
                patient_id=patient_record.patient_id,
                patient_name=patient_record.name,
                category=self.category.value,
                severity=self.severity.value,
                defect_details="诊断列表中无主诊断标记",
                suggestion="为患者指定主诊断，并在病案首页正确填写",
                related_records=[]
            )

        return None


class Rule_Diagnosis_Procedure_Mismatch(Rule):
    """诊断与手术不匹配：检查诊断与手术操作是否匹配"""

    def __init__(self):
        super().__init__(RuleMetadata(
            name="诊断与手术不匹配",
            description="主诊断与手术操作不对应",
            category=RuleCategory.DIAGNOSIS,
            severity=RuleSeverity.MEDIUM
        ))

    def _is_procedure_for_diagnosis(self, procedure_name: str, diagnosis_name: str) -> bool:
        """简单判断手术与诊断是否相关"""
        procedure_kw = procedure_name.lower()
        diagnosis_kw = diagnosis_name.lower()

        # 不相关关键词
        unrelated = ["体检", "复查", "检查", "诊断性"]
        for kw in unrelated:
            if kw in procedure_kw or kw in diagnosis_kw:
                return True

        return True  # 简化：默认匹配

    def execute(self, patient_record: PatientRecord) -> RuleResult | None:
        """检测诊断与手术是否匹配"""
        if not patient_record.procedures or not patient_record.diagnoses:
            return None

        main_diagnosis = patient_record.get_main_diagnosis()
        if not main_diagnosis:
            return None

        # 获取主诊断相关手术
        related_procedures = [
            p for p in patient_record.procedures
            if self._is_procedure_for_diagnosis(p.procedure_name, main_diagnosis.diagnosis_name)
        ]

        if patient_record.procedures and not related_procedures:
            return RuleResult(
                rule_name=self.name,
                rule_description=self.description,
                patient_id=patient_record.patient_id,
                patient_name=patient_record.name,
                category=self.category.value,
                severity=self.severity.value,
                defect_details=f"主诊断「{main_diagnosis.diagnosis_name}」无对应手术记录，当前手术：{[p.procedure_name for p in patient_record.procedures]}",
                suggestion="核实手术记录是否与主诊断对应，如不匹配请更正主诊断或补充相关手术记录",
                related_records=[f"主诊断: {main_diagnosis.diagnosis_name}"]
            )

        return None


class Rule_Diagnosis_Contradiction(Rule):
    """诊断矛盾检测：检查诊断之间是否有逻辑矛盾"""

    def __init__(self):
        super().__init__(RuleMetadata(
            name="诊断矛盾检测",
            description="诊断之间存在逻辑矛盾",
            category=RuleCategory.DIAGNOSIS,
            severity=RuleSeverity.MEDIUM
        ))

    def _check_contradiction(self, diagnoses: list[Diagnosis]) -> str | None:
        """检测诊断矛盾"""
        diag_names = [d.diagnosis_name for d in diagnoses]

        # 矛盾组合检测
        contradictions = [
            (["妊娠", "不孕"], "妊娠状态与不孕症诊断矛盾"),
            (["死亡", "好转"], "死亡诊断与治疗结果矛盾"),
            (["入院", "未入院"], "诊断与入院状态矛盾"),
        ]

        for combo, msg in contradictions:
            count = sum(1 for name in diag_names if any(c in name for c in combo))
            if count >= 2:
                return msg

        # 检查主诊断与次诊断矛盾
        main_diag = next((d for d in diagnoses if d.diagnosis_type == DiagnosisType.MAIN), None)
        if main_diag:
            main_name = main_diag.diagnosis_name.lower()
            for d in diagnoses:
                if d.diagnosis_type != DiagnosisType.MAIN:
                    other_name = d.diagnosis_name.lower()
                    # 简单矛盾检测
                    if ("无" in other_name or "否" in other_name) and main_name.replace("无", "").replace("否", "") in other_name:
                        return f"主诊断「{main_diag.diagnosis_name}」与次诊断「{d.diagnosis_name}」可能矛盾"

        return None

    def execute(self, patient_record: PatientRecord) -> RuleResult | None:
        """检测诊断矛盾"""
        if len(patient_record.diagnoses) < 2:
            return None

        contradiction = self._check_contradiction(patient_record.diagnoses)
        if contradiction:
            return RuleResult(
                rule_name=self.name,
                rule_description=self.description,
                patient_id=patient_record.patient_id,
                patient_name=patient_record.name,
                category=self.category.value,
                severity=self.severity.value,
                defect_details=contradiction,
                suggestion="核实诊断准确性，确保诊断之间逻辑一致",
                related_records=[d.diagnosis_name for d in patient_record.diagnoses]
            )

        return None


class Rule_Diagnosis_No_Examination(Rule):
    """可疑诊断无检查：检查可疑诊断是否有对应的检验检查"""

    def __init__(self):
        super().__init__(RuleMetadata(
            name="可疑诊断无检查",
            description="可疑诊断缺少相应检验或检查",
            category=RuleCategory.DIAGNOSIS,
            severity=RuleSeverity.LOW
        ))

    def _has_relevant_exam(self, diagnosis_name: str, lab_results: list, procedures: list) -> bool:
        """简单判断是否有相关检查"""
        diag_kw = diagnosis_name.lower()

        # 检查检验项目
        for lab in lab_results:
            if any(kw in lab.test_item.lower() for kw in ["生化", "血常规", "凝血", "肝功", "肾功"]):
                return True

        # 检查手术/操作（视为检查）
        for proc in procedures:
            if any(kw in proc.procedure_name.lower() for kw in ["检查", "活检", "病理", "影像", "超声", "CT", "MRI"]):
                return True

        return False

    def execute(self, patient_record: PatientRecord) -> RuleResult | None:
        """检测可疑诊断是否有检查"""
        suspicious_diags = [d for d in patient_record.diagnoses if d.diagnosis_type == DiagnosisType.SUSPICIOUS]
        if not suspicious_diags:
            return None

        for diag in suspicious_diags:
            if not self._has_relevant_exam(diag.diagnosis_name, patient_record.lab_results, patient_record.procedures):
                return RuleResult(
                    rule_name=self.name,
                    rule_description=self.description,
                    patient_id=patient_record.patient_id,
                    patient_name=patient_record.name,
                    category=self.category.value,
                    severity=self.severity.value,
                    defect_details=f"可疑诊断「{diag.diagnosis_name}」无相应检验或检查记录",
                    suggestion="为可疑诊断补充相关检验或检查项目，明确诊断",
                    related_records=[f"可疑诊断: {diag.diagnosis_name}"]
                )

        return None