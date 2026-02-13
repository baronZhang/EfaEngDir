# Draft: 课程编排覆盖率优化 (Coverage Optimization)

## 问题分析

### 用户需求（confirmed）
1. **语法：必须全覆盖** — EGP语法树作为主线路线图，推动学习进度
2. **词汇：尽量覆盖** — 学习语法时配合不同场景，场景中嵌入不同词汇
3. **剩余词汇** — 放不进主线的词汇可放入"扩展阅读"

### 当前系统现状

**架构约束（硬编码上限）：**
- 每Level: 10-15 Units
- 每Unit: 5-7 Lessons  
- 每Lesson: 5-7 新词汇, 1-3 语法点
- **理论最大容量**: 15 × 7 × 7 = 735 词汇/Level, 15 × 7 × 3 = 315 语法/Level

**已确认的数据量（from learnings.md）：**
- 人口后: 60 units, 283 lessons, 1585 lesson-vocab, 782 lesson-grammar, 31783 vocab pool
- 每Level 10 units
- Clean GSE vocabulary: 33,490 条 (audience=GL, 无N/A)

### 核心问题
1. **语法覆盖不明** — 需要确认EGP语法是否全部被分配到lesson中
2. **词汇覆盖率低** — 33,490条清洗后词汇中，仅1,585条进入核心课程（~4.7%），31,783条在supplementary pool
3. **当前驱动模型是「词汇驱动」** — 课程围绕词汇topic构建unit，语法被round-robin分配到各unit
4. **用户希望转为「语法驱动」** — 语法树作为主线，词汇围绕语法场景分配

## 设计方向（待确认）

### 方向变化：从"词汇驱动"到"语法驱动"

**当前**:
```
Topic(词汇topic) → Unit → Lesson → 分配vocab → 均摊grammar
```

**建议**:
```
Grammar Tree(语法路线) → Unit → Lesson → 核心grammar → 匹配场景vocab
```

### 关键设计问题（待讨论）

1. **语法分组方式** — EGP有super_category(如MODALITY, CLAUSES, TENSES)，可按此分组为Unit？
2. **一个Unit对应多少语法点** — 语法作为主线，每Unit是1个语法大类还是多个？
3. **词汇如何匹配语法场景** — 同一语法点的练习需要不同场景(topic)的词汇
4. **扩展阅读schema** — 需要新的表还是复用vocabulary_pool?

## DB查询结果（已确认 2026-02-08）

### 源数据总量

| CEFR Level | GSE Vocab | EVP Vocab (Words) | EGP Grammar | GSE Grammar | GSE Learning Obj |
|:---:|:---:|:---:|:---:|:---:|:---:|
| <A1 | 1,097 | - | - | 405 | 507 |
| A1 | 1,442 | 784 | 109 | 586 | 689 |
| A2 | 1,639 | 1,594 | 297 | 710 | 867 |
| A2+ | 1,592 | - | - | 767 | 896 |
| B1 | 1,507 | 2,937 | 342 | 916 | 996 |
| B1+ | 3,586 | - | - | 751 | 822 |
| B2 | 5,100 | 4,164 | 248 | 819 | 1,007 |
| B2+ | 9,309 | - | - | 673 | 819 |
| C1 | 14,129 | 2,410 | 130 | 469 | 591 |
| C2 | 644 | 3,807 | 113 | 233 | 298 |
| **TOTAL** | **41,402** | **15,696** | **1,239** | **6,329** | **7,492** |

### 当前课程覆盖率

**词汇覆盖（Lesson中）：**
| Level | Available | Used | Pool | Coverage % | Gap |
|:---:|:---:|:---:|:---:|:---:|:---:|
| A1 | 1,442 | 302 | 586 | 20.9% | 1,140 |
| A2 | 1,639 | 276 | 1,105 | 16.8% | 1,363 |
| B1 | 1,507 | 278 | 3,812 | 18.4% | 1,229 |
| B2 | 5,100 | 310 | 12,463 | 6.1% | 4,790 |
| C1 | 14,129 | 310 | 13,310 | 2.2% | 13,819 |
| C2 | 644 | 309 | 307 | 48.0% | 335 |

**语法覆盖（Lesson中 vs GSE Grammar）：**
| Level | Available (GSE) | Used | Coverage % | Gap |
|:---:|:---:|:---:|:---:|:---:|
| A1 | 586 (+405 <A1) | 162 | 16.4% | 829 |
| A2 | 710 | 156 | 22.0% | 554 |
| B1 | 916 | 156 | 17.0% | 760 |
| B2 | 819 | 165 | 20.1% | 654 |
| C1 | 469 | 165 | 35.2% | 304 |
| C2 | 233 | 83 | 35.6% | 150 |

### 关键发现
1. **课程当前使用的是GSE Grammar（6,329条），不是EGP Grammar（1,239条）**
2. lesson_grammar表的egp_grammar_item_id字段实际存储的是gse_grammar.id
3. grammar_pool表不存在
4. EGP Grammar未被直接链接到课程中

### 关键决策点：EGP vs GSE Grammar
- **EGP Grammar**: 1,239条，有super_category/sub_category层级结构，适合做语法树
- **GSE Grammar**: 6,329条，更细粒度（带GSE分数），但缺乏层级分类结构
- **用户要求**: "EGP为主，GSE仅作补充"（from original constraints）
- **结论**: 新系统应以EGP 1,239条为主线，GSE Grammar可作为补充练习素材

## 设计决策（已确认）

| 问题 | 决策 | 来源 |
|------|------|------|
| Unit组织方式 | 语法为主线 + topic为场景 | 用户选择 |
| 每Level Unit数量 | 按语法量动态决定 | 用户选择 |
| 扩展内容存储 | 新建extension_reading表 | 用户选择 |
| 优化范围 | 完全重新设计 | 用户选择 |
| 语法来源 | EGP为主，GSE仅作补充 | 原始约束 |
| 语法覆盖 | 100%覆盖EGP | 用户确认 |
| 词汇覆盖 | 尽量覆盖，配合语法场景 | 用户确认 |
| 剩余词汇 | 放入extension_reading | 用户确认 |
| Unit的topic_id | 去掉，topic降级到Lesson层 | 用户选择（2026-02-08） |
| 词汇选择策略 | Level匹配 + Topic轮换 | 用户选择（2026-02-08） |
| Lesson约束 | 保持现有：5-7 vocab + 1-3 grammar/lesson | 用户选择（2026-02-08） |
| GSE Grammar角色 | 补充/参考，不在核心课程中 | 原始约束推导 |
| 测试策略 | TDD（已有pytest基础设施） | 基于现有项目推导 |

## 研究结果（2026-02-08 完成）

### EGP Grammar 层级结构
- **20+ super_categories**: MODALITY(342), PRONOUNS(152), PAST(119), CLAUSES(112), ADJECTIVES(78)...
- **90 unique sub_categories**: comparatives, phrasal, etc.
- **字段**: id, super_category, sub_category, cefr_level, guideword, can_do_statement, example, lexical_range
- **每Level分布**: A1=112, A2=288, B1=334, B2=214, C1=136, C2=112（NOTE: 与之前1,239总数有差异，可能含重复或level变体）

### 关键发现：lesson_grammar引用的是GSE Grammar而非EGP
- **lesson_grammar.egp_grammar_item_id 实际引用 gse_grammar.id**（列名误导！）
- 验证：887个unique ID，100%匹配gse_grammar，0%匹配egp_grammar_items
- **EGP Grammar目前完全未被课程使用！**
- v_clean_gse_grammar视图：`SELECT ... FROM gse_grammar WHERE audience_type IN ('adult_general', 'academic')`
- **无EGP-GSE直接映射**：两表之间没有FK，只能通过cefr_level和语义匹配关联

### 当前Grammar算法流转
1. **Source**: 从v_clean_gse_grammar加载（GSE Grammar, ~6329条）
2. **Loading**: populate.py的load_grammar()按CEFR level分桶
3. **Sorting**: 按GSE score升序排列（简单→复杂）
4. **Distribution**: Round-robin分配到units → lessons
5. **Constraints**: 每lesson 1-3 grammar items
6. **问题**: grammar_topic字段被加载但完全忽略，无任何分组逻辑

### GrammarItem当前模型
```python
@dataclass(frozen=True, slots=True)
class GrammarItem:
    grammar_id: str  # 实际是gse_grammar.id
    gse: int | None = None
```
— 极其简化，缺少category/topic等分组信息

### 重大设计影响
1. **需要切换grammar源**：从gse_grammar → egp_grammar_items
2. **需要丰富GrammarItem模型**：加入super_category, sub_category, guideword等
3. **需要新的分组逻辑**：基于super_category/sub_category构建grammar tree
4. **lesson_grammar表需要schema变更**：egp_grammar_item_id应真正指向egp_grammar_items.id
5. **GSE Grammar降级为补充**：可选用于补充练习，不再作为主线

## Open Questions（已全部解答 ✅）
- ✅ EGP层级结构：20+ super_categories, 90 sub_categories，足够做Unit分组
- ✅ GSE-EGP映射：无直接FK，只能语义匹配或通过cefr_level粗匹配
- ✅ 算法细节：round-robin分配，无分组逻辑，grammar_topic被忽略
- ✅ 当前引用关系：lesson_grammar引用的是gse_grammar，不是egp_grammar
