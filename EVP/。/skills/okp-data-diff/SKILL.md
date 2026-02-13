---
name: okp-data-diff
description: (数据比对) 专用于对比 OKP 多环境数据库 (SIT/UAT/Premain) 之间特定表的数据差异。支持对比表数据 (data diff) 并生成差异报告。
---

## Capabilities

该 Skill 能够对比两个不同环境（如 SIT 和 UAT）中相同表名的数据差异。它会基于指定的主键（Key）对齐行，并比较选定列的数值。

## Environments

环境配置 (Environment Configuration) 现已移至 `config.json` 文件中，支持自定义。默认配置如下：

| Environment | Database Name | Server IP | Port |
|:---:|:---:|:---:|:---:|
| **SIT** | `okp2` | `10.0.0.1` | 51502 |
| **UAT** | `okp` | `10.0.0.1` | 51508 |
| **Premain** | `okp_2_251025_2` | `10.0.0.1` | 51508 |
| **Prod** | `OKP_PRD` | `10.0.0.1` | 51569 |

## Configuration

可以通过修改 `config.json` 文件来调整环境连接信息和凭证。
默认情况下，脚本会在 Skill 根目录下寻找 `config.json`。

也可以通过命令行参数指定配置文件路径：
- `--config`: 配置文件路径 (Path to configuration JSON file)。

## Parameters

执行比对时需提供以下参数：

- `--table`: 目标表名 (Target table name)。
- `--key`: 用于行匹配的主键或唯一列 (Primary key or unique column for row matching)。
- `--columns`: 可选参数，指定要比对的列（逗号分隔）。如果不指定，则比对除排除列外的所有列。
- `--config`: 可选，指定配置文件路径。

## Usage

使用示例：

```bash
python .opencode/skills/okp-data-diff/scripts/data_diff.py --source SIT --target UAT --table Users --key UserId --columns UserName,Email
```

或者指定配置文件：

```bash
python .opencode/skills/okp-data-diff/scripts/data_diff.py --config /path/to/my_config.json --source SIT --target UAT --table Users --key UserId
```

## Output

比对结果将生成 Excel 报告，包含以下颜色标识：

- **蓝色 (Blue)**: 源环境 (Source) 的数据。
- **绿色 (Green)**: 目标环境 (Target) 的数据。
- **黄色 (Yellow)**: 检测到差异 (Difference) 的单元格。

## Limitations

- **行数限制**: 不建议对比超过 1,000,000 (1M) 行的数据表。
- **列类型限制**: 自动忽略 BLOB、IMAGE 等大字段列。
