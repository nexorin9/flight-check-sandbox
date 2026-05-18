"""
规则引擎基础框架
定义 Rule 基类和规则元数据
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from enum import Enum


class RuleCategory(Enum):
    """规则类别枚举"""
    DIAGNOSIS = "诊断"
    PROCEDURE = "手术"
    MEDICATION = "用药"
    NURSING = "护理"
    CONSENT = "知情同意"
    FRONTPAGE = "病案首页"
    LAB = "检验"
    GENERAL = "通用"


class RuleSeverity(Enum):
    """规则严重程度枚举"""
    HIGH = "高"
    MEDIUM = "中"
    LOW = "低"


@dataclass
class RuleMetadata:
    """规则元数据"""
    name: str
    description: str
    category: RuleCategory
    severity: RuleSeverity
    enabled: bool = True

    def __post_init__(self):
        if isinstance(self.category, str):
            for c in RuleCategory:
                if c.value == self.category:
                    self.category = c
                    break
        if isinstance(self.severity, str):
            for s in RuleSeverity:
                if s.value == self.severity:
                    self.severity = s
                    break


@dataclass
class RuleResult:
    """规则执行结果"""
    rule_name: str
    rule_description: str
    patient_id: str
    patient_name: str
    category: str
    severity: str
    defect_details: str
    suggestion: str
    related_records: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "rule_name": self.rule_name,
            "rule_description": self.rule_description,
            "patient_id": self.patient_id,
            "patient_name": self.patient_name,
            "category": self.category,
            "severity": self.severity,
            "defect_details": self.defect_details,
            "suggestion": self.suggestion,
            "related_records": self.related_records
        }


class Rule(ABC):
    """规则基类"""

    def __init__(self, metadata: RuleMetadata):
        self.metadata = metadata

    @property
    def name(self) -> str:
        return self.metadata.name

    @property
    def description(self) -> str:
        return self.metadata.description

    @property
    def category(self) -> RuleCategory:
        return self.metadata.category

    @property
    def severity(self) -> RuleSeverity:
        return self.metadata.severity

    @property
    def enabled(self) -> bool:
        return self.metadata.enabled

    def enable(self):
        self.metadata.enabled = True

    def disable(self):
        self.metadata.enabled = False

    @abstractmethod
    def execute(self, patient_record):
        """
        执行规则检测

        Args:
            patient_record: 病历记录 (PatientRecord)

        Returns:
            RuleResult 或 None（无缺陷时）
        """
        pass

    def get_suggestion(self, defect_details: str) -> str:
        return "建议针对「{}」问题进行整改：{}".format(self.description, defect_details)

    def __repr__(self) -> str:
        cat_val = self.category.value if self.category else "None"
        sev_val = self.severity.value if self.severity else "None"
        return "<Rule {} [{}] {}>".format(self.name, cat_val, sev_val)