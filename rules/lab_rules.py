"""
检验结果检测规则
检测病历中检验结果相关的缺陷点
"""

from rules.base_rule import Rule, RuleMetadata, RuleResult, RuleCategory, RuleSeverity
from src.models import PatientRecord, LabResult


class Rule_Lab_Abnormal_No_Action(Rule):
    """异常值无处理检测：检查异常检验值是否有对应的临床处理"""

    # 常见异常检验项目关键词映射
    ABNORMAL_ITEMS = {
        "血糖": ["GLU", "血糖", "餐后血糖", "空腹血糖"],
        "血红蛋白": ["Hb", "血红蛋白"],
        "血小板": ["PLT", "血小板"],
        "白细胞": ["WBC", "白细胞", "血常规"],
        "肝功能": ["ALT", "AST", "肝功能", "转氨酶"],
        "肾功能": ["Cr", "BUN", "肾功能", "肌酐", "尿素氮"],
        "凝血功能": ["PT", "APTT", "凝血", "INR"],
        "电解质": ["K", "Na", "Cl", "电解质", "钾", "钠", "氯"],
        "心肌酶": ["CK", "CK-MB", "肌钙蛋白", "心肌酶"],
    }

    def __init__(self):
        super().__init__(RuleMetadata(
            name="异常值无处理",
            description="异常检验值缺少临床处理",
            category=RuleCategory.LAB,
            severity=RuleSeverity.HIGH
        ))

    def _is_abnormal_item(self, test_item: str) -> bool:
        """判断是否为常见需处理异常项"""
        test_lower = test_item.lower()
        return any(
            kw in test_lower
            for item_kws in self.ABNORMAL_ITEMS.values()
            for kw in item_kws
        )

    def _has_clinical_action(self, lab_result: LabResult, nursing_records: list) -> bool:
        """检查是否有临床处理记录"""
        # 简单判断：有临床处理字段且非空
        if lab_result.clinical_action and lab_result.clinical_action.strip():
            return True

        # 检查护理记录中是否有相关处理
        action_keywords = ["复查", "复测", "请复", "密切监测", "予告", "联系", "处理", "治疗"]
        for record in nursing_records:
            if any(kw in record.content for kw in action_keywords):
                return True

        return False

    def execute(self, patient_record: PatientRecord) -> RuleResult | None:
        """检测异常检验值是否无处理"""
        if not patient_record.lab_results:
            return None

        for lab in patient_record.lab_results:
            if not lab.is_abnormal:
                continue

            # 只关注常见异常项
            if not self._is_abnormal_item(lab.test_item):
                continue

            # 检查是否有处理
            if not self._has_clinical_action(lab, patient_record.nursing_records):
                return RuleResult(
                    rule_name=self.name,
                    rule_description=self.description,
                    patient_id=patient_record.patient_id,
                    patient_name=patient_record.name,
                    category=self.category.value,
                    severity=self.severity.value,
                    defect_details=f"检验项目「{lab.test_item}」值为异常（{lab.test_value} {lab.unit}），但无临床处理记录",
                    suggestion="立即查看患者，补充异常值的临床处理措施，并在病程记录中体现",
                    related_records=[f"检验结果: {lab.test_item}={lab.test_value}{lab.unit}, 参考值: {lab.reference_range}"]
                )

        return None


class Rule_Lab_Diagnosis_Mismatch(Rule):
    """检验与诊断不符检测：检查检验项目与诊断是否匹配"""

    # 检验项目与常见诊断的对应关系
    DIAGNOSIS_LAB_MAP = {
        "糖尿病": ["血糖", "GLU", "糖化血红蛋白", "HbA1c"],
        "高血压": ["血脂", "血糖", "肾功能"],
        "冠心病": ["血脂", "血糖", "心肌酶", "心电图"],
        "肺炎": ["血常规", "C反应蛋白", "降钙素原", "PCT"],
        "肝炎": ["肝功能", "ALT", "AST", "乙肝", "丙肝"],
        "肾炎": ["肾功能", "尿常规", "Cr", "BUN"],
        "贫血": ["血常规", "Hb", "铁蛋白", "叶酸", "维生素B12"],
        "骨折": ["血常规", "钙", "磷", "骨密度"],
        "肿瘤": ["肿瘤标志物", "AFP", "CEA", "CA199"],
    }

    def __init__(self):
        super().__init__(RuleMetadata(
            name="检验与诊断不符",
            description="检验项目与诊断不匹配",
            category=RuleCategory.LAB,
            severity=RuleSeverity.MEDIUM
        ))

    def _get_expected_labs(self, diagnosis_name: str) -> list[str]:
        """获取诊断期望的检验项目关键词"""
        diag_lower = diagnosis_name.lower()
        expected = []

        for diag_key, lab_keys in self.DIAGNOSIS_LAB_MAP.items():
            if diag_key in diag_lower:
                expected.extend(lab_keys)

        return list(set(expected))

    def _has_relevant_lab(self, diagnosis_name: str, lab_results: list[LabResult]) -> bool:
        """检查是否有相关检验"""
        expected = self._get_expected_labs(diagnosis_name)
        if not expected:
            return True  # 无法确定期望时跳过

        for lab in lab_results:
            lab_lower = lab.test_item.lower()
            if any(exp in lab_lower for exp in expected):
                return True

        return False

    def execute(self, patient_record: PatientRecord) -> RuleResult | None:
        """检测检验与诊断是否匹配"""
        if not patient_record.diagnoses or not patient_record.lab_results:
            return None

        # 获取主诊断
        main_diag = patient_record.get_main_diagnosis()
        if not main_diag:
            return None

        # 检查主诊断是否有对应检验
        if not self._has_relevant_lab(main_diag.diagnosis_name, patient_record.lab_results):
            expected = self._get_expected_labs(main_diag.diagnosis_name)
            existing = [lab.test_item for lab in patient_record.lab_results]

            return RuleResult(
                rule_name=self.name,
                rule_description=self.description,
                patient_id=patient_record.patient_id,
                patient_name=patient_record.name,
                category=self.category.value,
                severity=self.severity.value,
                defect_details=f"主诊断「{main_diag.diagnosis_name}」缺少相关检验，当前检验：{existing}",
                suggestion=f"建议补充检验项目：{[e for e in expected if e not in str(existing)]}",
                related_records=[f"主诊断: {main_diag.diagnosis_name}"]
            )

        return None


class Rule_Lab_Report_Missing(Rule):
    """检验报告缺失检测：检查关键检验是否缺失"""

    # 住院患者常见必查检验项目
    REQUIRED_LABS = [
        "血常规",
        "尿常规",
        "便常规",
        "生化",
        "肝功能",
        "肾功能",
        "电解质",
        "凝血",
        "血糖",
    ]

    def __init__(self):
        super().__init__(RuleMetadata(
            name="检验报告缺失",
            description="缺少必要的检验报告",
            category=RuleCategory.LAB,
            severity=RuleSeverity.MEDIUM
        ))

    def _is_required_lab(self, test_item: str) -> bool:
        """判断是否为必查项目"""
        test_lower = test_item.lower()
        return any(req in test_lower for req in ["血常规", "尿常规", "便常规", "生化", "肝功能", "肾功能", "电解质", "凝血", "血糖"])

    def execute(self, patient_record: PatientRecord) -> RuleResult | None:
        """检测是否缺少必要检验报告"""
        if not patient_record.lab_results:
            # 无任何检验记录
            return RuleResult(
                rule_name=self.name,
                rule_description=self.description,
                patient_id=patient_record.patient_id,
                patient_name=patient_record.name,
                category=self.category.value,
                severity=self.severity.value,
                defect_details="该患者无任何检验报告记录",
                suggestion="立即补充住院期间必要检验报告，包括血常规、尿常规、生化等基础项目",
                related_records=[]
            )

        # 检查是否有必查项目
        existing_items = [lab.test_item for lab in patient_record.lab_results]
        missing_required = []

        for req in self.REQUIRED_LABS:
            if not any(req in item for item in existing_items):
                missing_required.append(req)

        # 如果缺少超过2项必查项目才报告
        if len(missing_required) >= 2:
            return RuleResult(
                rule_name=self.name,
                rule_description=self.description,
                patient_id=patient_record.patient_id,
                patient_name=patient_record.name,
                category=self.category.value,
                severity=self.severity.value,
                defect_details=f"缺少以下必查检验项目：{missing_required}",
                suggestion="立即补充缺失的检验项目，确保住院期间检验完整性",
                related_records=[f"现有检验: {existing_items}"]
            )

        return None