"""
缺陷点优先级分类器
根据规则严重程度和影响范围对检测到的缺陷进行优先级分类
"""

from enum import Enum
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass


class PriorityLevel(Enum):
    """优先级枚举"""
    HIGH = "高优先级"
    MEDIUM = "中优先级"
    LOW = "低优先级"


@dataclass
class PriorityClassification:
    """优先级分类结果"""
    rule_name: str
    patient_id: str
    priority: PriorityLevel
    severity_score: float
    impact_score: float
    combined_score: float
    classification_reason: str


class PriorityClassifier:
    """
    缺陷点优先级分类器
    基于规则严重程度和影响范围进行综合评分
    """

    # 严重程度权重映射
    SEVERITY_WEIGHTS = {
        "CRITICAL": 10.0,
        "HIGH": 7.5,
        "MEDIUM": 5.0,
        "LOW": 2.5,
    }

    # 影响范围权重映射
    IMPACT_WEIGHTS = {
        "diagnosis": 8.0,      # 诊断相关，影响诊疗决策
        "procedure": 7.5,      # 手术操作，直接影响患者安全
        "medication": 7.0,     # 用药相关，可能导致不良事件
        "consent": 5.5,        # 知情同意，法律责任
        "nursing": 4.5,       # 护理记录，追踪依据
        "lab": 4.0,           # 检验结果，辅助诊断
        "frontpage": 3.5,     # 病案首页，影响数据统计
    }

    def __init__(self):
        self._classifications: List[PriorityClassification] = []

    def classify(
        self,
        rule_name: str,
        patient_id: str,
        severity: str,
        category: str,
        defect_details: Optional[Dict] = None
    ) -> PriorityClassification:
        """
        对单个缺陷进行优先级分类

        Args:
            rule_name: 规则名称
            patient_id: 患者ID
            severity: 严重程度 (CRITICAL/HIGH/MEDIUM/LOW)
            category: 缺陷类别 (diagnosis/procedure/medication/consent/nursing/lab/frontpage)
            defect_details: 缺陷详情

        Returns:
            PriorityClassification: 优先级分类结果
        """
        # 计算严重程度得分
        severity_score = self.SEVERITY_WEIGHTS.get(severity.upper(), 5.0)

        # 计算影响范围得分
        impact_score = self.IMPACT_WEIGHTS.get(category.lower(), 4.0)

        # 额外因素调整
        extra_factor = 1.0
        if defect_details:
            # 如果是关键缺陷（如无知情同意手术），提高权重
            if defect_details.get("is_critical", False):
                extra_factor *= 1.5
            # 如果是多次重复出现，降低权重（单一问题）
            if defect_details.get("repeat_count", 0) > 2:
                extra_factor *= 0.8

        # 综合评分
        combined_score = (severity_score * 0.6 + impact_score * 0.4) * extra_factor

        # 确定优先级
        if combined_score >= 7.5:
            priority = PriorityLevel.HIGH
        elif combined_score >= 5.0:
            priority = PriorityLevel.MEDIUM
        else:
            priority = PriorityLevel.LOW

        # 生成分类理由
        reason = self._generate_reason(rule_name, severity, category, severity_score, impact_score, combined_score)

        classification = PriorityClassification(
            rule_name=rule_name,
            patient_id=patient_id,
            priority=priority,
            severity_score=severity_score,
            impact_score=impact_score,
            combined_score=combined_score,
            classification_reason=reason
        )

        self._classifications.append(classification)
        return classification

    def _generate_reason(
        self,
        rule_name: str,
        severity: str,
        category: str,
        severity_score: float,
        impact_score: float,
        combined_score: float
    ) -> str:
        """生成分类理由"""
        reasons = []

        # 严重程度说明
        severity_map = {
            "CRITICAL": "严重程度极高",
            "HIGH": "严重程度高",
            "MEDIUM": "严重程度中等",
            "LOW": "严重程度低",
        }
        severity_desc = severity_map.get(severity.upper(), f"严重程度评分{severity_score}")
        reasons.append(severity_desc)

        # 类别影响说明
        category_map = {
            "diagnosis": "诊断相关缺陷影响诊疗决策准确性",
            "procedure": "手术操作缺陷直接关系患者安全",
            "medication": "用药缺陷可能导致不良事件",
            "consent": "知情同意缺陷涉及法律责任",
            "nursing": "护理记录缺陷影响追溯和追踪",
            "lab": "检验结果缺陷影响诊断依据",
            "frontpage": "病案首页缺陷影响数据质量",
        }
        category_desc = category_map.get(category.lower(), f"属{category}类缺陷")
        reasons.append(category_desc)

        # 评分说明
        reasons.append(f"综合评分{combined_score:.1f}分")

        return "；".join(reasons)

    def classify_batch(
        self,
        rule_results: List[Dict]
    ) -> List[PriorityClassification]:
        """
        批量分类缺陷

        Args:
            rule_results: 规则检测结果列表，每项包含 rule_name, patient_id, severity, category

        Returns:
            List[PriorityClassification]: 分类结果列表
        """
        classifications = []
        for result in rule_results:
            classification = self.classify(
                rule_name=result.get("rule_name", ""),
                patient_id=result.get("patient_id", ""),
                severity=result.get("severity", "MEDIUM"),
                category=result.get("category", "frontpage"),
                defect_details=result.get("defect_details")
            )
            classifications.append(classification)
        return classifications

    def get_by_priority(
        self,
        priority: PriorityLevel
    ) -> List[PriorityClassification]:
        """获取指定优先级的缺陷列表"""
        return [c for c in self._classifications if c.priority == priority]

    def get_high_priority_count(self) -> int:
        """获取高优先级缺陷数量"""
        return len(self.get_by_priority(PriorityLevel.HIGH))

    def get_statistics(self) -> Dict:
        """获取分类统计"""
        return {
            "total": len(self._classifications),
            "high_priority": self.get_high_priority_count(),
            "medium_priority": len(self.get_by_priority(PriorityLevel.MEDIUM)),
            "low_priority": len(self.get_by_priority(PriorityLevel.LOW)),
        }

    def sort_by_priority(
        self,
        classifications: Optional[List[PriorityClassification]] = None
    ) -> List[PriorityClassification]:
        """按优先级排序（高→中→低）"""
        if classifications is None:
            classifications = self._classifications

        priority_order = {
            PriorityLevel.HIGH: 0,
            PriorityLevel.MEDIUM: 1,
            PriorityLevel.LOW: 2,
        }

        return sorted(
            classifications,
            key=lambda x: (priority_order[x.priority], -x.combined_score)
        )


def classify_defects(rule_results: List[Dict]) -> List[PriorityClassification]:
    """
    便捷函数：对缺陷列表进行优先级分类

    Args:
        rule_results: 规则检测结果列表

    Returns:
        按优先级排序的分类结果列表
    """
    classifier = PriorityClassifier()
    classifications = classifier.classify_batch(rule_results)
    return classifier.sort_by_priority(classifications)