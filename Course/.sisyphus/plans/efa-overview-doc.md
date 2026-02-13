# EFA 项目现状说明文档生成

## TL;DR

> **Quick Summary**: 在 `docs/efa-project-overview.md` 创建一份中文说明文档，全面介绍 EFA AI 英语教学 App 的数据库架构、四阶段已完成工作、当前数据统计和后续工作路线图。
> 
> **Deliverables**:
> - `docs/efa-project-overview.md` — 完整的中文项目说明文档
> 
> **Estimated Effort**: Quick
> **Parallel Execution**: NO - single task
> **Critical Path**: Task 1 (only task)

---

## Context

### Original Request
用户要求：结合 EFA 表结构，介绍当前 "AI 英语教学 App" 的情况，让团队成员了解项目现状，以及后续还要做哪些工作。

### Interview Summary
**Key Discussions**:
- 文档语言：中文为主，技术术语保留英文
- 面向受众：项目团队成员或利益相关者
- 内容范围：数据库架构 + 四阶段工作 + 数据统计 + 路线图

### Research Findings
- 完整审阅了所有 4 个阶段的计划文件（均已完成 ✅）
- 审阅了所有 SQL 迁移文件（003-011）
- 审阅了 module-taxonomy.md（48 模块完整列表）
- 上一个 session 已完成全部研究工作

---

## Work Objectives

### Core Objective
创建一份结构化的中文说明文档，让项目成员和利益相关者快速了解 EFA 项目的全貌。

### Concrete Deliverables
- `docs/efa-project-overview.md`

### Definition of Done
- [x] 文档已创建于 `docs/efa-project-overview.md`
- [x] 包含完整的六大章节（项目概述、数据库架构、已完成工作、数据统计、路线图、文件结构）

### Must Have
- 数据库全部表的说明（源数据层、课程结构层、学习路径层、用户进度层）
- 四个 Phase 的工作总结
- 当前数据统计表格
- 后续工作路线图（后端、AI生成、阅读内容、前端、已知局限性）

### Must NOT Have (Guardrails)
- 不要修改任何已有文件
- 不要修改数据库
- 不要执行任何 Python/SQL 脚本
- 不要动 `docs/course-restructure/` 目录下的已有文件

---

## Verification Strategy (MANDATORY)

> **UNIVERSAL RULE: ZERO HUMAN INTERVENTION**

### Test Decision
- **Infrastructure exists**: N/A
- **Automated tests**: None (pure documentation task)
- **Framework**: None

### Agent-Executed QA Scenarios (MANDATORY)

```
Scenario: Document exists with correct structure
  Tool: Bash (cat/grep)
  Preconditions: Task 1 completed
  Steps:
    1. Verify file exists: ls -la docs/efa-project-overview.md
    2. Assert: file exists and size > 5000 bytes
    3. Verify section headers: grep "## 一、项目概述" docs/efa-project-overview.md
    4. Verify section headers: grep "## 二、数据库架构总览" docs/efa-project-overview.md
    5. Verify section headers: grep "## 三、已完成的工作" docs/efa-project-overview.md
    6. Verify section headers: grep "## 四、当前数据统计" docs/efa-project-overview.md
    7. Verify section headers: grep "## 五、后续工作路线图" docs/efa-project-overview.md
    8. Verify section headers: grep "## 六、项目文件结构" docs/efa-project-overview.md
    9. Verify key tables mentioned: grep "english_courses" docs/efa-project-overview.md
    10. Verify key tables mentioned: grep "egp_grammar_items" docs/efa-project-overview.md
  Expected Result: All 6 sections present, key tables referenced
  Evidence: grep output captured
```

---

## Execution Strategy

### Single Task — No Parallelization Needed

Only one task, execute directly.

---

## TODOs

- [x] 1. 创建 EFA 项目现状说明文档

  **What to do**:
  - 在 `docs/efa-project-overview.md` 创建中文说明文档
  - 文档包含以下六大章节：

  **一、项目概述**
  - EFA (English For All) 是基于 AI 的英语教学应用
  - 目标：CEFR A1-C2 全覆盖，结构化课程 + 自适应路径 + AI 练习生成
  - 数据基础：GSE + EGP + EVP
  - 技术栈：Python（编排）、PostgreSQL（数据库）、Go/go-zero（后端，待开发）、Flutter（移动端，待开发）

  **二、数据库架构总览**（分 5 个子节）
  
  2.1 源数据层（Source Data，只读）：
  | 表名 | 估计行数 | 说明 |
  |------|----------|------|
  | `gse_vocabulary` | ~41,402 | GSE 词汇全库，含 CEFR 级别、话题、GSE 分值、释义 |
  | `gse_grammar` | — | GSE 官方语法项定义 |
  | `gse_learning_objectives` | — | GSE 能力描述（can-do statements） |
  | `egp_grammar_items` | 1,239 | EGP 语法项，含 super_category / sub_category / cefr_level |
  | `evp_words` / `evp_word_senses` | — | EVP 英语词汇档案数据 |

  2.2 课程结构层（Course Structure）：
  | 表名 | 行数 | 说明 |
  |------|------|------|
  | `english_courses` | 1 | 顶层课程实体（"EFA English Course" A1-C2） |
  | `cefr_levels` | 6 | A1-C2 六个主级别及其 GSE 分数区间 |
  | `cefr_sub_levels` | 10 | 细分级别：<A1, A1, A2, A2+, B1, B1+, B2, B2+, C1, C2 |
  | `modules` | 48 | 生活主题模块（每级别 6-10 个），中英双语命名 |
  | `topics` | 67 | GSE L1 话题分类体系 |
  | `units` | 115 | 以语法为核心的教学单元（A1=12, A2=22, B1=27, B2=22, C1=18, C2=14） |
  | `lessons` | ~1,073 | 含 Learning / Review / Practice / Task / Assessment / Project 六种类型 |
  | `lesson_summaries` | ~1,073 | 中英双语结构化课程摘要 |
  | `lesson_vocabulary` | ~5,000+ | 每课分配 3-5 新词 + 2-3 复习词（场景一致性评分算法） |
  | `lesson_grammar` | 1,298 | EGP 语法项→课程映射（100% EGP 覆盖） |
  | `vocabulary_pool` | >25,000 | 未分配的 GSE 词汇库，供 SRS 补充学习 |
  | `extension_reading` | 若干 | 溢出词汇 |
  | `reading_content` | 0 | （待填充）分级阅读文章表结构已建 |

  2.3 学习路径层（Learner Paths）：
  | 表名 | 行数 | 说明 |
  |------|------|------|
  | `curriculum_paths` | 2 | "Speak for Life" + "Grammar for Tests" |
  | `path_nodes` | >200 | 路径有序节点 |
  | `lesson_variants` | >200 | 路径专属课程变体 |

  2.4 用户进度层（User Progress）：
  | 表名 | 说明 |
  |------|------|
  | `user_course_progress` | 用户当前位置 |
  | `user_lesson_completions` | 课程完成记录 |
  | `user_vocabulary_mastery` | SRS 词汇掌握追踪 |
  | `user_grammar_mastery` | 语法掌握追踪 |
  | `user_adaptive_events` | 自适应事件日志 |

  2.5 数据关系图（文本层级图）：
  ```
  english_courses (1)
    └── modules (48) via english_course_id
         └── units (115) via module_id
              └── lessons (~1,073) via unit_id
                   ├── lesson_vocabulary via lesson_id
                   ├── lesson_grammar via lesson_id
                   ├── lesson_summaries via lesson_id
                   └── lesson_variants via lesson_id
  
  curriculum_paths (2)
    └── path_nodes via path_id → 引用 modules/units/lessons
  
  cefr_levels (6) → units, vocabulary_pool, reading_content
  topics (67) → lessons (topic_id), vocabulary_pool
  ```

  **三、已完成的工作（四个阶段）**

  Phase 1 — 课程编排系统：
  - 建立课程骨架表
  - 开发 Python 编排算法 pipeline
  - 初始产出约 60 units、283 lessons

  Phase 2 — 语法驱动重构：
  - 从词汇驱动翻转为语法驱动，100% EGP 覆盖
  - 创建 extension_reading，话题从 Unit 下沉到 Lesson
  - 产出：115 units、747 lessons、5,017 lesson_vocabulary、1,298 lesson_grammar

  Phase 3 — 课程重组与摘要：
  - 引入 Module 概念（48 个生活主题模块）
  - 模块级别分配：A1=6, A2=8, B1=10, B2=9, C1=8, C2=7
  - 生成 747 节课程的中英双语摘要
  - 关联 GSE learning objectives

  Phase 4 — 课程优化（14 个任务全部完成）：
  - 创建 english_courses 顶层实体
  - 多路径支持（curriculum_paths + path_nodes + lesson_variants）
  - 词汇算法升级（场景一致性评分，新词/复习词拆分）
  - 课程类型扩张（+326 节 → 总计 ~1,073 节）
  - 填充 vocabulary_pool（>25,000 条）

  **四、当前数据统计**
  
  汇总表格：
  | 指标 | 数值 | 说明 |
  |------|------|------|
  | 语法覆盖率 | 100% (1,239/1,239) | EGP 全部语法项已映射 |
  | 总课程数 | ~1,073 节 | 6 种教学活动类型 |
  | 模块总数 | 48 个 | A1:6, A2:8, B1:10, B2:9, C1:8, C2:7 |
  | 教学单元 | 115 个 | 按级别分布 |
  | 学习路径 | 2 条 | Speak for Life + Grammar for Tests |
  | 词汇池 | >25,000 条 | 供 SRS 调用 |
  | 每课新词 | 3-5 个 | 场景一致性评分算法 |
  | 每课复习词 | 2-3 个 | 知识巩固 |
  | 自动化测试 | >220 个 | pytest 套件 |

  课程类型分布表：
  | 类型 | 数量 | 说明 |
  |------|------|------|
  | Learning | 632 | 核心教学 |
  | Review | 115 | 每 Unit 一节 |
  | Practice | ~115 | 技能强化（仅元数据） |
  | Task | ~115 | 场景化任务（仅元数据） |
  | Assessment | ~48 | 模块测评（仅元数据） |
  | Project | ~48 | 模块项目（仅元数据） |

  **五、后续工作路线图**

  A. App 后端（Go/go-zero）— 尚未开始：
  - API 层、用户认证、SRS 调度引擎、自适应路径引擎、进度分析

  B. AI 活动生成 — 尚未开始：
  - Practice/Task/Assessment/Project 内容生成、LLM 对话集成

  C. 阅读内容填充 — 仅有表结构：
  - reading_content 待填充，按 CEFR 级别字数目标生成

  D. 前端/移动端（Flutter）— 尚未开始：
  - UI/UX、课程播放器、词汇复习、进度仪表板

  E. 已知局限性：
  - C2 词汇池薄、Practice/Task 仅元数据、无音频数据、SRS 逻辑未实现

  **六、项目文件结构**
  ```
  /Users/zwdm1/EfaEngDir/Course/
  ├── src/
  │   ├── arrangement/    # 课程编排核心算法
  │   ├── vocabulary/     # Phase 4 词汇重分配
  │   ├── population/     # 数据库填充脚本
  │   ├── models/         # 领域模型
  │   └── db/             # 数据库连接层
  ├── sql/                # SQL 迁移脚本（003-011）
  ├── docs/               # 设计文档
  └── tests/              # pytest 测试套件（>220 tests）
  ```

  **Must NOT do**:
  - 不要修改 `docs/course-restructure/` 下的任何文件
  - 不要执行任何数据库操作
  - 不要运行任何 Python 脚本

  **Recommended Agent Profile**:
  - **Category**: `writing`
    - Reason: 纯文档创建任务，无需编码能力
  - **Skills**: `[]`
    - 无需特殊 skills
  - **Skills Evaluated but Omitted**:
    - `efa-db`: 无需数据库操作（所有数据已在计划中提供）
    - `frontend-ui-ux`: 非 UI 任务

  **Parallelization**:
  - **Can Run In Parallel**: NO
  - **Parallel Group**: Sequential (single task)
  - **Blocks**: None
  - **Blocked By**: None

  **References**:

  **Pattern References**:
  - `docs/course-restructure/module-taxonomy.md` — 48 个模块的完整列表（可参考其格式风格）

  **Documentation References**:
  - `.sisyphus/plans/course-arrangement.md` — Phase 1 计划（已完成）
  - `.sisyphus/plans/grammar-driven-redesign.md` — Phase 2 计划（已完成）
  - `.sisyphus/plans/course-restructure.md` — Phase 3 计划（已完成）
  - `.sisyphus/plans/phase4-course-optimization.md` — Phase 4 计划（已完成）

  **Schema References**:
  - `sql/003_course_structure_tables.sql` — 核心课程表结构
  - `sql/004_grammar_driven_redesign.sql` — 语法驱动重构表结构
  - `sql/007_user_progress_tables.sql` — 用户进度表结构
  - `sql/009_phase4_schema.sql` — Phase 4 扩展表结构

  **Acceptance Criteria**:

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: Document created with all 6 sections
    Tool: Bash
    Preconditions: None
    Steps:
      1. ls -la docs/efa-project-overview.md → Assert file exists, size > 5000 bytes
      2. grep -c "## 一、项目概述" docs/efa-project-overview.md → Assert: 1
      3. grep -c "## 二、数据库架构总览" docs/efa-project-overview.md → Assert: 1
      4. grep -c "## 三、已完成的工作" docs/efa-project-overview.md → Assert: 1
      5. grep -c "## 四、当前数据统计" docs/efa-project-overview.md → Assert: 1
      6. grep -c "## 五、后续工作路线图" docs/efa-project-overview.md → Assert: 1
      7. grep -c "## 六、项目文件结构" docs/efa-project-overview.md → Assert: 1
    Expected Result: 文档包含完整的六大章节
    Evidence: grep output

  Scenario: Key database tables referenced
    Tool: Bash
    Preconditions: Document exists
    Steps:
      1. grep "english_courses" docs/efa-project-overview.md → Assert: found
      2. grep "egp_grammar_items" docs/efa-project-overview.md → Assert: found
      3. grep "lesson_vocabulary" docs/efa-project-overview.md → Assert: found
      4. grep "curriculum_paths" docs/efa-project-overview.md → Assert: found
      5. grep "user_vocabulary_mastery" docs/efa-project-overview.md → Assert: found
    Expected Result: 所有核心表名在文档中被正确引用
    Evidence: grep output

  Scenario: No existing files modified
    Tool: Bash
    Preconditions: None
    Steps:
      1. ls docs/course-restructure/module-taxonomy.md → Assert: unchanged
      2. git diff docs/course-restructure/ → Assert: no changes (or empty if not a git repo)
    Expected Result: 已有文件未被修改
    Evidence: diff output
  ```

  **Evidence to Capture:**
  - [x] grep output confirming all 6 sections present
  - [x] File size verification

  **Commit**: NO (documentation only, user can commit when ready)

---

## Commit Strategy

No commits — this is a documentation task. User will commit when ready.

---

## Success Criteria

### Verification Commands
```bash
ls -la docs/efa-project-overview.md  # Expected: file exists, >5KB
grep "## 一" docs/efa-project-overview.md  # Expected: 项目概述
grep "## 二" docs/efa-project-overview.md  # Expected: 数据库架构总览
grep "## 三" docs/efa-project-overview.md  # Expected: 已完成的工作
grep "## 四" docs/efa-project-overview.md  # Expected: 当前数据统计
grep "## 五" docs/efa-project-overview.md  # Expected: 后续工作路线图
grep "## 六" docs/efa-project-overview.md  # Expected: 项目文件结构
```

### Final Checklist
- [x] 文档创建于 docs/efa-project-overview.md
- [x] 六大章节完整
- [x] 所有数据库表正确引用
- [x] 四个 Phase 工作描述准确
- [x] 数据统计数字正确
- [x] 后续路线图完整
- [x] 未修改任何已有文件
