# 医保风险信号台账

## 项目简介

医保风险信号台账是一个用于**事前捕捉外延违规信号**的工具，帮助医保办科员在行为发生时及时发现潜在违规风险，减少事后扣款。

## 核心价值

- **事前信号检测**：区别于传统稽核系统的事后稽核，本系统在行为发生时就捕捉「外延违规」信号
- **规则 DSL 可配置**：管理员可灵活调整规则阈值，支持规则冲突检测
- **跨医嘱关联分析**：检测「关节腔注射+手术操作不符」等单条医嘱无法发现的关联违规

## 目标用户

- 医保办科员（每日巡检）
- 科室经管员（接收归因结果）

## 快速开始

### 安装

```bash
pip install -r requirements.txt
```

### 使用方法

```bash
python -m src.cli --orders data/his_orders_sample.csv --rules data/insurance_rules_sample.json --output output/risk_signals.csv
```

## 项目结构

```
insurance-risk-signal-ledger/
├── data/               # 样例数据目录
├── src/                # 源代码
│   ├── models.py       # Pydantic 数据模型
│   ├── parser.py       # CSV/JSON 解析模块
│   ├── rule_dsl.py     # 规则 DSL 引擎
│   ├── risk_engine.py  # 风险检测引擎
│   └── output.py       # 输出生成器
├── templates/          # HTML 模板
├── tests/              # 单元测试
├── README.md           # 本文件
└── requirements.txt    # 依赖清单
```

## 核心模块

1. **数据解析模块** (`src/parser.py`)：CSV 双通道解析（HIS 医嘱 + 医保规则 JSON），字段标准化与校验
2. **规则 DSL 引擎** (`src/rule_dsl.py`)：JSON DSL 规则加载、多条件组合判断、规则冲突检测
3. **关联规则风险检测引擎** (`src/risk_engine.py`)：跨医嘱关联分析、时间窗口聚集检测、非平凡风险评分
4. **输出生成模块** (`src/output.py`)：风险信号 CSV 台账生成器、轻嵌入 HTML 卡片

## 30 秒演示故事

医保办科员小张每天早上登录系统，导入昨日 HIS 医嘱 CSV（50 条）。系统检测到 3 条风险信号，其中 1 条「骨科患者 P123456 在 15 分钟内同时开具关节腔注射与手术操作」属于外延违规。小张立即联系骨科经管员核实，确认是分解收费问题。当月因此减少了约 5000 元事后扣款。

## 架构说明

```
┌─────────────┐     ┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│  HIS CSV   │────▶│   Parser    │────▶│  Rule DSL   │────▶│ Risk Engine │
└─────────────┘     └──────────────┘     └──────────────┘     └──────────────┘
                                          ┌──────────────┐
┌─────────────┐     ┌──────────────┐     └──────────────┘     ┌──────────────┐
│ Rules JSON │────▶│Rule Loader  │────▶│Rule Evaluator│────▶│   Output    │
└─────────────┘     └──────────────┘     └──────────────┘     └──────────────┘
```

- **Parser**：解析 HIS 医嘱 CSV 和医保规则 JSON，统一字段格式
- **Rule Loader**：加载规则 DSL，支持规则校验和冲突检测
- **Risk Engine**：核心检测引擎，支持单条检测和跨医嘱关联分析
- **Output**：输出风险信号到 CSV/JSON/HTML 格式

## 常见问题 FAQ

**Q: 支持哪些输出格式？**
A: 支持 CSV、JSON 和 HTML 报告三种格式，通过 `--format` 参数指定。

**Q: 如何调整风险阈值？**
A: 可通过修改 `data/insurance_rules_sample.json` 中的 `time_window`、`min_count` 等参数调整检测灵敏度。

**Q: 是否支持企业微信推送？**
A: 是的，支持 Webhook 推送（需配置真实 Webhook URL），默认使用 mock 模式记录到日志。

## 数据契约

### HIS 医嘱

| 字段 | 类型 | 说明 |
|------|------|------|
| order_id | string | 医嘱唯一标识 |
| patient_id | string | 患者ID（脱敏格式 PXXXXXX） |
| item_code | string | 项目代码 |
| charge_code | string | 计费代码 |
| dept | string | 科室 |
| prescribe_time | string | 开嘱时间 |

### 医保规则

| 字段 | 类型 | 说明 |
|------|------|------|
| rule_id | string | 规则唯一标识 |
| condition_set | object | 条件集 |
| risk_level | string | 风险等级 |
| description | string | 规则描述 |

### 风险信号

| 字段 | 类型 | 说明 |
|------|------|------|
| order_id | string | 关联医嘱ID |
| risk_type | string | 风险类型 |
| risk_level | string | 风险等级 |
| detected_at | string | 检测时间 |
| suggestion | string | 建议 |

## 样例数据说明

本项目提供脱敏样例数据用于演示和测试：

- `data/his_orders_sample.csv`：57 条 HIS 医嘱记录，包含 2-3 条外延违规（关节腔注射+手术不符、泌尿科多项操作、急诊科高风险操作、骨科多次关节腔注射）
- `data/insurance_rules_sample.json`：5 条医保规则，覆盖关节腔注射+手术不符、妇产科过度检查、泌尿科串换项目、急诊科高风险操作、骨科超适应症

样例数据中的 `patient_id` 使用 `PXXXXXX` 格式进行脱敏处理，日期使用 2024-05-15 均为演示用途的虚构数据。

## License

MIT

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