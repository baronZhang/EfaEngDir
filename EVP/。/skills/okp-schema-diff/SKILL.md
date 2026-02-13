---
name: okp-schema-diff
description: 对比 OKP 不同环境（SIT/UAT/Premain）之间的数据库结构差异，生成差异报告 (Excel) 和同步 DDL 脚本。适用于 schema 比对、对比数据库结构、发现环境差异及生成 DDL。
---

## Capabilities

支持对 OKP SQL Server 数据库进行深度结构比对，涵盖以下对象（限定在 `dbo` schema 下）：
- **Tables**: 表结构、字段类型、长度、是否为空、默认值。
- **Indexes**: 索引名称、类型、包含字段、唯一性。
- **Views**: 视图定义脚本。
- **Stored Procedures**: 存储过程定义脚本。
- **Functions**: 标量函数及表值函数定义脚本。
- **Triggers**: 触发器定义脚本。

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

## Usage

使用内置的 SQL 查询模板和 Excel 导出工具进行比对。

### 命令行参数

- `source`: 源环境名称 (Source Environment Name)
- `target`: 目标环境名称 (Target Environment Name)
- `--output`: 输出文件前缀
- `--excel-only`: 仅生成 Excel 报告
- `--ddl-only`: 仅生成 DDL 脚本
- `--config`: 指定配置文件路径

### 核心组件
- `scripts/sql_queries.py`: 包含提取 Table, Index, View, SP, Function, Trigger 元数据的 SQL 语句。
- `scripts/excel_writer.py`: 负责生成带格式和颜色标记的 Excel 差异报告。

### 执行流程
1. 加载配置 (默认 `config.json` 或通过 `--config` 指定)。
2. 使用 `sql_queries.py` 中的查询从源库和目标库提取结构信息。
3. 对比提取的数据，识别新增、删除及变更项。
4. 调用 `excel_writer.py` 生成报告。

## Output

### 1. Excel Report
报告通过颜色编码直观展示差异：
- **Added (#C6EFCE)**: 目标库中新增的对象或属性（绿色）。
- **Deleted (#FFC7CE)**: 目标库中缺失的对象或属性（红色）。
- **Changed (#FFEB9C)**: 属性不一致，如字段长度、索引定义等（黄色）。
- **Unchanged (#F2F2F2)**: 完全一致的内容（灰色）。

### 2. DDL Scripts
生成的 DDL 文件包含用于同步结构的 SQL 语句（如 `CREATE TABLE`, `ALTER COLUMN`, `CREATE INDEX` 等），方便快速同步环境差异。
