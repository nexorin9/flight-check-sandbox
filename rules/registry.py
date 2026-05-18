"""
规则注册表
注册所有检测规则，提供统一的规则加载和批量执行接口
"""

from typing import List, Optional, Dict
from .rule_engine import RuleEngine
from .base_rule import RuleCategory, RuleSeverity, RuleResult

# 导入所有规则模块
from .diagnosis_rules import (
    Rule_Diagnosis_Missing,
    Rule_Diagnosis_Procedure_Mismatch,
    Rule_Diagnosis_Contradiction,
    Rule_Diagnosis_No_Examination,
)

from .procedure_rules import (
    Rule_Procedure_Missing,
    Rule_Procedure_Time_Abnormal,
    Rule_Procedure_Person_Mismatch,
    Rule_Procedure_Postop_Missing,
)

from .medication_rules import (
    Rule_Medication_No_Indication,
    Rule_Medication_Dose_Abnormal,
    Rule_Medication_Route_Error,
    Rule_Medication_Interaction,
)

from .nursing_rules import (
    Rule_Nursing_Time_Gap,
    Rule_Nursing_Record_Missing,
    Rule_Nursing_Time_Contradiction,
    Rule_Nursing_Critical_Event_Missing,
)

from .consent_rules import (
    Rule_Consent_Missing,
    Rule_Consent_Time_Abnormal,
    Rule_Consent_Minor_No_Guardian,
    Rule_Consent_Special_Exam_Missing,
)

from .frontpage_rules import (
    Rule_Frontpage_Required_Missing,
    Rule_Frontpage_ICD_Error,
    Rule_Frontpage_Diagnosis_Inconsistent,
    Rule_Frontpage_Stay_Days_Abnormal,
)

from .lab_rules import (
    Rule_Lab_Abnormal_No_Action,
    Rule_Lab_Diagnosis_Mismatch,
    Rule_Lab_Report_Missing,
)


# 所有规则的构造函数映射
RULE_CLASSES = {
    # 诊断规则
    "诊断缺失检测": Rule_Diagnosis_Missing,
    "诊断与手术不匹配": Rule_Diagnosis_Procedure_Mismatch,
    "诊断矛盾检测": Rule_Diagnosis_Contradiction,
    "可疑诊断无检查": Rule_Diagnosis_No_Examination,
    # 手术规则
    "手术记录缺失": Rule_Procedure_Missing,
    "手术时间异常": Rule_Procedure_Time_Abnormal,
    "手术人员不符": Rule_Procedure_Person_Mismatch,
    "术后记录缺失": Rule_Procedure_Postop_Missing,
    # 用药规则
    "用药无适应证": Rule_Medication_No_Indication,
    "剂量异常": Rule_Medication_Dose_Abnormal,
    "途径错误": Rule_Medication_Route_Error,
    "药物相互作用": Rule_Medication_Interaction,
    # 护理规则
    "护理记录时间线断裂": Rule_Nursing_Time_Gap,
    "护理记录缺失": Rule_Nursing_Record_Missing,
    "护理记录时间矛盾": Rule_Nursing_Time_Contradiction,
    "关键事件未记录跟踪": Rule_Nursing_Critical_Event_Missing,
    # 知情同意规则
    "知情同意缺失": Rule_Consent_Missing,
    "知情同意时间异常": Rule_Consent_Time_Abnormal,
    "未成年人无监护人签署": Rule_Consent_Minor_No_Guardian,
    "特殊检查无知情同意": Rule_Consent_Special_Exam_Missing,
    # 病案首页规则
    "病案首页必填字段缺失": Rule_Frontpage_Required_Missing,
    "ICD编码错误": Rule_Frontpage_ICD_Error,
    "入出院诊断不一致": Rule_Frontpage_Diagnosis_Inconsistent,
    "住院天数异常": Rule_Frontpage_Stay_Days_Abnormal,
    # 检验规则
    "异常检验值无处理": Rule_Lab_Abnormal_No_Action,
    "检验与诊断不符": Rule_Lab_Diagnosis_Mismatch,
    "检验报告缺失": Rule_Lab_Report_Missing,
}


class RuleRegistry:
    """规则注册表管理器"""

    def __init__(self):
        self._engine = RuleEngine()
        self._rules_map: Dict[str, object] = {}
        self._register_all_rules()

    def _register_all_rules(self) -> None:
        """注册所有规则"""
        for rule_name, rule_class in RULE_CLASSES.items():
            try:
                rule_instance = rule_class()
                self._engine.register(rule_instance)
                self._rules_map[rule_name] = rule_instance
            except Exception as e:
                print(f"注册规则 {rule_name} 失败: {e}")

    def get_engine(self) -> RuleEngine:
        """获取规则引擎实例"""
        return self._engine

    def get_rule(self, rule_name: str):
        """获取指定规则"""
        return self._rules_map.get(rule_name)

    def get_all_rules(self) -> List:
        """获取所有已注册规则"""
        return self._engine.get_all_rules()

    def get_rules_by_category(self, category: RuleCategory) -> List:
        """获取指定类别的规则"""
        return self._engine.get_rules_by_category(category)

    def get_rules_by_severity(self, severity: RuleSeverity) -> List:
        """获取指定严重程度的规则"""
        return self._engine.get_rules_by_severity(severity)

    def get_enabled_rules(self) -> List:
        """获取所有启用的规则"""
        return self._engine.get_enabled_rules()

    def enable_rule(self, rule_name: str) -> bool:
        """启用指定规则"""
        rule = self.get_rule(rule_name)
        if rule:
            rule.enable()
            return True
        return False

    def disable_rule(self, rule_name: str) -> bool:
        """禁用指定规则"""
        rule = self.get_rule(rule_name)
        if rule:
            rule.disable()
            return True
        return False

    def execute_all(
        self,
        patient_records: List,
        category: Optional[RuleCategory] = None
    ) -> List[RuleResult]:
        """
        执行所有规则

        Args:
            patient_records: 病历记录列表
            category: 可选，按类别筛选

        Returns:
            所有检测结果列表
        """
        return self._engine.execute_all(patient_records, category)

    def execute_by_categories(
        self,
        patient_records: List,
        categories: List[RuleCategory]
    ) -> List[RuleResult]:
        """
        按类别批量执行

        Args:
            patient_records: 病历记录列表
            categories: 规则类别列表

        Returns:
            检测结果列表
        """
        return self._engine.execute_by_category(patient_records, categories)

    def execute_by_severity(
        self,
        patient_records: List,
        severities: List[RuleSeverity]
    ) -> List[RuleResult]:
        """
        按严重程度筛选执行

        Args:
            patient_records: 病历记录列表
            severities: 严重程度列表

        Returns:
            检测结果列表
        """
        return self._engine.execute_by_severity(patient_records, severities)

    def execute_rules(
        self,
        patient_records: List,
        rule_names: List[str]
    ) -> List[RuleResult]:
        """
        执行指定规则

        Args:
            patient_records: 病历记录列表
            rule_names: 规则名称列表

        Returns:
            检测结果列表
        """
        all_results = []
        for rule_name in rule_names:
            rule = self.get_rule(rule_name)
            if not rule or not rule.enabled:
                continue
            for patient_record in patient_records:
                result = self._engine.execute_rule(rule, patient_record)
                if result:
                    all_results.append(result)
        return all_results

    def get_statistics(self) -> Dict:
        """获取执行统计"""
        return self._engine.get_statistics()

    def get_rule_count(self) -> Dict[str, int]:
        """获取各类别规则数量"""
        stats = self.get_statistics()
        return {
            "total": stats["total_rules"],
            "enabled": stats["enabled_rules"],
            "by_category": stats.get("rules_by_category", {}),
        }

    def aggregate_results(self, results: List[RuleResult]) -> Dict:
        """聚合检测结果"""
        return self._engine.aggregate_results(results)


# 全局注册表实例
_registry: Optional[RuleRegistry] = None


def get_registry() -> RuleRegistry:
    """获取全局规则注册表实例（单例）"""
    global _registry
    if _registry is None:
        _registry = RuleRegistry()
    return _registry


def reset_registry() -> RuleRegistry:
    """重置并重新创建规则注册表"""
    global _registry
    _registry = RuleRegistry()
    return _registry
