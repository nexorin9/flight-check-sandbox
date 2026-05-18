"""
规则引擎
实现规则的注册、批量执行和结果聚合
"""

from typing import List, Dict, Optional, Callable
from collections import defaultdict

from .base_rule import Rule, RuleResult, RuleMetadata, RuleCategory, RuleSeverity


class RuleEngine:
    """规则引擎"""

    def __init__(self):
        self._rules: Dict[str, Rule] = {}
        self._rules_by_category: Dict[RuleCategory, List[Rule]] = defaultdict(list)
        self._execution_stats = {
            "total_runs": 0,
            "total_defects": 0,
            "by_category": defaultdict(int),
            "by_severity": defaultdict(int)
        }

    def register(self, rule: Rule) -> None:
        """
        注册规则

        Args:
            rule: 规则实例
        """
        if rule.name in self._rules:
            raise ValueError(f"规则已存在: {rule.name}")
        self._rules[rule.name] = rule
        self._rules_by_category[rule.category].append(rule)

    def unregister(self, rule_name: str) -> bool:
        """
        注销规则

        Args:
            rule_name: 规则名称

        Returns:
            是否成功注销
        """
        if rule_name not in self._rules:
            return False
        rule = self._rules.pop(rule_name)
        self._rules_by_category[rule.category].remove(rule)
        return True

    def get_rule(self, rule_name: str) -> Optional[Rule]:
        """获取规则"""
        return self._rules.get(rule_name)

    def get_all_rules(self) -> List[Rule]:
        """获取所有已注册规则"""
        return list(self._rules.values())

    def get_rules_by_category(self, category: RuleCategory) -> List[Rule]:
        """获取指定类别的规则"""
        return self._rules_by_category.get(category, [])

    def get_rules_by_severity(self, severity: RuleSeverity) -> List[Rule]:
        """获取指定严重程度的规则"""
        return [r for r in self._rules.values() if r.severity == severity]

    def get_enabled_rules(self) -> List[Rule]:
        """获取所有启用的规则"""
        return [r for r in self._rules.values() if r.enabled]

    def execute_rule(self, rule: Rule, patient_record) -> Optional[RuleResult]:
        """
        执行单个规则

        Args:
            rule: 规则实例
            patient_record: 病历记录

        Returns:
            RuleResult 或 None
        """
        if not rule.enabled:
            return None

        try:
            result = rule.execute(patient_record)
            self._execution_stats["total_runs"] += 1
            if result:
                self._execution_stats["total_defects"] += 1
                self._execution_stats["by_category"][result.category] += 1
                self._execution_stats["by_severity"][result.severity] += 1
            return result
        except Exception as e:
            # 规则执行失败不影响其他规则
            print(f"规则 {rule.name} 执行失败: {e}")
            return None

    def execute_all(self, patient_records: List, category: Optional[RuleCategory] = None) -> List[RuleResult]:
        """
        执行所有规则

        Args:
            patient_records: 病历记录列表
            category: 可选，按类别筛选

        Returns:
            所有检测结果列表
        """
        rules = self.get_enabled_rules()
        if category:
            rules = [r for r in rules if r.category == category]

        all_results = []
        for patient_record in patient_records:
            for rule in rules:
                result = self.execute_rule(rule, patient_record)
                if result:
                    all_results.append(result)

        return all_results

    def execute_by_category(self, patient_records: List, categories: List[RuleCategory]) -> List[RuleResult]:
        """
        按类别批量执行

        Args:
            patient_records: 病历记录列表
            categories: 规则类别列表

        Returns:
            检测结果列表
        """
        all_results = []
        for category in categories:
            rules = self.get_rules_by_category(category)
            for patient_record in patient_records:
                for rule in rules:
                    if not rule.enabled:
                        continue
                    result = self.execute_rule(rule, patient_record)
                    if result:
                        all_results.append(result)
        return all_results

    def execute_by_severity(self, patient_records: List, severities: List[RuleSeverity]) -> List[RuleResult]:
        """
        按严重程度筛选执行

        Args:
            patient_records: 病历记录列表
            severities: 严重程度列表

        Returns:
            检测结果列表
        """
        all_results = []
        for patient_record in patient_records:
            for rule in self.get_enabled_rules():
                if rule.severity in severities:
                    result = self.execute_rule(rule, patient_record)
                    if result:
                        all_results.append(result)
        return all_results

    def get_statistics(self) -> Dict:
        """获取执行统计"""
        return {
            "total_rules": len(self._rules),
            "enabled_rules": len(self.get_enabled_rules()),
            "total_runs": self._execution_stats["total_runs"],
            "total_defects": self._execution_stats["total_defects"],
            "by_category": dict(self._execution_stats["by_category"]),
            "by_severity": dict(self._execution_stats["by_severity"]),
            "rules_by_category": {
                cat.value: len(rules)
                for cat, rules in self._rules_by_category.items()
            }
        }

    def clear_statistics(self):
        """清除统计"""
        self._execution_stats = {
            "total_runs": 0,
            "total_defects": 0,
            "by_category": defaultdict(int),
            "by_severity": defaultdict(int)
        }

    def aggregate_results(self, results: List[RuleResult]) -> Dict:
        """
        聚合检测结果

        Args:
            results: 检测结果列表

        Returns:
            聚合统计信息
        """
        if not results:
            return {
                "total": 0,
                "by_category": {},
                "by_severity": {},
                "by_patient": {}
            }

        by_category = defaultdict(int)
        by_severity = defaultdict(int)
        by_patient = defaultdict(int)

        for r in results:
            by_category[r.category] += 1
            by_severity[r.severity] += 1
            by_patient[r.patient_id] += 1

        return {
            "total": len(results),
            "by_category": dict(by_category),
            "by_severity": dict(by_severity),
            "by_patient": dict(by_patient),
            "patients_with_issues": len(by_patient)
        }