"""
手术记录检测规则
检测病历中手术/操作相关的缺陷点
"""

from rules.base_rule import Rule, RuleMetadata, RuleResult, RuleCategory, RuleSeverity
from src.models import PatientRecord, Procedure


class Rule_Procedure_Missing(Rule):
    """手术记录缺失检测：检查重要手术是否无记录"""

    def __init__(self):
        super().__init__(RuleMetadata(
            name="手术记录缺失",
            description="重要手术操作无相关记录",
            category=RuleCategory.PROCEDURE,
            severity=RuleSeverity.HIGH
        ))

    def execute(self, patient_record: PatientRecord) -> RuleResult | None:
        """检测手术记录是否缺失"""
        # 如果没有手术记录，检查是否应该有必要手术
        if not patient_record.procedures:
            # 检查诊断中是否有需要手术的疾病
            surgery_related_diagnoses = [
                "手术", "切除", "根治", "剖腹", "开胸", "开颅",
                "骨折", "肿瘤", "癌症", "占位", "穿孔", "梗阻"
            ]
            for diag in patient_record.diagnoses:
                if any(kw in diag.diagnosis_name for kw in surgery_related_diagnoses):
                    return RuleResult(
                        rule_name=self.name,
                        rule_description=self.description,
                        patient_id=patient_record.patient_id,
                        patient_name=patient_record.name,
                        category=self.category.value,
                        severity=self.severity.value,
                        defect_details=f"诊断「{diag.diagnosis_name}」通常需要手术治疗，但病历中无手术记录",
                        suggestion="核实患者是否进行了手术，如已手术请补录手术记录，如未手术请在病程记录中说明原因",
                        related_records=[f"相关诊断: {diag.diagnosis_name}"]
                    )

        return None


class Rule_Procedure_Time_Abnormal(Rule):
    """手术时间异常检测：检查手术日期是否合理"""

    def __init__(self):
        super().__init__(RuleMetadata(
            name="手术时间异常",
            description="手术日期与入院/出院日期不匹配",
            category=RuleCategory.PROCEDURE,
            severity=RuleSeverity.MEDIUM
        ))

    def _parse_date(self, date_str: str):
        """解析日期字符串"""
        if not date_str:
            return None
        try:
            from datetime import datetime
            # 支持多种日期格式
            for fmt in ["%Y-%m-%d", "%Y/%m/%d", "%Y年%m月%d日"]:
                try:
                    return datetime.strptime(date_str.replace("/", "-").replace("年", "-").replace("月", "-").replace("日", ""), fmt.replace("/", "-").replace("年", "-").replace("月", "-").replace("日", ""))
                except:
                    continue
            return None
        except:
            return None

    def _days_between(self, date1, date2):
        """计算两天之间天数"""
        if date1 and date2:
            delta = date1 - date2
            return abs(delta.days)
        return None

    def execute(self, patient_record: PatientRecord) -> RuleResult | None:
        """检测手术时间是否异常"""
        if not patient_record.procedures:
            return None

        admission = self._parse_date(patient_record.admission_date)
        discharge = self._parse_date(patient_record.discharge_date) if patient_record.discharge_date else None

        for proc in patient_record.procedures:
            proc_date = self._parse_date(proc.procedure_date)
            if not proc_date:
                continue

            # 检查手术是否在入院之前
            if admission and proc_date < admission:
                return RuleResult(
                    rule_name=self.name,
                    rule_description=self.description,
                    patient_id=patient_record.patient_id,
                    patient_name=patient_record.name,
                    category=self.category.value,
                    severity=self.severity.value,
                    defect_details=f"手术「{proc.procedure_name}」日期{proc.procedure_date}早于入院日期{patient_record.admission_date}",
                    suggestion="核实手术日期，如录入错误请更正，如涉及补录需说明原因",
                    related_records=[f"手术: {proc.procedure_name}", f"手术日期: {proc.procedure_date}"]
                )

            # 检查手术是否在出院之后
            if discharge and proc_date > discharge:
                return RuleResult(
                    rule_name=self.name,
                    rule_description=self.description,
                    patient_id=patient_record.patient_id,
                    patient_name=patient_record.name,
                    category=self.category.value,
                    severity=self.severity.value,
                    defect_details=f"手术「{proc.procedure_name}」日期{proc.procedure_date}晚于出院日期{patient_record.discharge_date}",
                    suggestion="核实手术日期，如出院后补录手术需说明原因及审批流程",
                    related_records=[f"手术: {proc.procedure_name}", f"手术日期: {proc.procedure_date}"]
                )

            # 检查手术时长是否异常（超过12小时或小于5分钟视为异常）
            if proc.duration_minutes:
                if proc.duration_minutes > 720:  # 12小时
                    return RuleResult(
                        rule_name=self.name,
                        rule_description=self.description,
                        patient_id=patient_record.patient_id,
                        patient_name=patient_record.name,
                        category=self.category.value,
                        severity=self.severity.value,
                        defect_details=f"手术「{proc.procedure_name}」时长{proc.duration_minutes}分钟，异常偏长",
                        suggestion="核实手术时长记录是否正确，如有补录需说明原因",
                        related_records=[f"手术: {proc.procedure_name}", f"时长: {proc.duration_minutes}分钟"]
                    )
                elif proc.duration_minutes < 5 and proc.duration_minutes > 0:
                    return RuleResult(
                        rule_name=self.name,
                        rule_description=self.description,
                        patient_id=patient_record.patient_id,
                        patient_name=patient_record.name,
                        category=self.category.value,
                        severity=self.severity.value,
                        defect_details=f"手术「{proc.procedure_name}」时长{proc.duration_minutes}分钟，异常偏短",
                        suggestion="核实手术时长记录是否正确",
                        related_records=[f"手术: {proc.procedure_name}", f"时长: {proc.duration_minutes}分钟"]
                    )

        return None


class Rule_Procedure_Person_Mismatch(Rule):
    """手术人员不符检测：检查手术人员信息是否一致"""

    def __init__(self):
        super().__init__(RuleMetadata(
            name="手术人员不符",
            description="手术记录中的主刀/助手与排班或资质不符",
            category=RuleCategory.PROCEDURE,
            severity=RuleSeverity.MEDIUM
        ))

    def _validate_surgeon(self, surgeon: str, procedure_name: str) -> bool:
        """简单验证主刀医生资质"""
        if not surgeon:
            return False
        # 检查是否有"助手"、"实习"、"进修"等不应该出现在主刀的位置
        invalid_main = ["助手", "实习", "进修", "护士"]
        return not any(inv in surgeon for inv in invalid_main)

    def execute(self, patient_record: PatientRecord) -> RuleResult | None:
        """检测手术人员是否不符"""
        if not patient_record.procedures:
            return None

        for proc in patient_record.procedures:
            # 检查主刀医生是否为空（对于手术是必需的）
            if not proc.surgeon or proc.surgeon.strip() == "":
                return RuleResult(
                    rule_name=self.name,
                    rule_description=self.description,
                    patient_id=patient_record.patient_id,
                    patient_name=patient_record.name,
                    category=self.category.value,
                    severity=self.severity.value,
                    defect_details=f"手术「{proc.procedure_name}」无主刀医生记录",
                    suggestion="补充手术主刀医生信息，如为急诊手术需说明原因",
                    related_records=[f"手术: {proc.procedure_name}"]
                )

            # 检查主刀医生资质标识是否合理
            if not self._validate_surgeon(proc.surgeon, proc.procedure_name):
                return RuleResult(
                    rule_name=self.name,
                    rule_description=self.description,
                    patient_id=patient_record.patient_id,
                    patient_name=patient_record.name,
                    category=self.category.value,
                    severity=self.severity.value,
                    defect_details=f"手术「{proc.procedure_name}」主刀医生「{proc.surgeon}」信息异常",
                    suggestion="核实主刀医生信息，如为联合手术需说明主次关系",
                    related_records=[f"手术: {proc.procedure_name}", f"主刀: {proc.surgeon}"]
                )

            # 检查助手数量是否与手术难度匹配（简化逻辑）
            assistants = proc.assistant.split("、") if proc.assistant else []
            if len(assistants) > 3:
                return RuleResult(
                    rule_name=self.name,
                    rule_description=self.description,
                    patient_id=patient_record.patient_id,
                    patient_name=patient_record.name,
                    category=self.category.value,
                    severity=self.severity.value,
                    defect_details=f"手术「{proc.procedure_name}」助手数量过多（{len(assistants)}人），需核实",
                    suggestion="核实助手信息，确保手术团队配置合理",
                    related_records=[f"手术: {proc.procedure_name}", f"助手: {proc.assistant}"]
                )

        return None


class Rule_Procedure_Postop_Missing(Rule):
    """术后记录缺失检测：检查手术后是否有相应术后记录"""

    def __init__(self):
        super().__init__(RuleMetadata(
            name="术后记录缺失",
            description="手术后缺少术后记录或手术记录无术后备注",
            category=RuleCategory.PROCEDURE,
            severity=RuleSeverity.MEDIUM
        ))

    def _has_postop_record(self, procedure: Procedure, nursing_records: list) -> bool:
        """检查是否有术后相关护理记录"""
        # 术后护理记录关键词
        postop_keywords = [
            "术后", "手术后", "全麻后", "腰麻后", "硬膜外后",
            "清醒", "安返病房", "术毕", "手术结束"
        ]
        for record in nursing_records:
            if any(kw in record.content for kw in postop_keywords):
                return True
        return False

    def execute(self, patient_record: PatientRecord) -> RuleResult | None:
        """检测术后记录是否缺失"""
        if not patient_record.procedures:
            return None

        for proc in patient_record.procedures:
            # 检查手术记录本身的术后备注
            if not proc.postop_notes or proc.postop_notes.strip() == "":
                # 检查护理记录中是否有术后记录
                if not self._has_postop_record(proc, patient_record.nursing_records):
                    return RuleResult(
                        rule_name=self.name,
                        rule_description=self.description,
                        patient_id=patient_record.patient_id,
                        patient_name=patient_record.name,
                        category=self.category.value,
                        severity=self.severity.value,
                        defect_details=f"手术「{proc.procedure_name}」无术后记录或术后备注",
                        suggestion="补充术后记录，包括患者术后状态、生命体征返回情况等",
                        related_records=[f"手术: {proc.procedure_name}"]
                    )

            # 检查麻醉医生是否记录
            if not proc.anesthesiologist or proc.anesthesiologist.strip() == "":
                return RuleResult(
                    rule_name=self.name,
                    rule_description=self.description,
                    patient_id=patient_record.patient_id,
                    patient_name=patient_record.name,
                    category=self.category.value,
                    severity=self.severity.value,
                    defect_details=f"手术「{proc.procedure_name}」无麻醉医生记录",
                    suggestion="补充麻醉医生信息，确保麻醉记录完整",
                    related_records=[f"手术: {proc.procedure_name}"]
                )

        return None