# 飞行检查质控沙盘推演器

将飞行检查的质控逻辑逆向建模为可枚举的检测规则，输入脱敏病历数据，输出「最可能被检查发现的缺陷点」列表 + 整改建议，供医院提前整改。

## 项目简介

本工具针对医院飞行检查（跟踪检查）场景，将质控专家的检查逻辑转化为可执行的规则引擎。通过输入脱敏病历数据，系统自动检测潜在的缺陷点，帮助医院在正式检查前发现并整改问题。

### 核心特性

- **纯规则引擎驱动**：不依赖 LLM，基于确定性逻辑，检测结果可解释
- **多维度检测**：覆盖诊断、手术、用药、护理、知情同意、病案首页、检验等 7 大类
- **优先级分类**：自动将缺陷分为高/中/低优先级，便于整改资源分配
- **整改建议生成**：针对每个缺陷点生成具体的整改建议
- **多格式导出**：支持 JSON/CSV/HTML 格式导出检测报告

## 技术架构

- **规则引擎**：Python 实现，支持规则注册、批量执行、结果聚合
- **CLI 界面**：基于 Rich 库，支持彩色输出、进度条、表格展示
- **数据模型**：支持 JSON/CSV 格式的脱敏病历数据

## 目录结构

```
flight-check-sandbox/
├── data/              # 示例脱敏病历数据
├── templates/         # HTML 报告模板
├── rules/             # 检测规则实现
├── src/               # 核心源代码
│   ├── models.py      # 病历数据模型
│   ├── data_loader.py # 数据加载器
│   ├── priority_classifier.py # 优先级分类器
│   ├── suggestion_generator.py # 整改建议生成器
│   ├── exporter.py    # 导出功能
│   └── main.py        # CLI 主程序
├── tests/             # 单元测试
├── scripts/           # 辅助脚本
├── docs/              # 文档
├── requirements.txt   # Python 依赖
└── README.md
```

## 安装

```bash
pip install -r requirements.txt
```

## 使用方法

### 基本用法

```bash
python -m src.main --input data/sample_normal.json
```

### 指定规则类别

```bash
python -m src.main --input data/ --category diagnosis
```

### 指定严重程度

```bash
python -m src.main --input data/ --severity HIGH
```

### 导出报告

```bash
# JSON 导出
python -m src.main --input data/ --output report.json --format json

# CSV 导出
python -m src.main --input data/ --output report.csv --format csv

# HTML 报告
python -m src.main --input data/ --output report.html --format html
```

### 查看详细建议

```bash
python -m src.main --input data/ --detail <缺陷ID>
```

### 统计信息

```bash
python -m src.main --input data/ --stats
```

## 检测规则类别

| 类别 | 说明 |
|------|------|
| diagnosis | 诊断相关（缺失、不匹配、矛盾等） |
| procedure | 手术记录相关（缺失、时间异常、人员不符等） |
| medication | 用药相关（无适应证、剂量异常、相互作用等） |
| nursing | 护理记录相关（时间线断裂、记录缺失等） |
| consent | 知情同意相关（缺失、时间异常等） |
| frontpage | 病案首页相关（必填字段、ICD编码等） |
| lab | 检验结果相关（异常值处理、报告缺失等） |

## 示例数据

示例脱敏病历数据位于 `data/` 目录：

- `sample_normal.json` - 正常病历
- `sample_diagnosis_issues.json` - 诊断问题病历
- `sample_procedure_issues.json` - 手术记录问题病历
- `sample_medication_issues.json` - 用药问题病历
- `sample_nursing_issues.json` - 护理记录问题病历
- `sample_consent_issues.json` - 知情同意问题病历
- `sample_multiple_issues.json` - 多类缺陷病历

## 开发

### 运行测试

```bash
pytest tests/
```

### 代码检查

```bash
ruff check src/ rules/
```

### 生成示例数据

```bash
python scripts/generate_sample_data.py --count 100 --output data/
```

## 许可证

MIT License

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |