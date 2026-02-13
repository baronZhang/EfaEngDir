# EFA 项目现状说明文档

## 一、项目概述
EFA (English For All) 是一款基于 AI 的英语教学应用，旨在为学习者提供从 CEFR A1 到 C2 级别的全覆盖教学内容。项目核心在于通过结构化的课程体系、自适应的学习路径以及 AI 驱动的练习生成，实现高效、个性化的英语学习体验。

*   **目标**：覆盖 CEFR A1-C2 全级别，提供高质量、结构化的教学内容。
*   **数据基础**：深度整合全球英语水平测试标准 (GSE)、英国文化教育协会语法大纲 (EGP) 以及英语词汇档案 (EVP)。
*   **技术栈**：
    *   **编排层**：Python（负责核心算法与数据处理）
    *   **数据库**：PostgreSQL
    *   **后端**（待开发）：Go/go-zero
    *   **前端**（待开发）：Flutter

## 二、数据库架构总览

### 2.1 源数据层 (Source Data, 只读)
存储底层语言标准数据，作为课程生成的基石。

| 表名 | 估计行数 | 说明 |
|------|----------|------|
| `gse_vocabulary` | ~41,402 | GSE 词汇全库，含 CEFR 级别、话题、GSE 分值、释义 |
| `gse_grammar` | — | GSE 官方语法项定义 |
| `gse_learning_objectives` | — | GSE 能力描述（can-do statements） |
| `egp_grammar_items` | 1,239 | EGP 语法项，含 super_category / sub_category / cefr_level |
| `evp_words` / `evp_word_senses` | — | EVP 英语词汇档案数据 |

### 2.2 课程结构层 (Course Structure)
定义课程的逻辑组织形式。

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

### 2.3 学习路径层 (Learner Paths)
支持不同学习目标的路径规划。

| 表名 | 行数 | 说明 |
|------|------|------|
| `curriculum_paths` | 2 | "Speak for Life" + "Grammar for Tests" |
| `path_nodes` | >200 | 路径有序节点 |
| `lesson_variants` | >200 | 路径专属课程变体 |

### 2.4 用户进度层 (User Progress)
追踪用户学习轨迹与掌握程度。

| 表名 | 说明 |
|------|------|
| `user_course_progress` | 用户当前位置 |
| `user_lesson_completions` | 课程完成记录 |
| `user_vocabulary_mastery` | SRS 词汇掌握追踪 |
| `user_grammar_mastery` | 语法掌握追踪 |
| `user_adaptive_events` | 自适应事件日志 |

### 2.5 数据关系图
```text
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

## 三、已完成的工作（四个阶段）

### Phase 1 — 课程编排系统
*   建立了核心课程骨架表结构。
*   开发了基于 Python 的编排算法 Pipeline。
*   初始产出约 60 个 Unit 和 283 节 Lesson。

### Phase 2 — 语法驱动重构
*   将编排逻辑从词汇驱动转为语法驱动，实现了 100% 的 EGP 语法覆盖。
*   引入了 `extension_reading` 机制，并将话题维度从 Unit 下降到 Lesson 级别。
*   产出：115 个 Unit、747 节 Lesson、5,017 条 `lesson_vocabulary`、1,298 条 `lesson_grammar` 映射。

### Phase 3 — 课程重组与摘要
*   引入了 Module 概念（48 个生活主题模块），按 CEFR 级别分布：A1:6, A2:8, B1:10, B2:9, C1:8, C2:7。
*   为 747 节核心课程生成了中英双语结构化摘要。
*   关联了 GSE Learning Objectives (Can-do statements)。

### Phase 4 — 课程优化
*   创建了 `english_courses` 顶层实体，完善了多路径支持架构（`curriculum_paths`, `path_nodes`, `lesson_variants`）。
*   升级了词汇分配算法，引入场景一致性评分，并明确区分新词与复习词。
*   课程规模扩张：新增 326 节课程，总数达到约 1,073 节。
*   填充了 `vocabulary_pool` (>25,000 条数据)。

## 四、当前数据统计

### 汇总数据
| 指标 | 数值 | 说明 |
|------|------|------|
| 语法覆盖率 | 100% (1,239/1,239) | EGP 全部语法项已完成映射 |
| 总课程数 | ~1,073 节 | 涵盖 6 种教学活动类型 |
| 模块总数 | 48 个 | 分布：A1:6, A2:8, B1:10, B2:9, C1:8, C2:7 |
| 教学单元 | 115 个 | 基于 EGP 语法大纲分布 |
| 学习路径 | 2 条 | Speak for Life (日常) + Grammar for Tests (备考) |
| 词汇池 | >25,000 条 | 供 SRS 自适应复习调用 |
| 每课新词 | 3-5 个 | 基于场景一致性评分算法分配 |
| 每课复习词 | 2-3 个 | 强化记忆巩固 |
| 自动化测试 | >220 个 | 完整的 pytest 测试套件验证 |

### 课程类型分布
| 类型 | 数量 | 说明 |
|------|------|------|
| Learning | 632 | 核心教学内容 |
| Review | 115 | 每个 Unit 配备一节复习课 |
| Practice | ~115 | 技能强化练习（当前仅存元数据） |
| Task | ~115 | 场景化任务（当前仅存元数据） |
| Assessment | ~48 | 模块阶段性测评（当前仅存元数据） |
| Project | ~48 | 模块综合项目（当前仅存元数据） |

## 五、后续工作路线图

### A. App 后端 (Go/go-zero) — 尚未开始
*   构建高性能 API 服务层。
*   实现用户认证与权限管理。
*   开发 SRS (间隔复习) 调度引擎。
*   实现自适应学习路径动态计算逻辑。
*   用户进度分析与报表系统。

### B. AI 内容生成 — 尚未开始
*   利用 LLM 自动生成 Practice/Task/Assessment/Project 的具体交互内容。
*   集成 AI 对话练习功能。

### C. 阅读内容填充 — 仅有表结构
*   根据 `reading_content` 表结构，按 CEFR 级别和字数目标生成分级阅读文章。

### D. 前端/移动端 (Flutter) — 尚未开始
*   UI/UX 设计与实现。
*   开发沉浸式课程播放器。
*   实现词汇复习与进度看板。

### E. 已知局限性
*   C2 级别词汇池相对较薄。
*   Practice/Task 等非核心课型目前仅有元数据，缺乏实际内容。
*   目前暂无音频/多媒体数据。
*   SRS 业务逻辑尚未在代码层面实现。

## 六、项目文件结构
```text
/Users/zwdm1/EfaEngDir/Course/
├── src/
│   ├── arrangement/    # 课程编排核心算法
│   ├── vocabulary/     # Phase 4 词汇分配与场景一致性算法
│   ├── population/     # 数据库填充与初始化脚本
│   ├── models/         # 领域模型与常量定义
│   └── db/             # 数据库连接与迁移基础层
├── sql/                # SQL 迁移脚本 (003-011)
├── docs/               # 项目设计与现状文档
└── tests/              # 完整的 pytest 测试套件 (>220 tests)
```
