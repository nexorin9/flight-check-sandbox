# Flight Check Quality Control Sandbox Simulator

Reverse-modeling the quality control logic of unannounced inspections into enumerable detection rules. Input desensitized medical record data and output a list of "defect points most likely to be discovered during inspection" along with rectification suggestions, enabling hospitals to rectify issues in advance.

## Project Overview

This tool addresses the hospital unannounced inspection (follow-up inspection) scenario by transforming the inspection logic of quality control experts into executable rule engines. By inputting desensitized medical record data, the system automatically detects potential defect points, helping hospitals discover and rectify issues before formal inspections.

### Core Features

- **Pure Rule Engine Driven**: No LLM dependency, based on deterministic logic, with interpretable detection results
- **Multi-Dimensional Detection**: Covers 7 major categories including diagnosis, procedure, medication, nursing, informed consent, medical record front page, and laboratory
- **Priority Classification**: Automatically classifies defects into high/medium/low priority for efficient rectification resource allocation
- **Rectification Suggestion Generation**: Generates specific rectification suggestions for each defect point
- **Multi-Format Export**: Supports JSON/CSV/HTML format export for detection reports

## Technical Architecture

- **Rule Engine**: Implemented in Python, supports rule registration, batch execution, and result aggregation
- **CLI Interface**: Based on the Rich library, supports colorized output, progress bars, and table display
- **Data Model**: Supports desensitized medical record data in JSON/CSV format

## Directory Structure

```
flight-check-sandbox/
├── data/              # Sample desensitized medical record data
├── templates/         # HTML report templates
├── rules/             # Detection rule implementations
├── src/               # Core source code
│   ├── models.py      # Medical record data model
│   ├── data_loader.py # Data loader
│   ├── priority_classifier.py # Priority classifier
│   ├── suggestion_generator.py # Rectification suggestion generator
│   ├── exporter.py    # Export functionality
│   └── main.py        # CLI main program
├── tests/             # Unit tests
├── scripts/           # Helper scripts
├── docs/              # Documentation
├── requirements.txt   # Python dependencies
└── README.md
```

## Installation

```bash
pip install -r requirements.txt
```

## Usage

### Basic Usage

```bash
python -m src.main --input data/sample_normal.json
```

### Specify Rule Category

```bash
python -m src.main --input data/ --category diagnosis
```

### Specify Severity

```bash
python -m src.main --input data/ --severity HIGH
```

### Export Reports

```bash
# JSON export
python -m src.main --input data/ --output report.json --format json

# CSV export
python -m src.main --input data/ --output report.csv --format csv

# HTML report
python -m src.main --input data/ --output report.html --format html
```

### View Detailed Suggestions

```bash
python -m src.main --input data/ --detail <defectID>
```

### Statistics

```bash
python -m src.main --input data/ --stats
```

## Detection Rule Categories

| Category | Description |
|----------|-------------|
| diagnosis | Diagnosis related (missing, mismatch, contradiction, etc.) |
| procedure | Procedure record related (missing, time anomaly, personnel mismatch, etc.) |
| medication | Medication related (no indication, dosage anomaly, interactions, etc.) |
| nursing | Nursing record related (timeline breaks, missing records, etc.) |
| consent | Informed consent related (missing, time anomaly, etc.) |
| frontpage | Medical record front page related (required fields, ICD codes, etc.) |
| lab | Laboratory results related (abnormal value handling, missing reports, etc.) |

## Sample Data

Sample desensitized medical record data is located in the `data/` directory:

- `sample_normal.json` - Normal medical record
- `sample_diagnosis_issues.json` - Medical record with diagnosis issues
- `sample_procedure_issues.json` - Medical record with procedure issues
- `sample_medication_issues.json` - Medical record with medication issues
- `sample_nursing_issues.json` - Medical record with nursing record issues
- `sample_consent_issues.json` - Medical record with consent issues
- `sample_multiple_issues.json` - Medical record with multiple defect categories

## Development

### Run Tests

```bash
pytest tests/
```

### Code Linting

```bash
ruff check src/ rules/
```

### Generate Sample Data

```bash
python scripts/generate_sample_data.py --count 100 --output data/
```

## License

MIT License

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
