"""
病案首页检测规则
检测病案首页中的常见问题：必填字段缺失、ICD编码错误、入出院诊断不一致、住院天数异常
"""

from datetime import datetime
from typing import Optional

from rules.base_rule import Rule, RuleMetadata, RuleResult, RuleCategory, RuleSeverity
from src.models import PatientRecord, DiagnosisType


class Rule_Frontpage_Required_Missing(Rule):
    """必填字段缺失检测 - 检查病案首页必填字段是否完整"""

    def __init__(self):
        super().__init__(RuleMetadata(
            name="病案首页必填字段缺失",
            description="检测病案首页必填字段是否完整",
            category=RuleCategory.FRONTPAGE,
            severity=RuleSeverity.HIGH
        ))

    def execute(self, patient_record: PatientRecord) -> RuleResult | None:
        """执行必填字段检测"""
        missing_fields = []

        # 检查基础字段
        if not patient_record.patient_id:
            missing_fields.append("patient_id（患者ID）")
        if not patient_record.name:
            missing_fields.append("name（姓名）")
        if patient_record.age is None or patient_record.age < 0:
            missing_fields.append("age（年龄）")
        if not patient_record.gender:
            missing_fields.append("gender（性别）")
        if not patient_record.admission_date:
            missing_fields.append("admission_date（入院日期）")
        if not patient_record.discharge_date:
            missing_fields.append("discharge_date（出院日期）")

        # 检查诊断信息
        if not patient_record.diagnoses:
            missing_fields.append("diagnoses（无诊断记录）")
        else:
            # 检查主诊断
            main_diag = next((d for d in patient_record.diagnoses if d.diagnosis_type == DiagnosisType.MAIN), None)
            if not main_diag:
                missing_fields.append("main_diagnosis（无主诊断）")
            # 检查入院诊断编码
            has_admission_diag = any(d.icd_code for d in patient_record.diagnoses)
            if not has_admission_diag:
                missing_fields.append("admission_diagnosis（无入院诊断编码）")

        if not missing_fields:
            return None

        return RuleResult(
            rule_name=self.name,
            rule_description=self.description,
            patient_id=patient_record.patient_id,
            patient_name=patient_record.name,
            category=self.category.value,
            severity=self.severity.value,
            defect_details=f"病案首页必填字段缺失: {', '.join(missing_fields)}",
            suggestion=f"请补充以下必填字段: {', '.join(missing_fields)}",
            related_records=[]
        )


class Rule_Frontpage_ICD_Error(Rule):
    """ICD编码错误检测 - 检查诊断编码是否合法"""

    def __init__(self):
        super().__init__(RuleMetadata(
            name="ICD编码错误",
            description="检测ICD编码是否正确",
            category=RuleCategory.FRONTPAGE,
            severity=RuleSeverity.MEDIUM
        ))
        # ICD-10常用编码前缀（简化验证）
        self.valid_chapters = [
            'A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J',
            'K', 'L', 'M', 'N', 'O', 'P', 'Q', 'R', 'S', 'T', 'V', 'W', 'X', 'Y', 'Z'
        ]

    def execute(self, patient_record: PatientRecord) -> RuleResult | None:
        """执行ICD编码检测"""
        if not patient_record.diagnoses:
            return None

        errors = []
        for diag in patient_record.diagnoses:
            if not diag.icd_code:
                errors.append(f"诊断 '{diag.diagnosis_name}' 缺少编码")
                continue

            code = diag.icd_code.strip().upper()

            # 检查编码格式（至少应该是字母开头）
            if not code[0].isalpha():
                errors.append(f"诊断编码 '{code}' 格式错误（应以字母开头）")
                continue

            # 检查章节是否有效
            if code[0] not in self.valid_chapters:
                errors.append(f"诊断编码 '{code}' 无效（不是有效的ICD-10章节）")

            # 检查编码长度（简单验证）
            if len(code) < 3:
                errors.append(f"诊断编码 '{code}' 过短（应至少3位）")

        if not errors:
            return None

        return RuleResult(
            rule_name=self.name,
            rule_description=self.description,
            patient_id=patient_record.patient_id,
            patient_name=patient_record.name,
            category=self.category.value,
            severity=self.severity.value,
            defect_details="; ".join(errors),
            suggestion="请核对诊断编码，确保符合ICD-10编码规范",
            related_records=[f"诊断: {d.diagnosis_name}({d.icd_code})" for d in patient_record.diagnoses if d.icd_code]
        )


class Rule_Frontpage_Diagnosis_Inconsistent(Rule):
    """入出院诊断不一致检测 - 检查入院诊断与出院诊断是否匹配"""

    def __init__(self):
        super().__init__(RuleMetadata(
            name="入出院诊断不一致",
            description="检测入出院诊断是否一致",
            category=RuleCategory.FRONTPAGE,
            severity=RuleSeverity.HIGH
        ))
        # 常见急性病关键词
        self.acute_conditions = ['急性', '阑尾炎', '胆囊炎', '肺炎', '胃肠炎', '肝炎', '胰腺炎']
        # 常见慢性病关键词
        self.chronic_conditions = ['慢性', '糖尿病', '高血压', '冠心病', '慢阻肺', '慢性肾病']

    def execute(self, patient_record: PatientRecord) -> RuleResult | None:
        """执行入出院诊断一致性检测"""
        if not patient_record.diagnoses or len(patient_record.diagnoses) < 2:
            return None

        inconsistencies = []

        # 解析日期计算住院天数
        stay_days = 0
        if patient_record.admission_date and patient_record.discharge_date:
            try:
                adm = datetime.strptime(patient_record.admission_date, "%Y-%m-%d")
                dis = datetime.strptime(patient_record.discharge_date, "%Y-%m-%d")
                stay_days = (dis - adm).days
            except:
                pass

        for diag in patient_record.diagnoses:
            if not diag.icd_code or not diag.diagnosis_name:
                continue

            desc = diag.diagnosis_name

            # 如果是急性诊断但住院天数过长
            is_acute = any(keyword in desc for keyword in self.acute_conditions)
            if is_acute and stay_days > 30:
                inconsistencies.append(
                    f"急性诊断 '{desc}' 对应住院天数过长({stay_days}天)，可能存在入出院诊断不一致"
                )

            # 检查主诊断与入院诊断是否匹配（简化逻辑）
            if diag.diagnosis_type == DiagnosisType.MAIN and any(keyword in desc for keyword in self.chronic_conditions):
                # 慢性病主诊断且住院时间很短（小于3天）可能有出入院诊断问题
                if 0 < stay_days < 3:
                    inconsistencies.append(
                        f"慢性病 '{desc}' 住院仅{stay_days}天，住院时间过短，请核实是否为入出院诊断一致"
                    )

        if not inconsistencies:
            return None

        return RuleResult(
            rule_name=self.name,
            rule_description=self.description,
            patient_id=patient_record.patient_id,
            patient_name=patient_record.name,
            category=self.category.value,
            severity=self.severity.value,
            defect_details="; ".join(inconsistencies),
            suggestion="请核对入出院诊断的一致性，确保诊断编码与实际病情匹配",
            related_records=[d.diagnosis_name for d in patient_record.diagnoses]
        )


class Rule_Frontpage_Stay_Days_Abnormal(Rule):
    """住院天数异常检测 - 检查住院天数是否在合理范围内"""

    def __init__(self):
        super().__init__(RuleMetadata(
            name="住院天数异常",
            description="检测住院天数是否异常",
            category=RuleCategory.FRONTPAGE,
            severity=RuleSeverity.MEDIUM
        ))
        # 常见手术的标准住院天数
        self.standard_stay = {
            '阑尾切除术': 7,
            '胆囊切除术': 10,
            '胃切除术': 14,
            '结肠切除术': 14,
            '乳腺切除术': 7,
            '子宫切除术': 10,
            '剖宫产': 7,
            '骨折复位': 14,
            '关节置换': 21,
        }

    def execute(self, patient_record: PatientRecord) -> RuleResult | None:
        """执行住院天数异常检测"""
        if not patient_record.admission_date or not patient_record.discharge_date:
            return None

        try:
            adm = datetime.strptime(patient_record.admission_date, "%Y-%m-%d")
            dis = datetime.strptime(patient_record.discharge_date, "%Y-%m-%d")
            stay_days = (dis - adm).days
        except:
            return None

        # 检查住院天数异常
        abnormalities = []

        # 住院天数过短
        if stay_days < 1:
            abnormalities.append("住院天数异常：少于1天")
        elif stay_days == 1:
            abnormalities.append("住院天数异常：仅1天，可能存在问题")

        # 住院天数过长（超过90天视为异常）
        if stay_days > 90:
            abnormalities.append(f"住院天数异常：{stay_days}天（超过90天阈值）")

        # 根据手术类型检查住院天数
        if patient_record.procedures:
            for proc in patient_record.procedures:
                if proc.procedure_name in self.standard_stay:
                    expected_days = self.standard_stay[proc.procedure_name]
                    if stay_days > expected_days * 2:
                        abnormalities.append(
                            f"{proc.procedure_name}标准住院天数约{expected_days}天，实际住院{stay_days}天，明显偏长"
                        )

        # 无手术但住院超过30天
        if not patient_record.procedures and stay_days > 30:
            abnormalities.append(f"无手术记录但住院{stay_days}天，超过常规上限（30天）")

        if not abnormalities:
            return None

        return RuleResult(
            rule_name=self.name,
            rule_description=self.description,
            patient_id=patient_record.patient_id,
            patient_name=patient_record.name,
            category=self.category.value,
            severity=self.severity.value,
            defect_details="; ".join(abnormalities),
            suggestion="请核实住院天数记录，如确实住院时间较长请提供说明",
            related_records=[f"入院: {patient_record.admission_date}, 出院: {patient_record.discharge_date}"]
        )