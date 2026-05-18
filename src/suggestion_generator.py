"""
整改建议生成器
根据缺陷类型和详情生成具体的整改建议
"""

from typing import Dict, List, Optional
from dataclasses import dataclass
from enum import Enum


class SuggestionPriority(Enum):
    """建议优先级"""
    URGENT = "立即整改"
    HIGH = "尽快整改"
    MEDIUM = "计划整改"
    LOW = "常规改进"


@dataclass
class CorrectionSuggestion:
    """整改建议"""
    rule_name: str
    patient_id: str
    priority: SuggestionPriority
    title: str
    description: str
    action_steps: List[str]
    reference_standard: Optional[str] = None


# 规则类型到建议模板的映射
SUGGESTION_TEMPLATES = {
    # 诊断相关
    "诊断缺失检测": {
        "title": "补充诊断记录",
        "priority": SuggestionPriority.HIGH,
        "description": "病历中缺少诊断记录，需补充完整诊断信息",
        "action": [
            "查阅患者病史和检查结果",
            "根据《病历书写基本规范》补充诊断",
            "主治医师签字确认",
            "规范诊断编码（ICD-10）"
        ],
        "standard": "《病历书写基本规范》第二十二条"
    },
    "诊断与手术不匹配": {
        "title": "诊断与手术一致性核查",
        "priority": SuggestionPriority.URGENT,
        "description": "诊断与手术操作不匹配，需核实手术适应证",
        "action": [
            "调阅手术审批记录",
            "核对术前诊断与手术名称",
            "确认手术适应证是否成立",
            "必要时补充或更正诊断"
        ],
        "standard": "《医疗质量管理条例》手术分级管理"
    },
    "诊断矛盾检测": {
        "title": "诊断矛盾核查",
        "priority": SuggestionPriority.HIGH,
        "description": "存在相互矛盾的诊断，需核实确认",
        "action": [
            "调阅患者全部检查报告",
            "组织科室会诊讨论",
            "明确主要诊断和次要诊断",
            "修正矛盾诊断记录"
        ],
        "standard": "《病历书写基本规范》第二十三条"
    },
    "可疑诊断无检查": {
        "title": "可疑诊断检查补充",
        "priority": SuggestionPriority.MEDIUM,
        "description": "可疑诊断未进行对应检查，需补充诊断依据",
        "action": [
            "核对可疑诊断的检查项目",
            "补开相关检查医嘱",
            "追踪检查结果回报",
            "根据结果修正或确认诊断"
        ],
        "standard": "《临床诊断技术规范》"
    },

    # 手术相关
    "手术记录缺失": {
        "title": "补充手术记录",
        "priority": SuggestionPriority.URGENT,
        "description": "手术记录缺失，需按规定补写",
        "action": [
            "调阅手术室麻醉记录",
            "查阅手术护理记录",
            "向手术医师核实手术情况",
            "按规范格式补写手术记录"
        ],
        "standard": "《病历书写基本规范》第二十五条"
    },
    "手术时间异常": {
        "title": "手术时间核查",
        "priority": SuggestionPriority.HIGH,
        "description": "手术时间存在异常，需核实时间节点",
        "action": [
            "核对手术通知单时间",
            "调阅麻醉记录时间",
            "核查手术室进出记录",
            "修正或说明异常时间"
        ],
        "standard": "《手术安全核查制度》"
    },
    "手术人员不符": {
        "title": "手术人员资质核查",
        "priority": SuggestionPriority.HIGH,
        "description": "手术人员与排班不符，需核实资质",
        "action": [
            "核对手术通知单人员",
            "查阅手术排班表",
            "确认主刀医师资质",
            "必要时补充说明"
        ],
        "standard": "《手术分级管理制度》"
    },
    "术后记录缺失": {
        "title": "补充术后记录",
        "priority": SuggestionPriority.HIGH,
        "description": "术后记录缺失，需按规定补写",
        "action": [
            "调阅麻醉复苏记录",
            "查阅术后病程记录",
            "向手术医师核实术后情况",
            "补写术后首次病程记录"
        ],
        "standard": "《病历书写基本规范》第二十六条"
    },

    # 用药相关
    "用药无适应证": {
        "title": "用药适应证核查",
        "priority": SuggestionPriority.HIGH,
        "description": "用药无对应适应证，需核实用药合理性",
        "action": [
            "核对药物说明书适应证",
            "调阅患者诊断记录",
            "确认用药适应证是否成立",
            "必要时停药或补充诊断"
        ],
        "standard": "《处方管理办法》第二十二条"
    },
    "剂量异常": {
        "title": "用药剂量核查",
        "priority": SuggestionPriority.URGENT,
        "description": "用药剂量超出正常范围，需立即核查",
        "action": [
            "核对药物说明书剂量范围",
            "调阅患者体重及肾功能",
            "确认剂量是否合理",
            "必要时调整剂量或停药"
        ],
        "standard": "《处方管理办法》第二十三条"
    },
    "途径错误": {
        "title": "用药途径核查",
        "priority": SuggestionPriority.HIGH,
        "description": "用药途径与药物剂型不匹配，需核实",
        "action": [
            "核对药物说明书给药途径",
            "确认医嘱开具途径",
            "核实护理给药操作",
            "必要时重新开具医嘱"
        ],
        "standard": "《给药操作规范》"
    },
    "药物相互作用": {
        "title": "药物相互作用核查",
        "priority": SuggestionPriority.URGENT,
        "description": "存在已知药物相互作用，需立即核查",
        "action": [
            "查阅药物相互作用数据库",
            "评估相互作用的临床意义",
            "咨询临床药师意见",
            "调整用药方案或加强监测"
        ],
        "standard": "《药物相互作用警告规范》"
    },

    # 护理相关
    "护理记录时间线断裂": {
        "title": "护理记录补充",
        "priority": SuggestionPriority.MEDIUM,
        "description": "护理记录时间线断裂，需补充缺失时段记录",
        "action": [
            "核对护理交接班记录",
            "查阅生命体征监测数据",
            "补充缺失时段护理记录",
            "说明断裂原因"
        ],
        "standard": "《护理文书书写规范》"
    },
    "护理记录缺失": {
        "title": "护理记录补充",
        "priority": SuggestionPriority.MEDIUM,
        "description": "关键护理节点记录缺失，需补充",
        "action": [
            "核对护理计划执行记录",
            "查阅护理巡视记录",
            "补充缺失的护理记录",
            "规范护理记录格式"
        ],
        "standard": "《护理文书书写规范》第十条"
    },
    "护理记录时间矛盾": {
        "title": "护理记录时间核查",
        "priority": SuggestionPriority.HIGH,
        "description": "护理记录时间与实际不符，需核实",
        "action": [
            "调阅入院记录时间",
            "核对护理巡视时间",
            "核实记录时间逻辑",
            "修正矛盾记录"
        ],
        "standard": "《护理文书书写规范》第八条"
    },
    "关键事件未记录跟踪": {
        "title": "关键事件跟踪记录",
        "priority": SuggestionPriority.HIGH,
        "description": "关键事件发生后未记录跟踪，需补充",
        "action": [
            "调阅危急值报告记录",
            "查阅医生处理记录",
            "补充护理跟踪记录",
            "完善病情变化记录"
        ],
        "standard": "《护理文书书写规范》第十二条"
    },

    # 知情同意相关
    "知情同意缺失": {
        "title": "补充知情同意书",
        "priority": SuggestionPriority.URGENT,
        "description": "知情同意书缺失，涉及法律风险",
        "action": [
            "确认需要知情同意的具体项目",
            "联系患者或家属补签同意书",
            "说明缺失原因并归档",
            "完善知情同意流程"
        ],
        "standard": "《医疗机构管理条例》第三十三条"
    },
    "知情同意时间异常": {
        "title": "知情同意时间核查",
        "priority": SuggestionPriority.HIGH,
        "description": "知情同意签署时间异常，需核实",
        "action": [
            "调阅入院记录时间",
            "核对手术通知时间",
            "核实签署时间逻辑",
            "说明异常原因并记录"
        ],
        "standard": "《手术知情同意制度》"
    },
    "未成年人无监护人签署": {
        "title": "监护人签署补充",
        "priority": SuggestionPriority.URGENT,
        "description": "未成年人无监护人签署，存在法律风险",
        "action": [
            "联系患者监护人",
            "补签监护人知情同意",
            "如监护人无法到场，提供授权委托",
            "完善未成年人知情同意流程"
        ],
        "standard": "《民法典》第十九条、第二十条"
    },
    "特殊检查无知情同意": {
        "title": "特殊检查知情同意补充",
        "priority": SuggestionPriority.HIGH,
        "description": "特殊检查缺少知情同意书，需补充",
        "action": [
            "确认需要知情同意的特殊检查项目",
            "联系患者或家属补签同意书",
            "完善特殊检查知情同意流程",
            "加强检查前知情同意审核"
        ],
        "standard": "《医疗检查知情同意规范》"
    },

    # 病案首页相关
    "病案首页必填字段缺失": {
        "title": "病案首页补录",
        "priority": SuggestionPriority.MEDIUM,
        "description": "病案首页必填字段缺失，需按规定补录",
        "action": [
            "核对缺失的必填字段",
            "调阅病历相关内容补充",
            "主治医师确认签字",
            "规范病案首页填写"
        ],
        "standard": "《病案首页填写规范》"
    },
    "ICD编码错误": {
        "title": "ICD编码修正",
        "priority": SuggestionPriority.MEDIUM,
        "description": "ICD编码错误，需按规定修正",
        "action": [
            "核对正确ICD-10编码",
            "参考诊断内容选择正确编码",
            "主治医师确认",
            "规范编码填写"
        ],
        "standard": "《疾病分类与代码（ICD-10）》"
    },
    "入出院诊断不一致": {
        "title": "入出院诊断一致性核查",
        "priority": SuggestionPriority.HIGH,
        "description": "入出院诊断不一致，需核实并说明",
        "action": [
            "调阅入院记录和出院记录",
            "核对入院诊断与出院诊断",
            "分析诊断变化原因",
            "修正或说明不一致原因"
        ],
        "standard": "《病历书写基本规范》第二十四条"
    },
    "住院天数异常": {
        "title": "住院天数核查",
        "priority": SuggestionPriority.MEDIUM,
        "description": "住院天数异常，需核实住院情况",
        "action": [
            "核对入院和出院日期",
            "调阅长期医嘱和临时医嘱",
            "核实是否存在挂床或分解住院",
            "说明异常原因"
        ],
        "standard": "《住院人次管理办法》"
    },

    # 检验相关
    "异常检验值无处理": {
        "title": "异常检验值处理补充",
        "priority": SuggestionPriority.HIGH,
        "description": "异常检验值缺少临床处理记录，需补充",
        "action": [
            "调阅检验报告单",
            "核对长期和临时医嘱",
            "查阅病程记录处理措施",
            "补充缺失的处理记录"
        ],
        "standard": "《危急值报告制度》"
    },
    "检验与诊断不符": {
        "title": "检验与诊断一致性核查",
        "priority": SuggestionPriority.MEDIUM,
        "description": "检验项目与诊断不符，需核实检验必要性",
        "action": [
            "核对主诊断与检验项目",
            "评估检验项目合理性",
            "补充必要的检验项目",
            "说明不符原因"
        ],
        "standard": "《临床检验项目管理规范》"
    },
    "检验报告缺失": {
        "title": "检验报告补充",
        "priority": SuggestionPriority.MEDIUM,
        "description": "缺少必要检验报告，需按规定补充",
        "action": [
            "核对检验医嘱与报告",
            "调阅检验科反馈记录",
            "补充缺失的检验报告",
            "完善检验报告归档流程"
        ],
        "standard": "《检验报告管理制度》"
    },
}


class SuggestionGenerator:
    """
    整改建议生成器
    基于规则类型和缺陷详情生成整改建议
    """

    def __init__(self):
        self._templates = SUGGESTION_TEMPLATES
        self._suggestions: List[CorrectionSuggestion] = []

    def generate(
        self,
        rule_name: str,
        patient_id: str,
        severity: str,
        defect_details: Optional[Dict] = None
    ) -> CorrectionSuggestion:
        """
        生成单个缺陷的整改建议

        Args:
            rule_name: 规则名称
            patient_id: 患者ID
            severity: 严重程度
            defect_details: 缺陷详情

        Returns:
            CorrectionSuggestion: 整改建议
        """
        # 获取模板
        template = self._templates.get(rule_name, self._get_default_template(rule_name))

        # 根据严重程度调整优先级
        priority = template["priority"]
        if severity.upper() in ("CRITICAL", "HIGH"):
            if priority == SuggestionPriority.MEDIUM:
                priority = SuggestionPriority.HIGH
            elif priority == SuggestionPriority.LOW:
                priority = SuggestionPriority.MEDIUM

        # 构建建议
        suggestion = CorrectionSuggestion(
            rule_name=rule_name,
            patient_id=patient_id,
            priority=priority,
            title=template["title"],
            description=template["description"],
            action_steps=template["action"].copy(),
            reference_standard=template.get("standard")
        )

        # 如果有缺陷详情，添加个性化说明
        if defect_details:
            detail_note = self._generate_detail_note(rule_name, defect_details)
            if detail_note:
                suggestion.action_steps.append(detail_note)

        self._suggestions.append(suggestion)
        return suggestion

    def _get_default_template(self, rule_name: str) -> Dict:
        """获取默认模板"""
        return {
            "title": f"整改{rule_name}",
            "priority": SuggestionPriority.MEDIUM,
            "description": f"检测到{rule_name}问题，需按规定整改",
            "action": [
                "核实缺陷详情",
                "查阅相关规范标准",
                "制定整改计划",
                "执行整改并记录"
            ],
            "standard": "相关法规标准"
        }

    def _generate_detail_note(self, rule_name: str, defect_details: Dict) -> Optional[str]:
        """根据缺陷详情生成个性化说明"""
        notes = []

        if "specific_issue" in defect_details:
            notes.append(f"具体问题：{defect_details['specific_issue']}")

        if "expected" in defect_details and "actual" in defect_details:
            notes.append(f"期望值：{defect_details['expected']}，实际值：{defect_details['actual']}")

        if "time" in defect_details:
            notes.append(f"时间节点：{defect_details['time']}")

        if notes:
            return "；".join(notes)
        return None

    def generate_batch(
        self,
        rule_results: List[Dict]
    ) -> List[CorrectionSuggestion]:
        """
        批量生成整改建议

        Args:
            rule_results: 规则检测结果列表

        Returns:
            List[CorrectionSuggestion]: 整改建议列表
        """
        suggestions = []
        for result in rule_results:
            suggestion = self.generate(
                rule_name=result.get("rule_name", ""),
                patient_id=result.get("patient_id", ""),
                severity=result.get("severity", "MEDIUM"),
                defect_details=result.get("defect_details")
            )
            suggestions.append(suggestion)
        return suggestions

    def get_by_priority(
        self,
        priority: SuggestionPriority
    ) -> List[CorrectionSuggestion]:
        """获取指定优先级的建议"""
        return [s for s in self._suggestions if s.priority == priority]

    def sort_by_priority(
        self,
        suggestions: Optional[List[CorrectionSuggestion]] = None
    ) -> List[CorrectionSuggestion]:
        """按优先级排序"""
        if suggestions is None:
            suggestions = self._suggestions

        priority_order = {
            SuggestionPriority.URGENT: 0,
            SuggestionPriority.HIGH: 1,
            SuggestionPriority.MEDIUM: 2,
            SuggestionPriority.LOW: 3,
        }

        return sorted(
            suggestions,
            key=lambda x: priority_order[x.priority]
        )

    def get_statistics(self) -> Dict:
        """获取统计信息"""
        return {
            "total": len(self._suggestions),
            "urgent": len(self.get_by_priority(SuggestionPriority.URGENT)),
            "high": len(self.get_by_priority(SuggestionPriority.HIGH)),
            "medium": len(self.get_by_priority(SuggestionPriority.MEDIUM)),
            "low": len(self.get_by_priority(SuggestionPriority.LOW)),
        }


def generate_suggestions(rule_results: List[Dict]) -> List[CorrectionSuggestion]:
    """
    便捷函数：批量生成整改建议

    Args:
        rule_results: 规则检测结果列表

    Returns:
        按优先级排序的整改建议列表
    """
    generator = SuggestionGenerator()
    suggestions = generator.generate_batch(rule_results)
    return generator.sort_by_priority(suggestions)