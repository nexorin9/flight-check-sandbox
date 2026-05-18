"""
病历数据加载器
支持从 CSV/JSON 文件加载脱敏病历数据
"""

import json
import csv
from pathlib import Path
from typing import List, Optional, Dict, Any, Union
from .models import PatientRecord, dict_to_patient


class DataLoadError(Exception):
    """数据加载异常"""
    pass


class DataLoader:
    """病历数据加载器"""

    def __init__(self, data_dir: str = "data"):
        self.data_dir = Path(data_dir)
        self.loaded_records: List[PatientRecord] = []

    def load_json(self, file_path: Union[str, Path]) -> List[PatientRecord]:
        """
        从 JSON 文件加载病历数据

        Args:
            file_path: JSON 文件路径

        Returns:
            PatientRecord 列表

        Raises:
            DataLoadError: 加载失败时抛出
        """
        path = Path(file_path)
        if not path.exists():
            raise DataLoadError(f"文件不存在: {path}")

        try:
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except json.JSONDecodeError as e:
            raise DataLoadError(f"JSON 解析失败 {path}: {e}")
        except Exception as e:
            raise DataLoadError(f"读取文件失败 {path}: {e}")

        records = []
        # 支持单条记录或多条记录（列表）
        if isinstance(data, dict):
            data = [data]
        if not isinstance(data, list):
            raise DataLoadError(f"JSON 数据格式错误，期望 dict 或 list，实际: {type(data)}")

        for idx, item in enumerate(data):
            try:
                record = dict_to_patient(item)
                records.append(record)
            except Exception as e:
                raise DataLoadError(f"解析第 {idx + 1} 条记录失败: {e}")

        return records

    def load_csv(self, file_path: Union[str, Path]) -> List[PatientRecord]:
        """
        从 CSV 文件加载病历数据

        Args:
            file_path: CSV 文件路径

        Returns:
            PatientRecord 列表

        Raises:
            DataLoadError: 加载失败时抛出
        """
        path = Path(file_path)
        if not path.exists():
            raise DataLoadError(f"文件不存在: {path}")

        records = []
        try:
            with open(path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for idx, row in enumerate(reader):
                    try:
                        record = self._parse_csv_row(row)
                        records.append(record)
                    except Exception as e:
                        raise DataLoadError(f"解析第 {idx + 1} 行失败: {e}")
        except csv.Error as e:
            raise DataLoadError(f"CSV 读取失败 {path}: {e}")
        except Exception as e:
            raise DataLoadError(f"读取文件失败 {path}: {e}")

        return records

    def _parse_csv_row(self, row: Dict[str, str]) -> PatientRecord:
        """解析 CSV 行"""
        # JSON 字段（复杂结构）
        diagnoses_json = row.get('diagnoses', '')
        procedures_json = row.get('procedures', '')
        medications_json = row.get('medications', '')
        nursing_records_json = row.get('nursing_records', '')
        informed_consents_json = row.get('informed_consents', '')
        lab_results_json = row.get('lab_results', '')

        def parse_json_field(json_str: str):
            if not json_str or json_str.strip() == '':
                return []
            try:
                parsed = json.loads(json_str)
                return parsed if isinstance(parsed, list) else [parsed]
            except json.JSONDecodeError:
                return []

        data = {
            'patient_id': row.get('patient_id', ''),
            'name': row.get('name', ''),
            'age': int(row.get('age', 0)) if row.get('age') else 0,
            'gender': row.get('gender', '未知'),
            'admission_date': row.get('admission_date', ''),
            'discharge_date': row.get('discharge_date') or None,
            'department': row.get('department') or None,
            'ward': row.get('ward') or None,
            'bed_number': row.get('bed_number') or None,
            'attending_physician': row.get('attending_physician') or None,
            'diagnoses': parse_json_field(diagnoses_json),
            'procedures': parse_json_field(procedures_json),
            'medications': parse_json_field(medications_json),
            'nursing_records': parse_json_field(nursing_records_json),
            'informed_consents': parse_json_field(informed_consents_json),
            'lab_results': parse_json_field(lab_results_json),
        }

        return dict_to_patient(data)

    def load_file(self, file_path: Union[str, Path]) -> List[PatientRecord]:
        """
        根据文件扩展名自动选择加载方式

        Args:
            file_path: 文件路径

        Returns:
            PatientRecord 列表
        """
        path = Path(file_path)
        suffix = path.suffix.lower()

        if suffix == '.json':
            return self.load_json(path)
        elif suffix == '.csv':
            return self.load_csv(path)
        else:
            raise DataLoadError(f"不支持的文件格式: {suffix}，仅支持 .json 和 .csv")

    def load_batch(self, file_paths: List[Union[str, Path]]) -> List[PatientRecord]:
        """
        批量加载多个文件

        Args:
            file_paths: 文件路径列表

        Returns:
            所有文件的 PatientRecord 列表
        """
        all_records = []
        errors = []

        for file_path in file_paths:
            try:
                records = self.load_file(file_path)
                all_records.extend(records)
            except DataLoadError as e:
                errors.append(str(e))

        if errors:
            raise DataLoadError(f"批量加载完成，但有 {len(errors)} 个错误: {'; '.join(errors)}")

        return all_records

    def load_directory(self, dir_path: Optional[Union[str, Path]] = None,
                       pattern: str = "*.json") -> List[PatientRecord]:
        """
        加载目录下所有匹配的文件

        Args:
            dir_path: 目录路径，默认为 self.data_dir
            pattern: 文件匹配模式

        Returns:
            所有匹配文件的 PatientRecord 列表
        """
        if dir_path is None:
            dir_path = self.data_dir
        else:
            dir_path = Path(dir_path)

        if not dir_path.exists():
            raise DataLoadError(f"目录不存在: {dir_path}")

        if not dir_path.is_dir():
            raise DataLoadError(f"路径不是目录: {dir_path}")

        file_paths = list(dir_path.glob(pattern))
        if not file_paths:
            # 也尝试 csv
            file_paths = list(dir_path.glob("*.csv"))

        if not file_paths:
            raise DataLoadError(f"目录下没有找到匹配 {pattern} 的文件: {dir_path}")

        return self.load_batch(file_paths)


def create_sample_data() -> List[Dict[str, Any]]:
    """
    创建示例脱敏病历数据（用于测试和演示）

    Returns:
        示例病历数据列表
    """
    from .models import (
        Diagnosis, Procedure, Medication, NursingRecord,
        InformedConsent, LabResult, DiagnosisType, Gender
    )

    samples = []

    # 样本1：正常病历
    normal = {
        "patient_id": "P001",
        "name": "张三",
        "age": 45,
        "gender": "男",
        "admission_date": "2024-01-15",
        "discharge_date": "2024-01-22",
        "department": "消化内科",
        "ward": "消化内科病区",
        "bed_number": "A-15",
        "attending_physician": "李主任",
        "diagnoses": [
            {
                "diagnosis_name": "急性阑尾炎",
                "diagnosis_type": "主诊断",
                "icd_code": "K35.900",
                "onset_date": "2024-01-15"
            },
            {
                "diagnosis_name": "高血压1级",
                "diagnosis_type": "次诊断",
                "icd_code": "I10.x00"
            }
        ],
        "procedures": [
            {
                "procedure_name": "腹腔镜阑尾切除术",
                "procedure_code": "47.0100",
                "procedure_date": "2024-01-16",
                "surgeon": "李主任",
                "assistant": "王医生",
                "anesthesiologist": "赵医生",
                "operating_room": "3号手术室",
                "duration_minutes": 90,
                "postop_notes": "手术顺利，术后恢复良好"
            }
        ],
        "medications": [
            {
                "drug_name": "头孢呋辛",
                "dosage": "1.5g",
                "route": "静脉滴注",
                "frequency": "每日2次",
                "start_date": "2024-01-15",
                "end_date": "2024-01-20",
                "indication": "预防感染",
                "prescriber": "李主任"
            }
        ],
        "nursing_records": [
            {
                "record_time": "2024-01-15 08:00",
                "record_type": "入院评估",
                "content": "患者神志清，精神可，生命体征平稳",
                "nurse": "护士长"
            },
            {
                "record_time": "2024-01-15 14:00",
                "record_type": "术前准备",
                "content": "术前准备完成，备皮成功",
                "nurse": "护士A"
            }
        ],
        "informed_consents": [
            {
                "consent_type": "手术知情同意",
                "signing_date": "2024-01-15",
                "signer": "张三",
                "relationship": "本人",
                "is_guardian": False
            }
        ],
        "lab_results": [
            {
                "test_item": "血常规",
                "test_value": "WBC 12.5×10^9/L",
                "unit": "×10^9/L",
                "reference_range": "4-10",
                "test_date": "2024-01-15",
                "is_abnormal": True,
                "clinical_action": "考虑感染，术前抗生素"
            }
        ]
    }
    samples.append(normal)

    # 样本2：诊断问题（主诊断缺失）
    diag_issue = {
        "patient_id": "P002",
        "name": "李四",
        "age": 60,
        "gender": "女",
        "admission_date": "2024-02-01",
        "discharge_date": "2024-02-10",
        "department": "心内科",
        "diagnoses": [
            {
                "diagnosis_name": "冠心病",
                "diagnosis_type": "可疑诊断",
                "icd_code": "I25.100"
            }
        ],
        "procedures": [],
        "medications": [
            {
                "drug_name": "阿司匹林",
                "dosage": "100mg",
                "route": "口服",
                "frequency": "每日1次",
                "start_date": "2024-02-01",
                "indication": "抗血小板",
                "prescriber": "心内科"
            }
        ],
        "nursing_records": [],
        "informed_consents": [],
        "lab_results": []
    }
    samples.append(diag_issue)

    return samples


def save_sample_data(output_dir: Union[str, Path] = "data",
                      include_issues: bool = True) -> List[Path]:
    """
    保存示例数据到文件

    Args:
        output_dir: 输出目录
        include_issues: 是否包含有问题的样本

    Returns:
        保存的文件路径列表
    """
    from pathlib import Path
    import os

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    samples = create_sample_data()
    saved_files = []

    # 保存正常样本
    normal_file = output_path / "sample_normal.json"
    with open(normal_file, 'w', encoding='utf-8') as f:
        json.dump([samples[0]], f, ensure_ascii=False, indent=2)
    saved_files.append(normal_file)

    # 保存问题样本
    if include_issues and len(samples) > 1:
        issue_file = output_path / "sample_diagnosis_issues.json"
        with open(issue_file, 'w', encoding='utf-8') as f:
            json.dump([samples[1]], f, ensure_ascii=False, indent=2)
        saved_files.append(issue_file)

    return saved_files


if __name__ == "__main__":
    # 测试加载
    loader = DataLoader()

    # 生成示例数据
    print("生成示例数据...")
    saved = save_sample_data()
    print(f"已保存到: {saved}")

    # 测试加载
    print("\n测试加载 JSON...")
    records = loader.load_file(saved[0])
    print(f"加载了 {len(records)} 条病历")
    for r in records:
        print(f"  - {r.patient_id}: {r.name}")