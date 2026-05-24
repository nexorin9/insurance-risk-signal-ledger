# Medical Insurance Risk Signal Ledger

## Project Overview

The Medical Insurance Risk Signal Ledger is a tool for **proactively detecting peripheral violation signals**, helping medical insurance office staff identify potential compliance risks in real time as events occur, reducing post-incidental deductions.

## Core Value

- **Proactive Signal Detection**: Unlike traditional audit systems that detect issues after the fact, this system captures "peripheral violation" signals at the moment of occurrence
- **Configurable Rule DSL**: Administrators can flexibly adjust rule thresholds with conflict detection support
- **Cross-Order Correlation Analysis**: Detects association violations that cannot be found in single-order analysis, such as "joint injection + surgical procedure mismatch"

## Target Users

- Medical Insurance Office Staff (daily inspection)
- Department Operations Managers (receiving attribution results)

## Quick Start

### Installation

```bash
pip install -r requirements.txt
```

### Usage

```bash
python -m src.cli --orders data/his_orders_sample.csv --rules data/insurance_rules_sample.json --output output/risk_signals.csv
```

## Project Structure

```
insurance-risk-signal-ledger/
├── data/               # Sample data directory
├── src/                # Source code
│   ├── models.py       # Pydantic data models
│   ├── parser.py       # CSV/JSON parsing module
│   ├── rule_dsl.py     # Rule DSL engine
│   ├── risk_engine.py  # Risk detection engine
│   └── output.py       # Output generator
├── templates/          # HTML templates
├── tests/              # Unit tests
├── README.md           # This file
└── requirements.txt    # Dependencies
```

## Core Modules

1. **Data Parsing Module** (`src/parser.py`): Dual-channel CSV parsing (HIS orders + insurance rules JSON), field standardization and validation
2. **Rule DSL Engine** (`src/rule_dsl.py`): JSON DSL rule loading, multi-condition combination evaluation, rule conflict detection
3. **Association Rule Risk Detection Engine** (`src/risk_engine.py`): Cross-order correlation analysis, time window aggregation detection, non-trivial risk scoring
4. **Output Generation Module** (`src/output.py`): Risk signal CSV ledger generator, lightweight embedded HTML cards

## 30-Second Demo Story

Every morning, Xiao Zhang, a staff member at the medical insurance office, logs into the system and imports the previous day's HIS order CSV (50 records). The system detects 3 risk signals, including 1 case of "peripheral violation" where an orthopedic patient P123456 had both joint injection and surgical procedures prescribed within 15 minutes. Xiao Zhang immediately contacts the orthopedic department manager for verification, confirming a case of split billing. This saved approximately 5,000 yuan in post-incidental deductions that month.

## Architecture

```
┌─────────────┐     ┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│  HIS CSV   │────▶│   Parser    │────▶│  Rule DSL   │────▶│ Risk Engine │
└─────────────┘     └──────────────┘     └──────────────┘     └──────────────┘
                                          ┌──────────────┐
┌─────────────┐     ┌──────────────┐     └──────────────┘     ┌──────────────┐
│ Rules JSON │────▶│Rule Loader  │────▶│Rule Evaluator│────▶│   Output    │
└─────────────┘     └──────────────┘     └──────────────┘     └──────────────┘
```

- **Parser**: Parses HIS order CSV and insurance rules JSON, unifies field formats
- **Rule Loader**: Loads rule DSL with validation and conflict detection
- **Risk Engine**: Core detection engine supporting single-order and cross-order correlation analysis
- **Output**: Exports risk signals to CSV/JSON/HTML formats

## FAQ

**Q: What output formats are supported?**
A: CSV, JSON, and HTML report formats are supported, specified via the `--format` parameter.

**Q: How to adjust risk thresholds?**
A: Modify parameters such as `time_window` and `min_count` in `data/insurance_rules_sample.json` to adjust detection sensitivity.

**Q: Does it support WeCom (Enterprise WeChat) push notifications?**
A: Yes, Webhook push is supported (requires a real Webhook URL configuration). Mock mode is used by default, logging to files.

## Data Contract

### HIS Orders

| Field | Type | Description |
|-------|------|-------------|
| order_id | string | Unique order identifier |
| patient_id | string | Patient ID (anonymized format PXXXXXX) |
| item_code | string | Item code |
| charge_code | string | Billing code |
| dept | string | Department |
| prescribe_time | string | Prescription time |

### Insurance Rules

| Field | Type | Description |
|-------|------|-------------|
| rule_id | string | Unique rule identifier |
| condition_set | object | Condition set |
| risk_level | string | Risk level |
| description | string | Rule description |

### Risk Signals

| Field | Type | Description |
|-------|------|-------------|
| order_id | string | Associated order ID |
| risk_type | string | Risk type |
| risk_level | string | Risk level |
| detected_at | string | Detection time |
| suggestion | string | Suggestion |

## Sample Data Description

This project provides anonymized sample data for demonstration and testing:

- `data/his_orders_sample.csv`: 57 HIS order records containing 2-3 peripheral violations (joint injection + surgical mismatch, urology department multiple procedures, emergency department high-risk operations, orthopedic multiple joint injections)
- `data/insurance_rules_sample.json`: 5 insurance rules covering joint injection + surgical mismatch, OB/GYN over-examination, urology department item substitution, emergency department high-risk operations, orthopedic off-label use

In sample data, `patient_id` uses `PXXXXXX` format for anonymization, and dates using 2024-05-15 are fictional data for demonstration purposes.

## License

MIT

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
