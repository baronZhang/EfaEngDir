# Course Arrangement System — 课程编排系统

## TL;DR

> **Quick Summary**: 基于已有的 EVP（词汇）、EGP（语法）、GSE（学习目标+词汇+语法）数据，设计并构建一套完整的课程编排系统。系统将在 PostgreSQL 数据库中创建课程结构表（Level → Unit → Lesson），用 Python 算法将 15,000+ 词汇和 1,200+ 语法点按 CEFR 级别和主题编排到课程中，并建立用户进度追踪机制支持自适应学习路径。
> 
> **Deliverables**:
> - PostgreSQL 课程结构表（course_levels, units, lessons, lesson_vocabulary, lesson_grammar, vocabulary_pool, user_progress 等）
> - Python 课程编排算法 + 数据清洗脚本
> - 算法自动化测试（pytest）
> - 完整的数据填充（所有 CEFR 级别 A1→C2）
> 
> **Estimated Effort**: Large
> **Parallel Execution**: YES - 3 waves
> **Critical Path**: Task 1 (scaffolding) → Task 2 (data cleaning) → Task 3 (schema) → Task 5 (algorithm) → Task 6 (population)

---

## Context

### Original Request
用户有一个 AI 英语教学 App，已将 EVP（English Vocabulary Profile）、EGP（English Grammar Profile）和 GSE（Global Scale of English）数据导入 PostgreSQL 数据库（efa_dev_db）。需要根据这些数据设计并实现一套课程编排系统，将原始数据组织成结构化的课程体系。

### Interview Summary
**Key Discussions**:
- **目标用户**: 先做通用框架，后续针对具体用户群（成人/K12/学术）定制
- **输出形式**: 数据库表，存储在 efa_dev_db 中
- **编排颗粒度**: 完整课程体系 A1→C2（Level → Unit → Lesson）
- **课程路径**: 自适应 — 底层固定结构，user_progress 支持跳级/个性化
- **主题体系**: 基于 GSE vocabulary 的 topic 标签（67 个 L1 类别）
- **Activity 层级**: AI 动态生成 — 数据库定义到 Lesson（含词汇+语法目标）
- **编排方式**: 算法骨架 + AI 精调
- **技术栈**: Python 脚本 + psycopg2
- **测试**: 算法部分需要 pytest 自动化测试

**Research Findings**:
- 行业标准层级: Course → Section(CEFR) → Unit(Theme) → Lesson(Topic) → Activity
- 典型配置: 10-15 Units/Level, 5-7 Lessons/Unit, 5-7 新词/Lesson
- Trinity Model: GSE 定义目标, EVP 提供词汇, EGP 提供语法
- GSE 数值分数可用于 Level 内部排序

### Metis Review
**Identified Gaps** (all addressed):
- **CEFR 10 级 vs 6 级**: 采用 6 级 + 子级别排序方案（A2+ 作为 A2 内部排序依据）
- **内容严重不平衡**: C1 有 14,129 词汇 vs A1 仅 784 → 统一结构 + 补充池
- **Audience 类型未过滤**: 决定使用 GL + adult_general + academic
- **多义词处理**: 按词义拆分（每个 sense 独立编排）
- **GSE↔EGP 语法无关联**: EGP 为主，GSE 作补充参考
- **数据脏值**: GSE 词汇 1,357 条 N/A + 学习目标 1,178 条 placeholder 需清洗
- **多 topic 词**: 按 PRIMARY topic 分配去重

---

## Work Objectives

### Core Objective
设计课程数据库结构，编写 Python 算法将 EVP/EGP/GSE 数据编排到课程体系中，构建从 A1 到 C2 的完整学习路径。

### Concrete Deliverables
- `efa_dev_db` 中的 10+ 新表（课程结构 + 用户进度）
- Python 项目：`/Users/zwdm1/EfaEngDir/Course/` 目录下的编排算法和脚本
- pytest 测试套件
- 填充完毕的课程数据（6 个 Level, ~70-90 Units, ~400-600 Lessons）

### Definition of Done
- [x] 所有课程结构表已创建并包含数据
- [x] 每个 CEFR 级别（A1-C2）至少有 10 个 Unit
- [x] 每个 Unit 有 5-7 个 Lesson
- [x] 每个 Lesson 有 5-7 个词汇项 + 1-3 个语法项
- [x] 用户进度追踪表可用
- [x] pytest 全部通过
- [x] 无 N/A 或脏数据泄入课程结构

### Must Have
- 6 个 CEFR Level，每个 Level 内部按 GSE 子级别排序
- 基于 GSE topic 的主题化 Unit
- 核心词汇 + 补充池双层结构
- Audience 过滤（GL + adult_general + academic）
- user_progress 表支持自适应路径
- 多义词按词义独立编排

### Must NOT Have (Guardrails)
- 不做前端 UI 或 App 开发
- 不做 AI Activity 生成逻辑（仅预留接口）
- 不做语音/多媒体内容
- 不做 GSE↔EGP 语法强制映射（EGP 为主，GSE 仅作补充）
- 不硬编码 6 个 CEFR 级别 — 使用映射表
- 不混入 YL（青少年）或 SSGL（专业）audience 内容
- 不使用 Docker CLI 做 Python 数据库连接 — 用 psycopg2

---

## Verification Strategy (MANDATORY)

> **UNIVERSAL RULE: ZERO HUMAN INTERVENTION**
>
> ALL tasks in this plan MUST be verifiable WITHOUT any human action.

### Test Decision
- **Infrastructure exists**: NO (greenfield Python project)
- **Automated tests**: YES (Tests-after) — 算法核心逻辑用 pytest 测试
- **Framework**: pytest

### Agent-Executed QA Scenarios (MANDATORY — ALL tasks)

> 所有任务使用 Bash (SQL queries via Docker + pytest commands) 验证。
> 数据库验证通过 Docker postgres:16-alpine 执行 SQL 查询。
> Python 测试通过 pytest 执行。

**Verification Tool by Deliverable Type:**

| Type | Tool | How Agent Verifies |
|------|------|-------------------|
| **Database tables** | Bash (Docker psql) | 执行 SQL 查询验证表结构、行数、约束 |
| **Data cleaning** | Bash (Docker psql) | 查询验证无脏数据残留 |
| **Python scripts** | Bash (python) | 运行脚本，检查退出码和输出 |
| **Algorithm logic** | Bash (pytest) | 运行测试套件，验证通过率 |
| **Data population** | Bash (Docker psql) | 执行统计查询验证数据完整性 |

---

## Execution Strategy

### Parallel Execution Waves

```
Wave 1 (Start Immediately):
├── Task 1: Python 项目搭建 [无依赖]
└── Task 2: 数据清洗 SQL [无依赖 — 直接在数据库执行]

Wave 2 (After Wave 1):
├── Task 3: 数据库 Schema 设计 + 建表 [依赖: Task 2 清洗完成]
└── Task 4: CEFR 级别映射 + Topic 标准化工具 [依赖: Task 1 项目结构]

Wave 3 (After Wave 2):
├── Task 5: 课程编排算法核心 [依赖: Task 3 表结构 + Task 4 工具]
├── Task 6: 数据填充 + 验证 [依赖: Task 5 算法]
└── Task 7: 用户进度追踪表 + 测试 [依赖: Task 3 表结构]
```

### Dependency Matrix

| Task | Depends On | Blocks | Can Parallelize With |
|------|------------|--------|---------------------|
| 1 | None | 4, 5 | 2 |
| 2 | None | 3 | 1 |
| 3 | 2 | 5, 6, 7 | 4 |
| 4 | 1 | 5 | 3 |
| 5 | 3, 4 | 6 | 7 |
| 6 | 5 | None | 7 |
| 7 | 3 | None | 5, 6 |

### Agent Dispatch Summary

| Wave | Tasks | Recommended Agents |
|------|-------|-------------------|
| 1 | 1, 2 | task(category="quick") for scaffolding; task(category="unspecified-low") for SQL cleaning |
| 2 | 3, 4 | task(category="unspecified-high") for schema; task(category="quick") for utilities |
| 3 | 5, 6, 7 | task(category="ultrabrain") for algorithm; task(category="unspecified-high") for population; task(category="quick") for user_progress |

---

## TODOs

- [x] 1. Python 项目搭建 (Project Scaffolding)

  **What to do**:
  - 在 `/Users/zwdm1/EfaEngDir/Course/` 下创建 Python 项目结构：
    ```
    Course/
    ├── pyproject.toml          # 项目配置 (使用 hatch 或 setuptools)
    ├── requirements.txt        # 依赖: psycopg2-binary, pytest
    ├── src/
    │   ├── __init__.py
    │   ├── db/
    │   │   ├── __init__.py
    │   │   └── connection.py   # PostgreSQL 连接管理 (psycopg2)
    │   ├── models/
    │   │   ├── __init__.py
    │   │   └── cefr.py         # CEFR 级别映射常量
    │   ├── cleaning/
    │   │   ├── __init__.py
    │   │   └── ...             # 数据清洗模块
    │   ├── arrangement/
    │   │   ├── __init__.py
    │   │   └── ...             # 课程编排算法模块
    │   └── population/
    │       ├── __init__.py
    │       └── ...             # 数据填充模块
    └── tests/
        ├── __init__.py
        ├── conftest.py         # pytest fixtures (DB connection, test data)
        └── ...                 # 测试文件
    ```
  - `connection.py` 使用 psycopg2 连接 efa_dev_db（host=111.229.142.51, port=5432, user=myuser, password=12345678zWD..）
  - `conftest.py` 提供测试用的 DB connection fixture 和 synthetic test data fixtures
  - `cefr.py` 定义 CEFR 级别常量和 GSE→CEFR 映射

  **Must NOT do**:
  - 不使用 Docker 做 Python DB 连接
  - 不把密码硬编码到源码 — 使用环境变量或 .env 文件
  - 不安装不需要的依赖

  **Recommended Agent Profile**:
  - **Category**: `quick`
    - Reason: 标准 Python 项目搭建，无复杂逻辑
  - **Skills**: [`efa-db`]
    - `efa-db`: 需要了解数据库连接参数

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 1 (with Task 2)
  - **Blocks**: Task 4, Task 5
  - **Blocked By**: None

  **References**:

  **Pattern References**:
  - 无现有代码可参考（greenfield）

  **API/Type References**:
  - 数据库连接参数: host=111.229.142.51, port=5432, db=efa_dev_db, user=myuser, password=12345678zWD..

  **Documentation References**:
  - `.opencode/skills/efa-db/SKILL.md` — 数据库连接详情和凭据

  **External References**:
  - psycopg2 文档: https://www.psycopg.org/docs/
  - pytest 文档: https://docs.pytest.org/

  **WHY Each Reference Matters**:
  - `efa-db/SKILL.md`: 包含数据库的 host、port、用户名和密码，connection.py 需要这些参数
  - psycopg2: 数据库连接库，connection.py 的核心依赖

  **Acceptance Criteria**:

  - [ ] `/Users/zwdm1/EfaEngDir/Course/pyproject.toml` 文件存在且包含项目配置
  - [ ] `/Users/zwdm1/EfaEngDir/Course/src/db/connection.py` 文件存在
  - [ ] `/Users/zwdm1/EfaEngDir/Course/tests/conftest.py` 文件存在

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: Python 项目结构完整
    Tool: Bash
    Preconditions: None
    Steps:
      1. ls /Users/zwdm1/EfaEngDir/Course/pyproject.toml
      2. ls /Users/zwdm1/EfaEngDir/Course/src/db/connection.py
      3. ls /Users/zwdm1/EfaEngDir/Course/src/models/cefr.py
      4. ls /Users/zwdm1/EfaEngDir/Course/tests/conftest.py
      5. Assert: all files exist (exit code 0)
    Expected Result: All 4 files exist
    Evidence: ls output captured

  Scenario: 依赖安装成功
    Tool: Bash
    Preconditions: pyproject.toml created
    Steps:
      1. cd /Users/zwdm1/EfaEngDir/Course && pip install -e ".[dev]" (or pip install -r requirements.txt)
      2. python -c "import psycopg2; print('OK')"
      3. python -c "import pytest; print('OK')"
      4. Assert: both imports succeed
    Expected Result: psycopg2 and pytest importable
    Evidence: Command output captured

  Scenario: 数据库连接可用
    Tool: Bash
    Preconditions: connection.py created, dependencies installed
    Steps:
      1. cd /Users/zwdm1/EfaEngDir/Course && python -c "from src.db.connection import get_connection; conn = get_connection(); cur = conn.cursor(); cur.execute('SELECT 1'); print(cur.fetchone()); conn.close()"
      2. Assert: output contains "(1,)"
    Expected Result: Database connection succeeds
    Evidence: Command output captured

  Scenario: pytest 框架可运行
    Tool: Bash
    Preconditions: Project scaffolded, conftest.py created
    Steps:
      1. cd /Users/zwdm1/EfaEngDir/Course && python -m pytest tests/ --collect-only
      2. Assert: exit code 0, shows collected test items (or "no tests ran" if no test files yet)
    Expected Result: pytest discovers test directory
    Evidence: pytest output captured
  ```

  **Evidence to Capture:**
  - [ ] `ls` output confirming file structure in `.sisyphus/evidence/task-1-project-structure.txt`
  - [ ] DB connection test output in `.sisyphus/evidence/task-1-db-connection.txt`

  **Commit**: YES
  - Message: `feat(scaffold): initialize Python project with DB connection and test framework`
  - Files: `pyproject.toml, requirements.txt, src/**, tests/**`
  - Pre-commit: `python -m pytest tests/ --collect-only`

---

- [x] 2. 数据清洗 (Data Cleaning)

  **What to do**:
  - 清洗 `gse_vocabulary` 表：
    - 标记或排除 CEFR 为 'N/A' 的 1,357 条记录（添加 `is_clean` 布尔列，或创建视图）
    - 标记 audience_type 非 'GL' 的记录
  - 清洗 `gse_learning_objectives` 表：
    - 标记或排除 descriptor 为 "No corresponding LOs currently published" 的 1,178 条记录
    - 标记 audience_type 非 'adult_general' 和 'academic' 的记录
  - 清洗 `gse_grammar` 表：
    - 标记 audience_type 非 'adult_general' 和 'academic' 的记录
  - 创建清洗视图（views）供后续算法使用：
    - `v_clean_gse_vocabulary`: 过滤 N/A + audience GL
    - `v_clean_gse_learning_objectives`: 过滤 placeholder + audience
    - `v_clean_gse_grammar`: 过滤 audience
  - 验证清洗结果的数据量

  **Must NOT do**:
  - 不删除原始数据 — 只标记或创建视图
  - 不修改 EVP/EGP 表（它们的数据质量已验证）
  - 不做 GSE↔EGP 映射（不在此任务范围）

  **Recommended Agent Profile**:
  - **Category**: `unspecified-low`
    - Reason: 主要是 SQL DDL/DML 操作，逻辑明确
  - **Skills**: [`efa-db`]
    - `efa-db`: 需要数据库连接凭据和操作方法

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 1 (with Task 1)
  - **Blocks**: Task 3
  - **Blocked By**: None

  **References**:

  **Pattern References**:
  - 无现有清洗代码

  **API/Type References**:
  - `gse_vocabulary` 表结构: word, cefr, gse, gse_level, audience_type, topics(JSONB), topic(text), grammatical_categories(JSONB)
  - `gse_learning_objectives` 表结构: descriptor, skill, gse, cefr, audience_type
  - `gse_grammar` 表结构: grammar_topic, cefr, gse, audience_type

  **Documentation References**:
  - `.opencode/skills/efa-db/SKILL.md` — 数据库操作方法

  **WHY Each Reference Matters**:
  - 表结构信息: 清洗脚本需要知道具体的列名和数据类型才能编写正确的 WHERE 条件
  - `efa-db/SKILL.md`: 需要使用 myuser 凭据执行 DDL（创建视图）

  **Acceptance Criteria**:

  - [ ] 视图 `v_clean_gse_vocabulary` 存在且排除了 CEFR='N/A' 和 audience_type 非 'GL' 的记录
  - [ ] 视图 `v_clean_gse_learning_objectives` 存在且排除了 placeholder 和非目标 audience
  - [ ] 视图 `v_clean_gse_grammar` 存在且排除了非目标 audience

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: 清洗视图已创建且过滤有效
    Tool: Bash (Docker psql)
    Preconditions: efa_dev_db accessible
    Steps:
      1. docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine \
           psql -h 111.229.142.51 -U myuser -d efa_dev_db \
           -c "SELECT count(*) FROM v_clean_gse_vocabulary;"
      2. Assert: count > 0 and count < 41402 (filtered out some rows)
      3. docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine \
           psql -h 111.229.142.51 -U myuser -d efa_dev_db \
           -c "SELECT count(*) FROM v_clean_gse_vocabulary WHERE cefr = 'N/A';"
      4. Assert: count = 0 (no N/A values)
      5. docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine \
           psql -h 111.229.142.51 -U myuser -d efa_dev_db \
           -c "SELECT count(*) FROM v_clean_gse_learning_objectives WHERE descriptor ILIKE '%No corresponding%';"
      6. Assert: count = 0 (no placeholder LOs)
    Expected Result: All views exist, contain no dirty data
    Evidence: Query outputs captured

  Scenario: 原始数据未被修改
    Tool: Bash (Docker psql)
    Preconditions: Cleaning completed
    Steps:
      1. docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine \
           psql -h 111.229.142.51 -U myuser -d efa_dev_db \
           -c "SELECT count(*) FROM gse_vocabulary;"
      2. Assert: count matches original (~41,402)
      3. docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine \
           psql -h 111.229.142.51 -U myuser -d efa_dev_db \
           -c "SELECT count(*) FROM gse_vocabulary WHERE cefr = 'N/A';"
      4. Assert: count > 0 (original N/A data preserved)
    Expected Result: Original tables untouched
    Evidence: Row count comparison captured
  ```

  **Evidence to Capture:**
  - [ ] View counts in `.sisyphus/evidence/task-2-cleaning-counts.txt`
  - [ ] Original vs cleaned counts comparison in `.sisyphus/evidence/task-2-data-integrity.txt`

  **Commit**: NO (database changes only, no code files)

---

- [x] 3. 数据库 Schema 设计 + 建表 (Database Schema Design)

  **What to do**:
  - 设计并创建以下核心课程结构表：

  ```sql
  -- 1. CEFR 级别映射表
  CREATE TABLE cefr_levels (
    id SERIAL PRIMARY KEY,
    code VARCHAR(5) NOT NULL UNIQUE,      -- 'A1', 'A2', 'B1', 'B2', 'C1', 'C2'
    name VARCHAR(50) NOT NULL,             -- 'Beginner', 'Elementary', etc.
    sort_order INTEGER NOT NULL,           -- 1-6
    gse_range_low INTEGER,                 -- GSE 分数下限
    gse_range_high INTEGER,                -- GSE 分数上限
    description TEXT
  );

  -- 2. CEFR 子级别映射表（用于排序）
  CREATE TABLE cefr_sub_levels (
    id SERIAL PRIMARY KEY,
    code VARCHAR(10) NOT NULL UNIQUE,      -- '<A1', 'A1', 'A2', 'A2+', 'B1', 'B1+', 'B2', 'B2+', 'C1', 'C2'
    parent_level_id INTEGER REFERENCES cefr_levels(id),
    sort_order INTEGER NOT NULL,           -- 子级别内排序
    gse_range_low INTEGER,
    gse_range_high INTEGER
  );

  -- 3. 主题表（基于 GSE L1 topics）
  CREATE TABLE topics (
    id SERIAL PRIMARY KEY,
    name VARCHAR(200) NOT NULL,            -- GSE L1 topic name
    slug VARCHAR(200) NOT NULL UNIQUE,     -- URL-safe identifier
    sort_order INTEGER
  );

  -- 4. 单元表
  CREATE TABLE units (
    id SERIAL PRIMARY KEY,
    cefr_level_id INTEGER NOT NULL REFERENCES cefr_levels(id),
    topic_id INTEGER REFERENCES topics(id),
    title VARCHAR(200) NOT NULL,
    description TEXT,
    sort_order INTEGER NOT NULL,           -- Unit 在 Level 内的排序
    sub_level_code VARCHAR(10),            -- 对应的 CEFR 子级别（用于排序）
    gse_learning_objective_id INTEGER,     -- 对应的 GSE Can-do 目标
    estimated_duration_minutes INTEGER DEFAULT 30,
    created_at TIMESTAMPTZ DEFAULT NOW()
  );

  -- 5. 课时表
  CREATE TABLE lessons (
    id SERIAL PRIMARY KEY,
    unit_id INTEGER NOT NULL REFERENCES units(id),
    title VARCHAR(200) NOT NULL,
    description TEXT,
    sort_order INTEGER NOT NULL,           -- Lesson 在 Unit 内的排序
    lesson_type VARCHAR(20) DEFAULT 'learning',  -- 'learning', 'review', 'quiz'
    estimated_duration_minutes INTEGER DEFAULT 5,
    created_at TIMESTAMPTZ DEFAULT NOW()
  );

  -- 6. Lesson-词汇关联表
  CREATE TABLE lesson_vocabulary (
    id SERIAL PRIMARY KEY,
    lesson_id INTEGER NOT NULL REFERENCES lessons(id),
    evp_word_sense_id INTEGER,             -- 关联 EVP 词义
    gse_vocabulary_id INTEGER,             -- 关联 GSE 词汇
    sort_order INTEGER NOT NULL,           -- 词汇在 Lesson 中的出现顺序
    is_new BOOLEAN DEFAULT TRUE,           -- 新词 vs 复习词
    UNIQUE(lesson_id, evp_word_sense_id),
    UNIQUE(lesson_id, gse_vocabulary_id)
  );

  -- 7. Lesson-语法关联表
  CREATE TABLE lesson_grammar (
    id SERIAL PRIMARY KEY,
    lesson_id INTEGER NOT NULL REFERENCES lessons(id),
    egp_grammar_item_id INTEGER,           -- 关联 EGP 语法项
    sort_order INTEGER NOT NULL,
    is_new BOOLEAN DEFAULT TRUE,
    UNIQUE(lesson_id, egp_grammar_item_id)
  );

  -- 8. 补充词汇池（超出核心课程的词汇）
  CREATE TABLE vocabulary_pool (
    id SERIAL PRIMARY KEY,
    cefr_level_id INTEGER NOT NULL REFERENCES cefr_levels(id),
    topic_id INTEGER REFERENCES topics(id),
    gse_vocabulary_id INTEGER,
    evp_word_sense_id INTEGER,
    pool_type VARCHAR(20) DEFAULT 'supplementary', -- 'supplementary', 'review', 'advanced'
    gse_score INTEGER,                     -- 用于排序
    created_at TIMESTAMPTZ DEFAULT NOW()
  );

  -- 9. 用户进度表（支持自适应路径）
  -- (详细设计在 Task 7 中)
  ```

  - 创建必要的索引（cefr_level_id, unit_id, lesson_id 等外键列）
  - 填充 `cefr_levels` 表（6 条记录）和 `cefr_sub_levels` 表（10 条记录）
  - 从 GSE 数据中提取 L1 topics 填充 `topics` 表（~67 条记录）

  **Must NOT do**:
  - 不创建 Activity 相关表（AI 动态生成）
  - 不修改或删除现有的 EVP/EGP/GSE 原始表
  - 不添加 lesson_vocabulary 的外键约束到 evp_word_senses/gse_vocabulary（它们可能没有匹配的 PK 类型）— 先确认 PK 类型再决定

  **Recommended Agent Profile**:
  - **Category**: `unspecified-high`
    - Reason: 数据库设计需要仔细考虑关系和约束，是核心架构工作
  - **Skills**: [`efa-db`]
    - `efa-db`: 需要数据库连接和 DDL 执行

  **Parallelization**:
  - **Can Run In Parallel**: NO (Wave 2, but after Task 2)
  - **Parallel Group**: Wave 2 (with Task 4)
  - **Blocks**: Task 5, 6, 7
  - **Blocked By**: Task 2

  **References**:

  **Pattern References**:
  - `gse_vocabulary` 表结构: 需要了解其 PK 类型以设计外键
  - `evp_word_senses` 表结构: 需要了解其 PK 类型
  - `egp_grammar_items` 表结构: 需要了解其 PK 类型

  **API/Type References**:
  - GSE vocabulary topics JSONB 结构: `[[{id, level:"1", description}, {id, level:"2", description}, {id, level:"3", description}]]`
  - GSE CEFR 映射: `<A1`=10-21, A1=22-29, A2=30-35, A2+=36-42, B1=43-50, B1+=51-58, B2=59-66, B2+=67-75, C1=76-84, C2=85-90

  **Documentation References**:
  - `.opencode/skills/efa-db/SKILL.md` — DDL 执行需要 myuser 权限
  - `.sisyphus/drafts/course-arrangement.md` — 所有设计决策记录

  **WHY Each Reference Matters**:
  - 原始表 PK 类型: 外键设计必须与原始表的主键类型匹配，需要先确认
  - JSONB topics 结构: 提取 L1 topics 填充 topics 表需要正确解析 JSONB
  - CEFR→GSE 映射: cefr_sub_levels 表的 gse_range 数据来源

  **Acceptance Criteria**:

  - [ ] 所有 8 个课程结构表已创建（cefr_levels, cefr_sub_levels, topics, units, lessons, lesson_vocabulary, lesson_grammar, vocabulary_pool）
  - [ ] cefr_levels 有 6 条记录（A1-C2）
  - [ ] cefr_sub_levels 有 10 条记录
  - [ ] topics 表有 ≥50 条记录（从 GSE L1 topics 提取）

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: 所有课程结构表已创建
    Tool: Bash (Docker psql)
    Preconditions: Task 2 completed (clean views exist)
    Steps:
      1. docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine \
           psql -h 111.229.142.51 -U myuser -d efa_dev_db \
           -c "SELECT table_name FROM information_schema.tables WHERE table_schema='public' AND table_name IN ('cefr_levels','cefr_sub_levels','topics','units','lessons','lesson_vocabulary','lesson_grammar','vocabulary_pool') ORDER BY table_name;"
      2. Assert: returns exactly 8 rows
    Expected Result: All 8 tables exist
    Evidence: Query output captured

  Scenario: CEFR 级别数据正确
    Tool: Bash (Docker psql)
    Preconditions: Tables created
    Steps:
      1. docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine \
           psql -h 111.229.142.51 -U myuser -d efa_dev_db \
           -c "SELECT code, gse_range_low, gse_range_high FROM cefr_levels ORDER BY sort_order;"
      2. Assert: 6 rows returned (A1 through C2)
      3. Assert: A1 gse_range_low = 22, C2 gse_range_high = 90
      4. docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine \
           psql -h 111.229.142.51 -U myuser -d efa_dev_db \
           -c "SELECT count(*) FROM cefr_sub_levels;"
      5. Assert: count = 10
    Expected Result: CEFR levels correctly configured
    Evidence: Level data captured

  Scenario: Topics 表已从 GSE 数据填充
    Tool: Bash (Docker psql)
    Preconditions: Tables created, GSE data available
    Steps:
      1. docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine \
           psql -h 111.229.142.51 -U myuser -d efa_dev_db \
           -c "SELECT count(*) FROM topics;"
      2. Assert: count >= 50
      3. docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine \
           psql -h 111.229.142.51 -U myuser -d efa_dev_db \
           -c "SELECT name FROM topics ORDER BY sort_order LIMIT 10;"
      4. Assert: output contains recognizable topic names
    Expected Result: Topics table populated from GSE L1 topics
    Evidence: Topic list captured
  ```

  **Evidence to Capture:**
  - [ ] Table list in `.sisyphus/evidence/task-3-tables-created.txt`
  - [ ] CEFR levels data in `.sisyphus/evidence/task-3-cefr-levels.txt`
  - [ ] Topics list in `.sisyphus/evidence/task-3-topics.txt`

  **Commit**: YES
  - Message: `feat(schema): create course structure tables with CEFR levels and topics`
  - Files: SQL migration file(s) if saved locally
  - Pre-commit: SQL verification queries

---

- [x] 4. CEFR 级别映射 + Topic 标准化工具 (Mapping Utilities)

  **What to do**:
  - 在 `src/models/cefr.py` 中实现：
    - CEFR 级别映射逻辑：将 GSE 的 10 级映射到 6 级 + 排序权重
    - GSE 分数→CEFR 级别转换函数
    - CEFR 字符串标准化（处理 `B2 (59-66)` 等格式差异）
  - 在 `src/models/topic.py` 中实现：
    - GSE JSONB topics 解析器：从 `[[{id, level:"1", description},...]]` 提取 L1 topic
    - Topic 名称标准化（去重、合并）
    - 多 topic 词汇的 PRIMARY topic 分配策略（取第一个 L1 topic 或按频率选择）
  - 在 `src/models/audience.py` 中实现：
    - Audience 过滤逻辑：定义目标 audience 常量（GL, adult_general, academic）
    - 过滤函数
  - 为以上所有模块编写 pytest 测试：
    - `tests/test_cefr.py` — CEFR 映射测试
    - `tests/test_topic.py` — Topic 解析测试
    - `tests/test_audience.py` — Audience 过滤测试

  **Must NOT do**:
  - 不连接实际数据库做测试 — 使用 synthetic fixtures
  - 不做 GSE↔EGP 语法映射

  **Recommended Agent Profile**:
  - **Category**: `quick`
    - Reason: 工具函数，逻辑清晰，测试明确
  - **Skills**: []
    - 纯 Python 逻辑，不需要特殊 skills

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 2 (with Task 3)
  - **Blocks**: Task 5
  - **Blocked By**: Task 1

  **References**:

  **Pattern References**:
  - `src/db/connection.py` (Task 1 产出) — 了解项目结构和 import 风格

  **API/Type References**:
  - GSE CEFR 字符串格式: `"<A1"`, `"A1"`, `"A2"`, `"A2+"`, `"B1"`, `"B1+"`, `"B2"`, `"B2+"`, `"C1"`, `"C2"`, `"B2 (59-66)"` 等
  - GSE topics JSONB 结构: `[[{"id": 123, "level": "1", "description": "Business..."}, {"id": 456, "level": "2", "description": "..."}, ...]]`
  - GSE audience_type 值: `"GL"`, `"YL"`, `"SSGL"` (词汇) / `"adult_general"`, `"academic"`, `"professional"`, `"young_learners"`, `"pre_primary"` (LO/语法)
  - GSE 分数范围: `<A1`=10-21, A1=22-29, A2=30-35, A2+=36-42, B1=43-50, B1+=51-58, B2=59-66, B2+=67-75, C1=76-84, C2=85-90

  **WHY Each Reference Matters**:
  - CEFR 字符串格式: 真实数据中有多种格式变体，映射函数必须全部处理
  - JSONB 结构: topic 解析器的输入格式，必须正确处理嵌套数组

  **Acceptance Criteria**:

  - [ ] `src/models/cefr.py` 正确映射 10 种 CEFR 字符串到 6 级
  - [ ] `src/models/topic.py` 正确解析 GSE JSONB topics
  - [ ] 所有 pytest 测试通过

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: CEFR 映射测试全部通过
    Tool: Bash (pytest)
    Preconditions: Task 1 completed, src/models/ created
    Steps:
      1. cd /Users/zwdm1/EfaEngDir/Course && python -m pytest tests/test_cefr.py -v
      2. Assert: exit code 0
      3. Assert: output shows all tests passed, 0 failures
    Expected Result: All CEFR mapping tests pass
    Evidence: pytest output captured

  Scenario: Topic 解析测试全部通过
    Tool: Bash (pytest)
    Preconditions: Task 1 completed
    Steps:
      1. cd /Users/zwdm1/EfaEngDir/Course && python -m pytest tests/test_topic.py -v
      2. Assert: exit code 0
    Expected Result: All topic parsing tests pass
    Evidence: pytest output captured

  Scenario: 全部工具测试通过
    Tool: Bash (pytest)
    Preconditions: All utility modules created
    Steps:
      1. cd /Users/zwdm1/EfaEngDir/Course && python -m pytest tests/ -v
      2. Assert: exit code 0, 0 failures
      3. Assert: at least 10 tests collected
    Expected Result: Complete test suite passes
    Evidence: pytest output in .sisyphus/evidence/task-4-pytest.txt
  ```

  **Evidence to Capture:**
  - [ ] pytest output in `.sisyphus/evidence/task-4-pytest.txt`

  **Commit**: YES
  - Message: `feat(utils): add CEFR mapping, topic parsing, and audience filtering utilities with tests`
  - Files: `src/models/cefr.py, src/models/topic.py, src/models/audience.py, tests/test_cefr.py, tests/test_topic.py, tests/test_audience.py`
  - Pre-commit: `python -m pytest tests/ -v`

---

- [x] 5. 课程编排算法核心 (Course Arrangement Algorithm)

  **What to do**:
  - 在 `src/arrangement/` 目录下实现课程编排算法，分为以下模块：

  **5a. `src/arrangement/level_planner.py` — Level 规划器**
  - 输入：清洗后的 GSE/EVP/EGP 数据
  - 为每个 CEFR Level 计算：
    - 核心词汇数量（来自 EVP + GSE 交集或并集）
    - 核心语法数量（来自 EGP）
    - Unit 数量（基于 topic 覆盖和内容量）
  - 统一结构约束：每 Level 10-15 Units，每 Unit 5-7 Lessons
  - 超出核心容量的词汇放入 vocabulary_pool

  **5b. `src/arrangement/unit_builder.py` — Unit 构建器**
  - 将同一 Level 的词汇按 topic 分组
  - 为每个 topic 分组创建 Unit
  - 分配 GSE Learning Objective 作为 Unit 目标
  - 处理跨 topic 词汇（如 "grammatical words" 分散到各 Unit）
  - 按 GSE 子级别排序 Unit（A2 → A2+）

  **5c. `src/arrangement/lesson_builder.py` — Lesson 构建器**
  - 将 Unit 内的词汇分配到 5-7 个 Lesson
  - 每 Lesson 5-7 个新词 + 1-3 个语法点
  - 最后一个 Lesson 为 review 类型
  - 按 GSE 分数在 Lesson 内排序词汇（低分先教）

  **5d. `src/arrangement/deduplicator.py` — 多义词/多 topic 去重器**
  - 多义词（same word, different senses）按词义独立分配
  - 多 topic 词按 PRIMARY topic 分配（避免同一词在多个 Unit 重复）
  - 跟踪已分配的词汇，避免重复

  **5e. 测试（CRITICAL）**
  - `tests/test_level_planner.py` — 测试 Level 规划逻辑
  - `tests/test_unit_builder.py` — 测试 Unit 构建逻辑
  - `tests/test_lesson_builder.py` — 测试 Lesson 构建逻辑
  - `tests/test_deduplicator.py` — 测试去重逻辑
  - 使用 synthetic fixtures（不连接真实数据库）
  - 关键测试用例：
    - 每 Lesson 词汇数在 5-7 之间
    - 每 Unit Lesson 数在 5-7 之间
    - 每 Level Unit 数在 10-15 之间
    - 无重复词汇分配
    - C1 级别的多余词汇正确进入 vocabulary_pool
    - 多义词正确拆分
    - "Grammatical words" 正确分散

  **Must NOT do**:
  - 不执行实际的数据库写入（这是 Task 6 的工作）
  - 不做 AI 精调步骤（这个版本是纯算法骨架）
  - 不做 GSE↔EGP 强制映射
  - 不硬编码具体的 topic 名称或词汇列表
  - 不把 audience 过滤逻辑写在算法里 — 调用 Task 4 的工具函数

  **Recommended Agent Profile**:
  - **Category**: `ultrabrain`
    - Reason: 这是整个系统的核心算法，涉及复杂的分配逻辑、约束满足、去重策略，需要深度思考
  - **Skills**: [`efa-db`]
    - `efa-db`: 理解数据源结构有助于设计正确的算法接口

  **Parallelization**:
  - **Can Run In Parallel**: NO
  - **Parallel Group**: Wave 3 (sequential within wave)
  - **Blocks**: Task 6
  - **Blocked By**: Task 3, Task 4

  **References**:

  **Pattern References**:
  - `src/models/cefr.py` (Task 4 产出) — CEFR 映射工具，算法需要调用
  - `src/models/topic.py` (Task 4 产出) — Topic 解析工具
  - `src/models/audience.py` (Task 4 产出) — Audience 过滤工具

  **API/Type References**:
  - `cefr_levels` 表结构 (Task 3 产出) — 算法输出的目标表
  - `units` 表结构 (Task 3 产出) — Unit 记录格式
  - `lessons` 表结构 (Task 3 产出) — Lesson 记录格式
  - `lesson_vocabulary` 表结构 (Task 3 产出) — 词汇分配格式
  - `lesson_grammar` 表结构 (Task 3 产出) — 语法分配格式
  - `vocabulary_pool` 表结构 (Task 3 产出) — 补充池格式

  **Test References**:
  - `tests/conftest.py` (Task 1 产出) — 测试 fixture 模式
  - `tests/test_cefr.py` (Task 4 产出) — 测试编写风格参考

  **Documentation References**:
  - `.sisyphus/drafts/course-arrangement.md` — 完整设计决策（CEFR 6级+子级别、统一结构+补充池、按词义拆分等）

  **External References**:
  - 行业标准配置: 10-15 Units/Level, 5-7 Lessons/Unit, 5-7 新词/Lesson, 1-3 语法点/Lesson

  **WHY Each Reference Matters**:
  - Task 4 工具: 算法的核心依赖，CEFR 映射和 Topic 解析是算法输入的前处理步骤
  - Task 3 表结构: 算法的输出必须匹配数据库表的字段和类型
  - 设计决策文档: 包含所有约束和规则（如统一结构、补充池策略），是算法设计的需求规格

  **Acceptance Criteria**:

  - [ ] `src/arrangement/level_planner.py` 存在且可导入
  - [ ] `src/arrangement/unit_builder.py` 存在且可导入
  - [ ] `src/arrangement/lesson_builder.py` 存在且可导入
  - [ ] `src/arrangement/deduplicator.py` 存在且可导入
  - [ ] 所有测试通过（≥20 个测试用例）

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: 算法模块全部可导入
    Tool: Bash
    Preconditions: Task 4 completed
    Steps:
      1. cd /Users/zwdm1/EfaEngDir/Course && python -c "
         from src.arrangement.level_planner import LevelPlanner;
         from src.arrangement.unit_builder import UnitBuilder;
         from src.arrangement.lesson_builder import LessonBuilder;
         from src.arrangement.deduplicator import Deduplicator;
         print('All imports OK')"
      2. Assert: output contains "All imports OK"
    Expected Result: All 4 modules importable
    Evidence: Import test output captured

  Scenario: 全部算法测试通过
    Tool: Bash (pytest)
    Preconditions: All algorithm modules created
    Steps:
      1. cd /Users/zwdm1/EfaEngDir/Course && python -m pytest tests/test_level_planner.py tests/test_unit_builder.py tests/test_lesson_builder.py tests/test_deduplicator.py -v
      2. Assert: exit code 0
      3. Assert: 0 failures
      4. Assert: at least 20 tests collected
    Expected Result: All algorithm tests pass
    Evidence: pytest output in .sisyphus/evidence/task-5-pytest.txt

  Scenario: 约束验证测试覆盖关键规则
    Tool: Bash (pytest)
    Preconditions: Tests written
    Steps:
      1. cd /Users/zwdm1/EfaEngDir/Course && python -m pytest tests/ -v -k "vocab_per_lesson or lessons_per_unit or units_per_level or dedup"
      2. Assert: at least 4 tests match these keywords
      3. Assert: all pass
    Expected Result: Constraint validation tests exist and pass
    Evidence: Filtered pytest output captured
  ```

  **Evidence to Capture:**
  - [ ] Full pytest output in `.sisyphus/evidence/task-5-pytest.txt`
  - [ ] Module import verification in `.sisyphus/evidence/task-5-imports.txt`

  **Commit**: YES
  - Message: `feat(algorithm): implement course arrangement algorithm with level/unit/lesson builders and deduplication`
  - Files: `src/arrangement/**, tests/test_level_planner.py, tests/test_unit_builder.py, tests/test_lesson_builder.py, tests/test_deduplicator.py`
  - Pre-commit: `python -m pytest tests/ -v`

---

- [x] 6. 数据填充 + 验证 (Data Population & Verification)

  **What to do**:
  - 创建 `src/population/populate.py` — 主填充脚本：
    1. 从清洗视图（v_clean_gse_vocabulary, v_clean_gse_learning_objectives）读取数据
    2. 从 evp_word_senses 和 egp_grammar_items 读取数据
    3. 调用 Task 5 的算法模块进行编排
    4. 将编排结果写入 Task 3 创建的课程表中
    5. 将多余词汇写入 vocabulary_pool
  - 创建 `src/population/verify.py` — 验证脚本：
    1. 检查每个 Level 的 Unit 数量（10-15）
    2. 检查每个 Unit 的 Lesson 数量（5-7）
    3. 检查每个 Lesson 的词汇数量（5-7）
    4. 检查无重复词汇分配
    5. 检查无 N/A 数据泄入
    6. 输出统计报告
  - 执行填充和验证

  **Must NOT do**:
  - 不修改原始 EVP/EGP/GSE 表
  - 不跳过验证步骤
  - 在执行写入前必须获得用户确认（遵循 efa-db skill 的规则）

  **Recommended Agent Profile**:
  - **Category**: `unspecified-high`
    - Reason: 涉及大量数据库写入和复杂的数据流转，需要仔细操作
  - **Skills**: [`efa-db`]
    - `efa-db`: 数据库写入操作

  **Parallelization**:
  - **Can Run In Parallel**: NO (depends on Task 5)
  - **Parallel Group**: Wave 3 (after Task 5)
  - **Blocks**: None (final data task)
  - **Blocked By**: Task 5

  **References**:

  **Pattern References**:
  - `src/arrangement/*.py` (Task 5 产出) — 调用算法模块
  - `src/db/connection.py` (Task 1 产出) — 数据库连接
  - `src/models/*.py` (Task 4 产出) — CEFR/Topic/Audience 工具

  **API/Type References**:
  - 清洗视图: `v_clean_gse_vocabulary`, `v_clean_gse_learning_objectives`, `v_clean_gse_grammar` (Task 2 产出)
  - 课程表: `units`, `lessons`, `lesson_vocabulary`, `lesson_grammar`, `vocabulary_pool` (Task 3 产出)
  - 原始数据表: `evp_word_senses`, `egp_grammar_items`

  **Documentation References**:
  - `.opencode/skills/efa-db/SKILL.md` — 写入操作需要 myuser，且需获得用户确认

  **WHY Each Reference Matters**:
  - Task 5 算法模块: 填充脚本的核心依赖，调用它们进行编排计算
  - 清洗视图 (Task 2): 数据输入源，确保使用干净数据
  - efa-db SKILL.md: 写入操作安全协议，必须遵循

  **Acceptance Criteria**:

  - [ ] 所有 6 个 CEFR Level 都有 Unit 数据
  - [ ] 总 Unit 数在 60-90 之间
  - [ ] 总 Lesson 数在 300-600 之间
  - [ ] lesson_vocabulary 表有数据且每 Lesson 5-7 条
  - [ ] lesson_grammar 表有数据
  - [ ] vocabulary_pool 表有数据（补充词汇）
  - [ ] verify.py 报告无错误

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: 所有 Level 都有课程数据
    Tool: Bash (Docker psql)
    Preconditions: Population completed
    Steps:
      1. docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine \
           psql -h 111.229.142.51 -U myuser -d efa_dev_db \
           -c "SELECT cl.code, count(DISTINCT u.id) as units, count(DISTINCT l.id) as lessons
               FROM cefr_levels cl
               LEFT JOIN units u ON u.cefr_level_id = cl.id
               LEFT JOIN lessons l ON l.unit_id = u.id
               GROUP BY cl.code, cl.sort_order
               ORDER BY cl.sort_order;"
      2. Assert: 6 rows returned (A1 through C2)
      3. Assert: every level has units > 0 and lessons > 0
    Expected Result: All levels populated
    Evidence: Level stats captured

  Scenario: 词汇分配约束满足
    Tool: Bash (Docker psql)
    Preconditions: Population completed
    Steps:
      1. docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine \
           psql -h 111.229.142.51 -U myuser -d efa_dev_db \
           -c "SELECT lesson_id, count(*) as vocab_count 
               FROM lesson_vocabulary WHERE is_new = true
               GROUP BY lesson_id 
               HAVING count(*) < 5 OR count(*) > 7;"
      2. Assert: returns 0 rows (no violations) OR very few edge case rows
    Expected Result: Each lesson has 5-7 new vocabulary items
    Evidence: Violation query output captured

  Scenario: 无脏数据泄入课程
    Tool: Bash (Docker psql)
    Preconditions: Population completed
    Steps:
      1. docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine \
           psql -h 111.229.142.51 -U myuser -d efa_dev_db \
           -c "SELECT count(*) FROM lesson_vocabulary lv 
               JOIN gse_vocabulary gv ON lv.gse_vocabulary_id = gv.id 
               WHERE gv.cefr = 'N/A' OR gv.audience_type != 'GL';"
      2. Assert: count = 0
    Expected Result: No N/A or wrong audience data in lessons
    Evidence: Clean data verification captured

  Scenario: 补充词汇池有数据
    Tool: Bash (Docker psql)
    Preconditions: Population completed
    Steps:
      1. docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine \
           psql -h 111.229.142.51 -U myuser -d efa_dev_db \
           -c "SELECT cl.code, count(vp.id) as pool_size 
               FROM cefr_levels cl 
               LEFT JOIN vocabulary_pool vp ON vp.cefr_level_id = cl.id
               GROUP BY cl.code, cl.sort_order
               ORDER BY cl.sort_order;"
      2. Assert: at least B2 and C1 levels have pool_size > 0 (they have excess vocabulary)
    Expected Result: Supplementary vocabulary pool populated for vocab-heavy levels
    Evidence: Pool stats captured

  Scenario: 验证脚本报告无错误
    Tool: Bash
    Preconditions: Population completed
    Steps:
      1. cd /Users/zwdm1/EfaEngDir/Course && python -m src.population.verify
      2. Assert: exit code 0
      3. Assert: output contains "PASS" or similar success indicator for all checks
    Expected Result: Verification script passes all checks
    Evidence: Verify output in .sisyphus/evidence/task-6-verify.txt
  ```

  **Evidence to Capture:**
  - [ ] Level/Unit/Lesson statistics in `.sisyphus/evidence/task-6-level-stats.txt`
  - [ ] Constraint violation check in `.sisyphus/evidence/task-6-constraints.txt`
  - [ ] Verification script output in `.sisyphus/evidence/task-6-verify.txt`

  **Commit**: YES
  - Message: `feat(population): populate course structure with EVP/EGP/GSE data and add verification script`
  - Files: `src/population/populate.py, src/population/verify.py`
  - Pre-commit: `python -m pytest tests/ -v`

---

- [x] 7. 用户进度追踪表 (User Progress Tracking)

  **What to do**:
  - 设计并创建用户进度追踪相关表：

  ```sql
  -- 用户课程进度
  CREATE TABLE user_course_progress (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    cefr_level_id INTEGER NOT NULL REFERENCES cefr_levels(id),
    current_unit_id INTEGER REFERENCES units(id),
    current_lesson_id INTEGER REFERENCES lessons(id),
    status VARCHAR(20) DEFAULT 'in_progress',  -- 'not_started', 'in_progress', 'completed'
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    UNIQUE(user_id, cefr_level_id)
  );

  -- 用户 Lesson 完成记录
  CREATE TABLE user_lesson_completions (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    lesson_id INTEGER NOT NULL REFERENCES lessons(id),
    score INTEGER,                          -- 0-100
    completed_at TIMESTAMPTZ DEFAULT NOW(),
    time_spent_seconds INTEGER,
    UNIQUE(user_id, lesson_id)
  );

  -- 用户词汇掌握度
  CREATE TABLE user_vocabulary_mastery (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    lesson_vocabulary_id INTEGER REFERENCES lesson_vocabulary(id),
    gse_vocabulary_id INTEGER,
    evp_word_sense_id INTEGER,
    mastery_level INTEGER DEFAULT 0,        -- 0-5 (SRS 级别)
    next_review_at TIMESTAMPTZ,             -- 下次复习时间
    review_count INTEGER DEFAULT 0,
    last_reviewed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW()
  );

  -- 用户语法掌握度
  CREATE TABLE user_grammar_mastery (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    egp_grammar_item_id INTEGER,
    mastery_level INTEGER DEFAULT 0,
    next_review_at TIMESTAMPTZ,
    review_count INTEGER DEFAULT 0,
    last_reviewed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW()
  );

  -- 用户自适应路径记录（支持跳级等）
  CREATE TABLE user_adaptive_events (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    event_type VARCHAR(30) NOT NULL,        -- 'level_skip', 'unit_skip', 'placement_test', 'difficulty_adjust'
    from_unit_id INTEGER REFERENCES units(id),
    to_unit_id INTEGER REFERENCES units(id),
    reason TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
  );
  ```

  - 创建必要索引（user_id, next_review_at 等高频查询列）
  - 添加 SQL 注释说明每个表的用途

  **Must NOT do**:
  - 不实现自适应算法逻辑（仅创建表结构）
  - 不实现 SRS 算法（仅预留 mastery_level + next_review_at 字段）
  - 不创建测试用户数据

  **Recommended Agent Profile**:
  - **Category**: `quick`
    - Reason: 纯 SQL DDL，逻辑明确
  - **Skills**: [`efa-db`]
    - `efa-db`: DDL 执行

  **Parallelization**:
  - **Can Run In Parallel**: YES (independent of Tasks 5, 6)
  - **Parallel Group**: Wave 3 (with Task 5, 6)
  - **Blocks**: None
  - **Blocked By**: Task 3

  **References**:

  **Pattern References**:
  - `users` 表（已存在于 efa_dev_db）— 外键引用的目标表

  **API/Type References**:
  - `cefr_levels` 表 (Task 3 产出) — 外键引用
  - `units`, `lessons` 表 (Task 3 产出) — 外键引用
  - `lesson_vocabulary`, `lesson_grammar` 表 (Task 3 产出) — 外键引用

  **WHY Each Reference Matters**:
  - Task 3 表结构: 用户进度表的外键必须引用正确的课程结构表
  - users 表: user_id 外键引用，需确认其 PK 类型

  **Acceptance Criteria**:

  - [ ] 5 个用户进度表已创建
  - [ ] 所有外键约束正确

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: 用户进度表全部创建
    Tool: Bash (Docker psql)
    Preconditions: Task 3 completed (course tables exist)
    Steps:
      1. docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine \
           psql -h 111.229.142.51 -U myuser -d efa_dev_db \
           -c "SELECT table_name FROM information_schema.tables 
               WHERE table_schema='public' 
               AND table_name IN ('user_course_progress','user_lesson_completions','user_vocabulary_mastery','user_grammar_mastery','user_adaptive_events')
               ORDER BY table_name;"
      2. Assert: returns exactly 5 rows
    Expected Result: All 5 user progress tables exist
    Evidence: Table list captured

  Scenario: 外键约束正确
    Tool: Bash (Docker psql)
    Preconditions: Tables created
    Steps:
      1. docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine \
           psql -h 111.229.142.51 -U myuser -d efa_dev_db \
           -c "SELECT tc.table_name, kcu.column_name, ccu.table_name AS referenced_table
               FROM information_schema.table_constraints tc
               JOIN information_schema.key_column_usage kcu ON tc.constraint_name = kcu.constraint_name
               JOIN information_schema.constraint_column_usage ccu ON tc.constraint_name = ccu.constraint_name
               WHERE tc.constraint_type = 'FOREIGN KEY'
               AND tc.table_name LIKE 'user_%'
               ORDER BY tc.table_name;"
      2. Assert: foreign keys reference users, cefr_levels, units, lessons, etc.
    Expected Result: All foreign key constraints valid
    Evidence: FK list captured
  ```

  **Evidence to Capture:**
  - [ ] Table list in `.sisyphus/evidence/task-7-tables.txt`
  - [ ] FK constraints in `.sisyphus/evidence/task-7-fk-constraints.txt`

  **Commit**: YES
  - Message: `feat(user-progress): create user progress tracking tables with adaptive path support`
  - Files: SQL migration file(s)
  - Pre-commit: SQL verification query

---

## Commit Strategy

| After Task | Message | Files | Verification |
|------------|---------|-------|--------------|
| 1 | `feat(scaffold): initialize Python project with DB connection and test framework` | pyproject.toml, src/**, tests/** | pytest --collect-only |
| 3 | `feat(schema): create course structure tables with CEFR levels and topics` | SQL migrations | SQL verification |
| 4 | `feat(utils): add CEFR mapping, topic parsing, and audience filtering utilities with tests` | src/models/**, tests/test_*.py | pytest |
| 5 | `feat(algorithm): implement course arrangement algorithm with builders and deduplication` | src/arrangement/**, tests/test_*.py | pytest |
| 6 | `feat(population): populate course structure with EVP/EGP/GSE data and verification` | src/population/** | verify.py |
| 7 | `feat(user-progress): create user progress tracking tables with adaptive path support` | SQL migrations | SQL verification |

---

## Success Criteria

### Verification Commands
```bash
# 1. Python 测试全部通过
cd /Users/zwdm1/EfaEngDir/Course && python -m pytest tests/ -v
# Expected: all tests pass, 0 failures, ≥30 tests

# 2. 课程结构完整性
docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine \
  psql -h 111.229.142.51 -U myuser -d efa_dev_db \
  -c "SELECT cl.code, count(DISTINCT u.id) as units, count(DISTINCT l.id) as lessons
      FROM cefr_levels cl
      LEFT JOIN units u ON u.cefr_level_id = cl.id
      LEFT JOIN lessons l ON l.unit_id = u.id
      GROUP BY cl.code, cl.sort_order ORDER BY cl.sort_order;"
# Expected: 6 rows, all with units ≥ 10 and lessons ≥ 50

# 3. 无脏数据
docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine \
  psql -h 111.229.142.51 -U myuser -d efa_dev_db \
  -c "SELECT count(*) FROM lesson_vocabulary lv JOIN gse_vocabulary gv ON lv.gse_vocabulary_id = gv.id WHERE gv.cefr = 'N/A';"
# Expected: 0

# 4. 验证脚本通过
cd /Users/zwdm1/EfaEngDir/Course && python -m src.population.verify
# Expected: all checks pass
```

### Final Checklist
- [x] 所有课程结构表已创建并含数据（cefr_levels, cefr_sub_levels, topics, units, lessons, lesson_vocabulary, lesson_grammar, vocabulary_pool）
- [x] 所有用户进度表已创建（user_course_progress, user_lesson_completions, user_vocabulary_mastery, user_grammar_mastery, user_adaptive_events）
- [x] 每个 CEFR Level 有 10-15 个 Unit
- [x] 每个 Unit 有 5-7 个 Lesson
- [x] 每个 Lesson 有 5-7 个新词汇 + 1-3 个语法点
- [x] B2/C1 级别的多余词汇在 vocabulary_pool 中
- [x] 无 N/A 或 placeholder 数据泄入课程
- [x] pytest 全部通过（≥30 个测试）
- [x] Python 项目结构清晰，可通过 pip install -e . 安装
- [x] 数据库连接使用 psycopg2（非 Docker CLI）
