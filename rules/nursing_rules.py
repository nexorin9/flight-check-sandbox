"""
护理记录相关检测规则
检测病历中护理记录相关的缺陷点
"""

from datetime import datetime
from rules.base_rule import Rule, RuleMetadata, RuleResult, RuleCategory, RuleSeverity
from src.models import PatientRecord, NursingRecord


class Rule_Nursing_Time_Gap(Rule):
    """护理记录时间线断裂检测：检查护理记录时间间隔是否合理"""

    # 护理记录最大时间间隔（小时），超过则视为断裂
    MAX_GAP_HOURS = 8

    def __init__(self):
        super().__init__(RuleMetadata(
            name="护理记录时间线断裂",
            description="护理记录时间间隔超过规定时限",
            category=RuleCategory.NURSING,
            severity=RuleSeverity.MEDIUM
        ))

    def _parse_time(self, time_str: str) -> datetime | None:
        """解析时间字符串"""
        formats = [
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d %H:%M",
            "%Y-%m-%d %H",
            "%Y-%m-%d",
        ]
        for fmt in formats:
            try:
                return datetime.strptime(time_str, fmt)
            except ValueError:
                continue
        return None

    def _find_time_gaps(self, records: list[NursingRecord]) -> list[dict]:
        """查找时间断裂点"""
        gaps = []
        sorted_records = sorted(records, key=lambda r: r.record_time)

        for i in range(1, len(sorted_records)):
            prev_time = self._parse_time(sorted_records[i-1].record_time)
            curr_time = self._parse_time(sorted_records[i].record_time)

            if prev_time and curr_time:
                gap_hours = (curr_time - prev_time).total_seconds() / 3600
                if gap_hours > self.MAX_GAP_HOURS:
                    gaps.append({
                        "before_record": sorted_records[i-1],
                        "after_record": sorted_records[i],
                        "gap_hours": gap_hours
                    })

        return gaps

    def execute(self, patient_record: PatientRecord) -> RuleResult | None:
        """检测护理记录时间线是否断裂"""
        if not patient_record.nursing_records or len(patient_record.nursing_records) < 2:
            return None

        gaps = self._find_time_gaps(patient_record.nursing_records)
        if not gaps:
            return None

        # 记录最严重的时间断裂
        worst_gap = max(gaps, key=lambda x: x["gap_hours"])
        gap_info = f"护理记录时间间隔{worst_gap['gap_hours']:.1f}小时（规定不超过{self.MAX_GAP_HOURS}小时）"

        return RuleResult(
            rule_name=self.name,
            rule_description=self.description,
            patient_id=patient_record.patient_id,
            patient_name=patient_record.name,
            category=self.category.value,
            severity=self.severity.value,
            defect_details=gap_info,
            suggestion="补充缺失时段的护理记录，确保护理记录时间连续完整",
            related_records=[
                f"断裂前记录: {worst_gap['before_record'].record_time} - {worst_gap['before_record'].content[:30]}...",
                f"断裂后记录: {worst_gap['after_record'].record_time} - {worst_gap['after_record'].content[:30]}..."
            ]
        )


class Rule_Nursing_Record_Missing(Rule):
    """护理记录缺失检测：检查关键护理节点是否有记录"""

    # 关键事件类型，住院期间应出现
    KEY_EVENT_TYPES = ["入院", "出院", "手术", "特殊检查", "转科", "死亡"]

    def __init__(self):
        super().__init__(RuleMetadata(
            name="护理记录缺失",
            description="关键护理节点缺少护理记录",
            category=RuleCategory.NURSING,
            severity=RuleSeverity.HIGH
        ))

    def _has_key_event(self, records: list[NursingRecord], event_type: str) -> bool:
        """检查是否有特定类型关键事件的记录"""
        for record in records:
            if event_type in record.content or (record.record_type and event_type in record.record_type):
                return True
        return False

    def _detect_missing_events(self, patient_record: PatientRecord) -> list[str]:
        """检测缺失的关键事件记录"""
        missing = []
        nursing_records = patient_record.nursing_records

        for event in self.KEY_EVENT_TYPES:
            if not self._has_key_event(nursing_records, event):
                # 检查病历中是否存在该事件
                if event == "入院" and patient_record.admission_date:
                    missing.append(event)
                elif event == "出院" and patient_record.discharge_date:
                    missing.append(event)
                elif event == "手术" and patient_record.procedures:
                    missing.append(event)
                elif event in ["特殊检查", "转科"] and patient_record.extra:
                    if patient_record.extra.get(event):
                        missing.append(event)

        return missing

    def execute(self, patient_record: PatientRecord) -> RuleResult | None:
        """检测护理记录是否缺失关键事件"""
        if not patient_record.nursing_records:
            return RuleResult(
                rule_name=self.name,
                rule_description=self.description,
                patient_id=patient_record.patient_id,
                patient_name=patient_record.name,
                category=self.category.value,
                severity=self.severity.value,
                defect_details="该患者无任何护理记录",
                suggestion="立即补充完整护理记录，包括入院评估、住院期间观察、出院指导等",
                related_records=[]
            )

        missing_events = self._detect_missing_events(patient_record)
        if not missing_events:
            return None

        return RuleResult(
            rule_name=self.name,
            rule_description=self.description,
            patient_id=patient_record.patient_id,
            patient_name=patient_record.name,
            category=self.category.value,
            severity=self.severity.value,
            defect_details=f"以下关键护理节点缺少记录：{', '.join(missing_events)}",
            suggestion="补充缺失关键事件的护理记录，确保护理记录完整覆盖住院全过程",
            related_records=[f"缺失事件类型: {', '.join(missing_events)}"]
        )


class Rule_Nursing_Time_Contradiction(Rule):
    """护理记录时间矛盾检测：检查护理记录时间是否与实际事件时间矛盾"""

    def __init__(self):
        super().__init__(RuleMetadata(
            name="护理记录时间矛盾",
            description="护理记录时间与实际事件时间不符",
            category=RuleCategory.NURSING,
            severity=RuleSeverity.HIGH
        ))

    def _parse_time(self, time_str: str) -> datetime | None:
        """解析时间字符串"""
        formats = [
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d %H:%M",
            "%Y-%m-%d %H",
            "%Y-%m-%d",
        ]
        for fmt in formats:
            try:
                return datetime.strptime(time_str, fmt)
            except ValueError:
                continue
        return None

    def _check_time_contradictions(self, patient_record: PatientRecord) -> list[str]:
        """检测时间矛盾"""
        contradictions = []
        nursing_records = patient_record.nursing_records

        admission_time = self._parse_time(patient_record.admission_date)
        discharge_time = self._parse_time(patient_record.discharge_date) if patient_record.discharge_date else None

        for record in nursing_records:
            record_time = self._parse_time(record.record_time)
            if not record_time:
                continue

            # 检查是否在入院前
            if admission_time and record_time < admission_time:
                contradictions.append(
                    f"护理记录时间({record.record_time})早于入院时间({patient_record.admission_date})"
                )

            # 检查是否在出院后
            if discharge_time and record_time > discharge_time:
                contradictions.append(
                    f"护理记录时间({record.record_time})晚于出院时间({patient_record.discharge_date})"
                )

            # 检查护理记录中提及的时间与实际记录时间是否矛盾
            content = record.content
            if "入院" in content and admission_time:
                # 检查内容中是否提及入院相关但时间不符
                if "入院后" in content or "入院时" in content:
                    # 简化检查：默认不矛盾
                    pass

        # 检查手术时间与护理记录时间
        for proc in patient_record.procedures:
            if proc.procedure_date:
                proc_time = self._parse_time(proc.procedure_date)
                if proc_time:
                    # 查找手术前后的护理记录
                    pre_op_records = [r for r in nursing_records
                                     if self._parse_time(r.record_time) and
                                     (proc_time - self._parse_time(r.record_time)).total_seconds() / 3600 < 1 and
                                     proc_time > self._parse_time(r.record_time)]
                    post_op_records = [r for r in nursing_records
                                      if self._parse_time(r.record_time) and
                                      (self._parse_time(r.record_time) - proc_time).total_seconds() / 3600 < 24 and
                                      self._parse_time(r.record_time) > proc_time]

                    # 如果有手术但无术前或术后24小时内护理记录，也视为一种矛盾
                    # （简化处理，实际应结合手术类型判断）
                    if not pre_op_records and not post_op_records and len(nursing_records) > 0:
                        # 不标记为矛盾，因为可能手术很小不需要特别护理记录
                        pass

        return contradictions

    def execute(self, patient_record: PatientRecord) -> RuleResult | None:
        """检测护理记录时间矛盾"""
        if not patient_record.nursing_records:
            return None

        contradictions = self._check_time_contradictions(patient_record)
        if not contradictions:
            return None

        return RuleResult(
            rule_name=self.name,
            rule_description=self.description,
            patient_id=patient_record.patient_id,
            patient_name=patient_record.name,
            category=self.category.value,
            severity=self.severity.value,
            defect_details="; ".join(contradictions[:3]),  # 最多显示3条
            suggestion="核实护理记录时间准确性，确保记录时间与实际事件时间一致",
            related_records=[f"护理记录条数: {len(patient_record.nursing_records)}"]
        )


class Rule_Nursing_Critical_Event_Missing(Rule):
    """关键事件未记录检测：检查生命体征异常、特殊处理等关键事件是否记录"""

    # 关键内容关键词
    CRITICAL_KEYWORDS = [
        "高热", "发热", "体温升高", "体温>38", "体温39",
        "低血压", "血压下降", "BP<", "血压80",
        "高血压危象", "血压升高", "BP>",
        "心率失常", "心率>100", "心率<60", "HR>",
        "呼吸困难", "SpO2<", "血氧下降",
        "意识障碍", "昏迷", "呼之不应",
        "大出血", "出血不止", "呕血", "便血",
        "过敏性休克", "过敏反应", " anaphyl",
        "心脏骤停", "室颤", "心室颤动",
        "抢救", "急症", "紧急"
    ]

    def __init__(self):
        super().__init__(RuleMetadata(
            name="关键事件未记录",
            description="护理记录中提及的关键事件缺少详细记录",
            category=RuleCategory.NURSING,
            severity=RuleSeverity.MEDIUM
        ))

    def _has_critical_event_mentioned(self, content: str) -> bool:
        """检查内容是否提及关键事件"""
        content_lower = content.lower()
        for keyword in self.CRITICAL_KEYWORDS:
            if keyword.lower() in content_lower or keyword in content:
                return True
        return False

    def _has_follow_up(self, records: list[NursingRecord], critical_content: str, current_time: str) -> bool:
        """检查关键事件后是否有后续跟踪记录"""
        current_idx = -1
        for i, r in enumerate(records):
            if r.record_time == current_time and r.content == critical_content:
                current_idx = i
                break

        if current_idx < 0 or current_idx >= len(records) - 1:
            return False

        # 检查后续记录是否提及处理或观察
        for i in range(current_idx + 1, len(records)):
            follow_up = records[i].content.lower()
            # 检查是否有处理、观察、监测等关键词
            if any(kw in follow_up for kw in ["处理", "观察", "监测", "复测", "复查", "继续", "已处理", "遵医嘱"]):
                return True
        return False

    def _detect_untracked_critical_events(self, patient_record: PatientRecord) -> list[dict]:
        """检测未被跟踪的关键事件"""
        untracked = []
        records = patient_record.nursing_records

        for record in records:
            if self._has_critical_event_mentioned(record.content):
                if not self._has_follow_up(records, record.content, record.record_time):
                    untracked.append({
                        "time": record.record_time,
                        "content": record.content,
                        "nurse": record.nurse
                    })

        return untracked

    def execute(self, patient_record: PatientRecord) -> RuleResult | None:
        """检测关键事件是否被跟踪记录"""
        if not patient_record.nursing_records:
            return None

        untracked_events = self._detect_untracked_critical_events(patient_record)
        if not untracked_events:
            return None

        # 只显示前3个未跟踪事件
        display_events = untracked_events[:3]
        event_details = "; ".join([
            f"{e['time']}: {e['content'][:30]}..." for e in display_events
        ])

        return RuleResult(
            rule_name=self.name,
            rule_description=self.description,
            patient_id=patient_record.patient_id,
            patient_name=patient_record.name,
            category=self.category.value,
            severity=self.severity.value,
            defect_details=f"发现{len(untracked_events)}个关键事件缺少后续跟踪记录：{event_details}",
            suggestion="对关键事件（如异常生命体征）应持续跟踪记录，包括处理措施和观察结果",
            related_records=[
                f"未跟踪事件数: {len(untracked_events)}",
                *[f"事件{e['time']}: {e['content'][:50]}" for e in display_events]
            ]
        )