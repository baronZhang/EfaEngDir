# Draft: 课程编排系统 (Course Arrangement System)

## Requirements (confirmed)
- **目标用户**: 先做通用框架（可扩展，后续针对具体用户群定制）
- **输出形式**: 数据库表（课程结构）— 在 efa_dev_db 中创建
- **编排颗粒度**: 完整课程体系 (A1→C2, Level → Unit → Lesson → Activity 全层级)

## Database Data Inventory (Confirmed via Exploration)

### EVP (English Vocabulary Profile) — Cambridge
- **evp_words**: 15,696 rows — 基础词条（baseword, cefr_level, guideword, word_type）
- **evp_word_senses**: 141,923 rows — 词义详情（定义、例句、CEFR级别）
- CEFR分布: A1=784, A2=1594, B1=2937, B2=4164, C1=2410, C2=3807

### EGP (English Grammar Profile) — Cambridge
- **egp_grammar_items**: 1,239 rows — 语法点（cefr_level, guideword, can_do, 例句）
- CEFR分布: A1=109, A2=297, B1=342, B2=248, C1=130, C2=113

### GSE (Global Scale of English) — Pearson
- **gse_learning_objectives**: 5,740-7,492 rows — Can-do 描述语句（descriptor, gse分数, cefr, skill）
- **gse_grammar**: 5,836-6,329 rows — GSE语法描述
- **gse_vocabulary**: 37,258-41,402 rows — GSE词汇（word, cefr, gse, gse_level, topic层级JSONB）
- GSE分数范围: 10-90, 映射到 <A1 到 C2
- 注意: gse_vocabulary 中有部分 'N/A' 值需要清洗

### Existing Course Tables
- **courses**: 3 rows（示例数据 Go/Flutter/Microservices — 非英语课程）
- **Missing**: 无 lessons/units/modules/curriculum 表 — 需要从零设计

### Other Tables
- users, user_auths — 用户系统已存在
- 无自定义 enum 类型

## Research Findings: Course Design Best Practices

### Hierarchy Standard
Course → Section (CEFR Band) → Unit (Theme) → Lesson (Topic) → Activity (Interaction)

### Typical Quantities
- Sections: 6-9 (对应 A1-C2)
- Units per Section: 10-20
- Lessons per Unit: 5-7 (最后一课通常为复习/测验)
- Lesson Duration: App微学习 3-7分钟, 课堂 45-60分钟

### Content Distribution
- Vocabulary per Lesson: 5-7 new words
- Vocabulary per Unit: 20-30 unique words
- Per CEFR Level: ~500-600 headwords
- Grammar: 按复杂度递进排列

### The "Trinity" Model (GSE + EVP + EGP Integration)
| Component | Source | Function |
|-----------|--------|----------|
| Objective | GSE Learning Objectives | 定义目标 (Can-do) |
| Vocabulary | EVP | 定义词汇材料 |
| Grammar | EGP | 定义语法规则 |

### Spaced Repetition Ratios
- Introduction: 100% New
- Practice: 40% New / 60% Review
- Maintenance: 10% New / 90% Review

## Technical Decisions (confirmed)
- **课程路径**: 自适应路径 — 底层固定课程结构，预留 user_progress 支持跳级/个性化推荐
- **主题体系**: 基于 GSE topic 标签 — 直接利用 gse_vocabulary 中的 topic 层级（67个一级类别）
- **Activity 层级**: AI 动态生成 — 数据库只定义到 Lesson 级别（含词汇+语法目标），Activity 由 AI 实时生成
- **数据编排方式**: 先算法骨架 + AI 精调 — 算法按级别/topic 批量分配，AI 优化顺序/关联性/教学逻辑
- **技术栈**: Python 脚本（连接 PostgreSQL）
- **测试**: 算法部分需要自动化测试
- **现有 courses 表**: 仅为测试数据，无用，可清理/忽略

## Critical Design Decisions (from Metis review)
- **CEFR 级别结构**: 6 级 + 子级别排序 — 保留 6 个 CEFR Level (A1-C2)，但用 A2+/B1+/B2+ 作为 Level 内部的 Unit 排序依据。<A1 合并入 A1
- **内容不平衡策略**: 统一结构 + 补充池 — 每个 Level 约 10-15 Units × 5-7 Lessons，多余词汇放入补充池供 AI 使用
- **Audience 过滤**: GL + adult_general + academic — 词汇用 GL，学习目标和语法用 adult_general + academic
- **多义词处理**: 按词义拆分 — "right" 的 8 个定义视为 8 个独立词汇项
- **语法数据源**: EGP 为主 (1,239 条)，GSE 语法作为补充参考 — 不做强制映射
- **GSE 分数用途**: 用作 Level 内部词汇排序的主要依据（低 GSE 分先教）

## Metis-identified Issues (to address)
- GSE vocabulary 中 1,357 条 N/A 值需清洗
- GSE learning objectives 中 1,178 条 placeholder 描述需排除
- "Grammatical words" (168条，如 articles/prepositions) 需特殊处理：分散到各 Unit 作为功能性词汇
- 多 topic 词汇需去重：每个词义分配到其 PRIMARY topic
- ReadOnly 数据库用户认证问题需注意（可能需要用 myuser）

## Data Structure Details (from exploration)

### GSE Vocabulary Topics (67 top-level categories)
- topics 列: JSONB 数组的数组 — 包含完整层级 (Level 1 → 2 → 3)
- topic 列: 分号分隔的叶节点 topic 名称
- grammatical_categories 列: JSONB 数组 (["adjective"], ["noun"] 等)
- 最常见的叶节点 topics: Personal traits (749), Nationality (461)

### GSE Learning Objectives Skills
- Speaking: 3,074 | Writing: 2,031 | Listening: 1,228 | Reading: 1,159
- 覆盖 <A1 (10-21) 到 C2 (85-90)

### EGP Grammar Categories
- super_category 分组: MODALITY(187), CLAUSES(103), PAST/PRESENT/FUTURE(时态分组)
- sub_category 细分: can, could, should, relative, conditional 等
- B1 最多(342), 其次 A2(297)

### EVP Word Types
- 100+ word_type 变体 (noun, verb, nounverb 等)
- evp_word_senses: label 列存 CEFR 级别, definition + dict_example 为核心内容
- C2(38.8k) 和 B2(35.2k) 词义最多

## Scope Boundaries
- INCLUDE:
  1. 课程结构表设计 + 建表 (course_levels, units, lessons, lesson_vocabulary, lesson_grammar 等)
  2. 课程编排算法 + 数据填充 (Python 脚本)
  3. 用户进度追踪表 (user_progress 等)
  4. 数据清洗 (GSE N/A 值、topic 标准化等)
  5. 算法自动化测试
- EXCLUDE:
  - 前端 UI/App 开发
  - AI Activity 生成逻辑（仅定义接口/数据结构）
  - 语音/听力多媒体内容
  - 现有 courses 表迁移（直接忽略）
