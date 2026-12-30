<div align="center">

[English](README.md) · **简体中文** · [持续集成](https://github.com/llwwx/PredAlignFolio/actions/workflows/ci.yml)

<img src="assets/banner.zh-CN.svg" alt="PredAlignFolio · 样本对齐后，哪一类仍在漏检？" width="100%">

**按 ID 对齐预测和真实标签 CSV，核对各类召回率并定位未达标类别的误判方向。**

[快速开始](#快速开始) · [集成示例](#集成示例) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [开发验证](#开发验证)

</div>

## 一分钟试跑

[预测表](examples/pred.csv) 的三个样本中有两个正确。[真值表](examples/truth.csv) 里两条 A 有一条被预测成 B，尽管 ID 全部对齐，A 的召回率仍低于 75%。

在仓库根目录用 Python 3.11 或更高版本运行

```bash
python predalignfolio.py examples/recall.json --json
```

[输入](examples/recall.json) → [完整报告](examples/recall.report.json)，`REVIEW`，退出码 `1`。

<img src="assets/concept.zh-CN.svg" alt="两个 A 样本中有一个被预测成 B。A 类召回率为 50%，低于 75% 的最低要求。" width="100%">

> 先查 A → B 的误判，再调整门槛。三个 ID 均已对齐，差距来自分类结果。

<details>
<summary>查看 JSON 示例</summary>

输入

```json
{"truth_csv":"truth.csv","models":[{"id":"model","csv":"pred.csv"}],"labels":["A","B"],"min_recall":{"A":0.75,"B":1}}
```

报告中的 `summary`

```json
{"truth_samples":3,"models":1,"flagged_models":1,"recall_failures":1}
```

</details>

## 如何阅读混淆计数

在 `min_recall` 中按类别设置 [0, 1] 内的下限。`details.models[0].recall_audit.labels` 按监控类别列出真值样本数、正确数及召回率，恰好等于下限时通过。若指定类别没有真值样本，召回率为 `null`，即使下限是 0 也需复核。`confusions` 将所有类别的错误按真实类别 → 预测类别汇总。

若模型缺少 ID、含多余 ID 或未知标签，该模型的准确率及召回审计均为 `null`，不影响其他模型独立检查。省略 `min_recall` 时只按原有对齐规则检查。

## 为什么用 PredAlignFolio

- 两次导出的行顺序不同。
- 预测表缺少样本。
- 类别超出词表。

## 工作原理

按稳定样本 ID 连接真值和各模型的预测，CSV 行顺序不影响结果。逐模型列出缺失、多余或类别无效的预测 ID，只有覆盖完整、类别合法的模型才计算准确率。

## 快速开始

在仓库根目录使用 **Python 3.11 或更高版本** 即可运行，只需标准库。

```bash
python predalignfolio.py examples/clean.json
python -m pip install .
predalignfolio examples/clean.json --json
```

下一条命令预期返回退出码 1。查看报告即可定位触发复核的原因。

```bash
predalignfolio examples/flagged.json
```

<img src="assets/demo.zh-CN.svg" alt="PredAlignFolio 终端实录，clean.json 退出码 0，flagged.json 退出码 1" width="100%">

## 集成示例

### 只改一处，验证判定边界

在内存中修改通过检查的样例，观察判定如何改变。原文件保持不变。

```python
import json
from pathlib import Path
from predalignfolio import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["models"][0]["csv"] = "bad.csv"
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

预期摘要

```json
{
  "truth_samples": 3,
  "models": 1,
  "flagged_models": 1
}
```

### 持续集成检查

安装后可在流水线中运行通过样例并保存 JSON 报告。将输入路径换成自己的文件即可执行相同检查。

```bash
predalignfolio examples/clean.json --json > report.json
```

## 输入与输出

`truth_csv` 指向真值文件，`models` 的每项给出唯一的模型 `id` 和预测文件 `csv`。路径相对于 JSON 所在目录。CSV 使用 UTF-8，表头只包含 `id` 和 `label` 两列，样本 ID 不可重复。`labels` 是不重复的非空类别字符串列表。

下表列出 [clean.json](examples/clean.json) 和 [flagged.json](examples/flagged.json) 的字段。括号内为集合大小，横线表示该样例未提供此字段。

| 输入字段 | clean | flagged |
| --- | --- | --- |
| `truth_csv` | `truth.csv` | `truth.csv` |
| `models` | 数组 (1) | 数组 (1) |
| `labels` | 数组 (2) | 数组 (2) |

报告包含版本 `schema_version`、布尔判定 `ok`、摘要 `summary` 和明细 `details`。以下为两份样例的实测摘要。

| 摘要字段 | clean | flagged |
| --- | --- | --- |
| `truth_samples` | `3` | `3` |
| `models` | `1` | `1` |
| `flagged_models` | `0` | `1` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## 命令行参考

```text
predalignfolio [-h] [--version] [--json] input
```

使用 `--json` 输出结构化报告，`--version` 查看版本，`-h` 显示帮助。

| 退出码 | 含义 |
| ---: | --- |
| 0 | 输入通过了所配置的检查。 |
| 1 | 输入有效，检查结果需要复核。请查看 `details`。 |
| 2 | 命令或输入有误。请查看标准错误流后再试。 |

## 适用范围与限制

只适用于闭集单标签任务。准确率与逐类召回率都按样本等权计算。真值来源和类别定义由调用方核实，工具不选择阈值或调参。

## 开发验证

<img src="assets/badges.zh-CN.svg" alt="Python 3.11+，仅用标准库，版本 0.1.0，0BSD" width="490">

仓库的[工作流](.github/workflows/ci.yml)覆盖 Linux、Windows、macOS 和 Python 3.11、3.12。可在干净的环境中从仓库根目录用 Bash 复核。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[测试](tests/) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

## 许可证

[Zero-Clause BSD (0BSD)](LICENSE)
