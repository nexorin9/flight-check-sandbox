"""
用药相关检测规则
检测病历中用药相关的缺陷点
"""

import re
from rules.base_rule import Rule, RuleMetadata, RuleResult, RuleCategory, RuleSeverity
from src.models import PatientRecord, Medication


class Rule_Medication_No_Indication(Rule):
    """用药无适应证检测：检查药物是否有用药指征"""

    # 常见症状/疾病关键词（用于推断适应证）
    SYMPTOM_KEYWORDS = [
        "疼痛", "发热", "感染", "炎症", "高血压", "糖尿病", "冠心病",
        "恶心", "呕吐", "腹泻", "便秘", "头晕", "头痛", "失眠", "焦虑",
        "胃炎", "肝炎", "肺炎", "支气管炎", "肾炎", "心律失常", "心衰",
        "血栓", "栓塞", "出血", "贫血", "肿瘤", "癌症", "转移",
        "风湿", "关节炎", "骨质疏松", "骨折", "外伤", "手术",
    ]

    # 药物与疾病对应关系（用于验证适应证合理性）
    DRUG_DIAGNOSIS_MAP = {
        "胰岛素": ["糖尿病", "高血糖"],
        "二甲双胍": ["糖尿病", "高血糖"],
        "拜糖平": ["糖尿病"],
        "格列齐特": ["糖尿病"],
        "硝苯地平": ["高血压", "心绞痛"],
        "氨氯地平": ["高血压"],
        "贝那普利": ["高血压", "心衰"],
        "氯吡格雷": ["冠心病", "血栓"],
        "阿司匹林": ["冠心病", "血栓"],
        "他汀": ["冠心病", "高血脂"],
        "头孢": ["感染", "肺炎", "支气管炎"],
        "阿莫西林": ["感染"],
        "阿奇霉素": ["感染"],
        "左氧氟沙星": ["感染", "肺炎"],
        "奥美拉唑": ["胃炎", "胃溃疡"],
        "泮托拉唑": ["胃炎", "胃溃疡"],
        "兰索拉唑": ["胃炎", "胃溃疡"],
        "蒙脱石散": ["腹泻", "肠炎"],
        "布洛芬": ["疼痛", "发热", "关节炎"],
        "对乙酰氨基酚": ["发热", "疼痛"],
        "柴胡": ["发热"],
        "曲马多": ["疼痛"],
        "吗啡": ["疼痛"],
        "华法林": ["血栓", "心房颤动"],
        "地高辛": ["心衰", "心律失常"],
    }

    def __init__(self):
        super().__init__(RuleMetadata(
            name="用药无适应证",
            description="药物缺少适应证记录",
            category=RuleCategory.MEDICATION,
            severity=RuleSeverity.HIGH
        ))

    def _has_indication_for_diagnosis(self, medication: Medication, diagnoses: list) -> bool:
        """检查药物适应证是否与诊断相关"""
        if not medication.indication:
            return False

        indication_lower = medication.indication.lower()

        # 检查诊断列表
        for diag in diagnoses:
            diag_name_lower = diag.diagnosis_name.lower()
            # 诊断名是否出现在适应证描述中
            if diag.diagnosis_name in medication.indication:
                return True
            # 适应证关键词是否与诊断相关
            for keyword in self.SYMPTOM_KEYWORDS:
                if keyword in indication_lower and keyword in diag_name_lower:
                    return True

        # 检查药物-诊断对应关系
        for drug_key, diag_list in self.DRUG_DIAGNOSIS_MAP.items():
            if drug_key in medication.drug_name.lower():
                for diag_name in diag_list:
                    if diag_name in indication_lower or diag_name in diag_name_lower:
                        return True

        return False

    def _infer_indication_from_diagnosis(self, medication: Medication, diagnoses: list) -> str | None:
        """尝试从诊断推断可能的适应证"""
        drug_lower = medication.drug_name.lower()

        # 使用类级别的药物-诊断映射
        for drug_key, diag_list in self.DRUG_DIAGNOSIS_MAP.items():
            if drug_key in drug_lower:
                for diag in diagnoses:
                    for diag_key in diag_list:
                        if diag_key in diag.diagnosis_name:
                            return diag.diagnosis_name
        return None

    def execute(self, patient_record: PatientRecord) -> RuleResult | None:
        """检测用药是否无适应证"""
        if not patient_record.medications:
            return None

        if not patient_record.diagnoses:
            # 无诊断时，所有用药都视为无适应证
            for med in patient_record.medications:
                if med.indication:
                    continue  # 有适应证记录，跳过
                return RuleResult(
                    rule_name=self.name,
                    rule_description=self.description,
                    patient_id=patient_record.patient_id,
                    patient_name=patient_record.name,
                    category=self.category.value,
                    severity=self.severity.value,
                    defect_details=f"药物「{med.drug_name}」无处方适应证记录，且病历无诊断",
                    suggestion="为该药物补充适应证记录，或在诊断中明确用药目的",
                    related_records=[f"药物: {med.drug_name}"]
                )
            return None

        # 检查每个药物的适应证
        for med in patient_record.medications:
            # 如果有适应证，检查是否与诊断相关
            if med.indication:
                if not self._has_indication_for_diagnosis(med, patient_record.diagnoses):
                    # 适应证存在但与诊断不匹配
                    inferred = self._infer_indication_from_diagnosis(med, patient_record.diagnoses)
                    if inferred:
                        return RuleResult(
                            rule_name=self.name,
                            rule_description=self.description,
                            patient_id=patient_record.patient_id,
                            patient_name=patient_record.name,
                            category=self.category.value,
                            severity=self.severity.value,
                            defect_details=f"药物「{med.drug_name}」适应证「{med.indication}」与实际诊断不匹配，可能为错误用药",
                            suggestion=f"核实该药物的适应证，如「{inferred}」患者使用此药物，应更正适应证记录",
                            related_records=[f"药物: {med.drug_name}", f"适应证: {med.indication}"]
                        )
            else:
                # 无适应证记录，尝试推断
                inferred = self._infer_indication_from_diagnosis(med, patient_record.diagnoses)
                if inferred:
                    return RuleResult(
                        rule_name=self.name,
                        rule_description=self.description,
                        patient_id=patient_record.patient_id,
                        patient_name=patient_record.name,
                        category=self.category.value,
                        severity=self.severity.value,
                        defect_details=f"药物「{med.drug_name}」无处方适应证记录，根据诊断「{inferred}」推断可能有用药指征",
                        suggestion=f"为该药物补充适应证记录，注明针对「{inferred}」的用药目的",
                        related_records=[f"药物: {med.drug_name}", f"推断适应证: {inferred}"]
                    )
                else:
                    return RuleResult(
                        rule_name=self.name,
                        rule_description=self.description,
                        patient_id=patient_record.patient_id,
                        patient_name=patient_record.name,
                        category=self.category.value,
                        severity=self.severity.value,
                        defect_details=f"药物「{med.drug_name}」无处方适应证记录，且无法从诊断推断用药目的",
                        suggestion="为该药物补充适应证记录，或在病程记录中说明用药原因",
                        related_records=[f"药物: {med.drug_name}"]
                    )

        return None


class Rule_Medication_Dose_Abnormal(Rule):
    """剂量异常检测：检查药物剂量是否在合理范围内"""

    # 常用药物剂量范围 (drug_name_pattern, min_dose, max_dose, unit)
    DOSE_RANGES = {
        "头孢": (0.5, 4.0, "g"),
        "阿莫西林": (0.5, 3.0, "g"),
        "阿奇霉素": (0.25, 0.5, "g"),
        "左氧氟沙星": (0.25, 0.75, "g"),
        "奥美拉唑": (20, 40, "mg"),
        "泮托拉唑": (40, 80, "mg"),
        "兰索拉唑": (30, 60, "mg"),
        "硝苯地平": (10, 30, "mg"),
        "氨氯地平": (2.5, 10, "mg"),
        "贝那普利": (5, 20, "mg"),
        "氯吡格雷": (50, 75, "mg"),
        "阿司匹林": (50, 100, "mg"),
        "二甲双胍": (500, 2000, "mg"),
        "格列齐特": (40, 160, "mg"),
        "胰岛素": (4, 100, "IU"),
        "柴胡注射液": (2, 4, "mL"),
        "布洛芬": (0.3, 1.2, "g"),
        "对乙酰氨基酚": (0.5, 2.0, "g"),
        "曲马多": (50, 200, "mg"),
        "吗啡": (5, 60, "mg"),
        "地佐辛": (5, 20, "mg"),
        "甲硝唑": (0.5, 1.5, "g"),
        "替硝唑": (0.5, 1.0, "g"),
    }

    def __init__(self):
        super().__init__(RuleMetadata(
            name="剂量异常",
            description="药物剂量超出正常范围",
            category=RuleCategory.MEDICATION,
            severity=RuleSeverity.HIGH
        ))

    def _parse_dosage(self, dosage_str: str) -> float | None:
        """解析剂量字符串，返回数值（克为单位）"""
        if not dosage_str:
            return None

        dosage_str = dosage_str.strip()

        # 尝试匹配 "数字 + 单位" 格式
        patterns = [
            (r'(\d+\.?\d*)\s*g', 1),  # 克
            (r'(\d+\.?\d*)\s*mg', 0.001),  # 毫克
            (r'(\d+\.?\d*)\s*mL', 0.001),  # 毫升（近似）
            (r'(\d+\.?\d*)\s*IU', 1),  # IU单位
        ]

        for pattern, multiplier in patterns:
            match = re.match(pattern, dosage_str, re.IGNORECASE)
            if match:
                try:
                    value = float(match.group(1))
                    return value * multiplier
                except ValueError:
                    continue

        # 尝试直接解析数字
        try:
            return float(re.search(r'\d+\.?\d*', dosage_str).group())
        except (ValueError, AttributeError):
            return None

    def _check_dose_range(self, drug_name: str, dosage: str) -> tuple[bool, str]:
        """检查剂量是否在范围内，返回 (是否异常, 详细信息)"""
        drug_lower = drug_name.lower()

        for drug_key, (min_dose, max_dose, unit) in self.DOSE_RANGES.items():
            if drug_key in drug_lower:
                value = self._parse_dosage(dosage)
                if value is None:
                    return False, ""  # 无法解析，不判定

                # 统一转换为克进行比较
                value_g = value if unit == 'g' else value * 1000 if unit == 'mg' else value

                if value_g < min_dose:
                    return True, f"剂量 {dosage} 低于最小推荐剂量 {min_dose}{unit}"
                if value_g > max_dose:
                    return True, f"剂量 {dosage} 高于最大推荐剂量 {max_dose}{unit}"

        return False, ""

    def execute(self, patient_record: PatientRecord) -> RuleResult | None:
        """检测剂量异常"""
        if not patient_record.medications:
            return None

        for med in patient_record.medications:
            if not med.dosage:
                continue

            is_abnormal, detail = self._check_dose_range(med.drug_name, med.dosage)
            if is_abnormal:
                return RuleResult(
                    rule_name=self.name,
                    rule_description=self.description,
                    patient_id=patient_record.patient_id,
                    patient_name=patient_record.name,
                    category=self.category.value,
                    severity=self.severity.value,
                    defect_details=f"药物「{med.drug_name}」剂量异常：{detail}",
                    suggestion="核实药物剂量是否正确，根据患者体重、肝肾功能调整剂量",
                    related_records=[f"药物: {med.drug_name}", f"剂量: {med.dosage}"]
                )

        return None


class Rule_Medication_Route_Error(Rule):
    """途径错误检测：检查用药途径是否合理"""

    # 药物途径匹配规则：药物类型 -> 合理途径
    ROUTE_RULES = {
        # 口服药不应有的途径
        "口服": ["静脉", "肌注", "皮下", "雾化", "外用", "泵入"],
        # 注射药不应有的途径
        "针": ["口服", "外用"],
        "注射": ["口服", "外用"],
        # 雾化药不应有的途径
        "雾化": ["口服", "静脉", "肌注", "外用"],
        # 外用药不应有的途径
        "外用": ["口服", "静脉", "肌注", "雾化"],
        # 栓剂不应有的途径
        "栓": ["静脉", "肌注", "雾化"],
    }

    # 常见药物的合理途径映射
    COMMON_ROUTES = {
        "片": "口服",
        "胶囊": "口服",
        "颗粒": "口服",
        "口服液": "口服",
        "输液": "静脉",
        "针": "注射",
        "注射液": "注射",
        "雾化液": "雾化",
        "软膏": "外用",
        "霜": "外用",
        "栓": "直肠",
        "贴": "经皮",
    }

    def __init__(self):
        super().__init__(RuleMetadata(
            name="途径错误",
            description="药物用药途径不合理",
            category=RuleCategory.MEDICATION,
            severity=RuleSeverity.MEDIUM
        ))

    def _get_expected_route(self, drug_name: str) -> str | None:
        """根据药名推断合理途径"""
        for suffix, route in self.COMMON_ROUTES.items():
            if suffix in drug_name:
                return route
        return None

    def _check_route_error(self, drug_name: str, route: str) -> tuple[bool, str]:
        """检查途径是否错误"""
        if not route:
            return False, ""

        route = route.strip()
        drug_lower = drug_name.lower()

        # 检查不合理组合
        for drug_type, wrong_routes in self.ROUTE_RULES.items():
            if drug_type in drug_lower:
                for wrong in wrong_routes:
                    if wrong in route:
                        return True, f"「{drug_name}」为{drug_type}用药，不应{wrong}给药"

        # 检查是否与药名矛盾
        expected = self._get_expected_route(drug_name)
        if expected:
            route_keywords = {
                "口服": ["口服", "po", "tid", "bid"],
                "静脉": ["静脉", "iv", "泵入", "点滴"],
                "肌注": ["肌注", "im"],
                "皮下": ["皮下", "ih"],
                "雾化": ["雾化", "吸入"],
                "外用": ["外用", "局部"],
            }
            expected_keywords = route_keywords.get(expected, [])
            if not any(kw in route.lower() for kw in expected_keywords):
                return True, f"「{drug_name}」通常为{expected}用药，当前途径「{route}」不符合药品性质"

        return False, ""

    def execute(self, patient_record: PatientRecord) -> RuleResult | None:
        """检测用药途径错误"""
        if not patient_record.medications:
            return None

        for med in patient_record.medications:
            if not med.route:
                # 无途径记录，尝试推断并提示
                expected = self._get_expected_route(med.drug_name)
                if expected:
                    return RuleResult(
                        rule_name=self.name,
                        rule_description=self.description,
                        patient_id=patient_record.patient_id,
                        patient_name=patient_record.name,
                        category=self.category.value,
                        severity=self.severity.value,
                        defect_details=f"药物「{med.drug_name}」未记录用药途径，根据药名推断应为「{expected}」",
                        suggestion=f"补充用药途径记录，确认为「{expected}」",
                        related_records=[f"药物: {med.drug_name}", f"推断途径: {expected}"]
                    )
                continue

            is_error, detail = self._check_route_error(med.drug_name, med.route)
            if is_error:
                return RuleResult(
                    rule_name=self.name,
                    rule_description=self.description,
                    patient_id=patient_record.patient_id,
                    patient_name=patient_record.name,
                    category=self.category.value,
                    severity=self.severity.value,
                    defect_details=f"药物「{med.drug_name}」用药途径错误：{detail}",
                    suggestion="核实用药途径，确保与药品剂型匹配",
                    related_records=[f"药物: {med.drug_name}", f"途径: {med.route}"]
                )

        return None


class Rule_Medication_Interaction(Rule):
    """药物相互作用检测：检查已知药物组合是否存在相互作用"""

    # 常见药物相互作用组合
    INTERACTION_PAIRS = [
        # (药物A关键词, 药物B关键词, 严重程度, 描述)
        ("华法林", "阿司匹林", "高", "抗凝药与阿司匹林联用增加出血风险"),
        ("华法林", "头孢", "高", "抗生素影响华法林代谢，增加出血风险"),
        ("华法林", "甲硝唑", "高", "甲硝唑抑制华法林代谢，需调整剂量"),
        ("地高辛", "呋塞米", "中", "利尿剂导致低钾，增加地高辛毒性风险"),
        ("地高辛", "氢氯噻嗪", "中", "利尿剂导致低钾，增加地高辛毒性风险"),
        ("ACEI", "螺内酯", "高", "ACE抑制剂与保钾利尿剂联用需警惕高钾血症"),
        ("贝那普利", "螺内酯", "高", "ACE抑制剂与保钾利尿剂联用需警惕高钾血症"),
        ("硝苯地平", "地尔硫卓", "中", "钙通道阻滞剂联用可能过度抑制心脏"),
        ("氨氯地平", "地尔硫卓", "中", "钙通道阻滞剂联用可能过度抑制心脏"),
        ("二甲双胍", "造影剂", "高", "造影剂可能导致肾功能恶化，需停用二甲双胍"),
        ("阿司匹林", "布洛芬", "中", "布洛芬可能拮抗阿司匹林心血管保护作用"),
        ("氯吡格雷", "奥美拉唑", "中", "奥美拉唑抑制氯吡格雷活化，需间隔使用"),
        ("他汀", "红霉素", "高", "大环内酯类抑制他汀代谢，增加肌病风险"),
        ("他汀", "克拉霉素", "高", "大环内酯类抑制他汀代谢，增加肌病风险"),
        ("吗啡", "地西泮", "高", "两类中枢抑制剂联用可能过度抑制呼吸"),
        ("曲马多", "地西泮", "高", "两类中枢抑制剂联用可能过度抑制呼吸"),
        ("左氧氟沙星", "茶碱", "高", "左氧氟沙星抑制茶碱代谢，需监测血药浓度"),
        ("环丙沙星", "茶碱", "高", "环丙沙星抑制茶碱代谢，需监测血药浓度"),
    ]

    def __init__(self):
        super().__init__(RuleMetadata(
            name="药物相互作用",
            description="存在已知相互作用的药物组合",
            category=RuleCategory.MEDICATION,
            severity=RuleSeverity.HIGH
        ))

    def _check_interaction(self, drug1: str, drug2: str) -> tuple[bool, str]:
        """检查两个药物是否存在相互作用"""
        drug1_lower = drug1.lower()
        drug2_lower = drug2.lower()

        for drug_a_kw, drug_b_kw, severity, description in self.INTERACTION_PAIRS:
            if (drug_a_kw in drug1_lower and drug_b_kw in drug2_lower) or \
               (drug_b_kw in drug1_lower and drug_a_kw in drug2_lower):
                return True, description

        return False, ""

    def execute(self, patient_record: PatientRecord) -> RuleResult | None:
        """检测药物相互作用"""
        if not patient_record.medications or len(patient_record.medications) < 2:
            return None

        medications = patient_record.medications
        checked_pairs = set()

        for i in range(len(medications)):
            for j in range(i + 1, len(medications)):
                med1 = medications[i]
                med2 = medications[j]

                # 避免重复检查
                pair_key = tuple(sorted([med1.drug_name, med2.drug_name]))
                if pair_key in checked_pairs:
                    continue
                checked_pairs.add(pair_key)

                has_interaction, description = self._check_interaction(med1.drug_name, med2.drug_name)
                if has_interaction:
                    return RuleResult(
                        rule_name=self.name,
                        rule_description=self.description,
                        patient_id=patient_record.patient_id,
                        patient_name=patient_record.name,
                        category=self.category.value,
                        severity=self.severity.value,
                        defect_details=f"药物「{med1.drug_name}」与「{med2.drug_name}」存在相互作用：{description}",
                        suggestion="评估是否可以停用或替换其中一种药物，密切监测相关指标，必要时请临床药师会诊",
                        related_records=[f"药物1: {med1.drug_name}", f"药物2: {med2.drug_name}"]
                    )

        return None