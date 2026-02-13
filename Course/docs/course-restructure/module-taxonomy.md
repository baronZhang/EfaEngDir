# Module Taxonomy and Unit Mapping (Task 1)

## Scope and data basis

- Data source: `efa_dev_db` (read-only SQL analysis), table set: `units`, `cefr_levels`, `topics`.
- Unit inventory verified: **115 units total** (`id 407-521`), distributed as A1=12, A2=22, B1=27, B2=22, C1=18, C2=14.
- This document is analysis + artifact only; no database writes were executed.

## Constraint feasibility note

Two requirements conflict at A1 and C2:

1. 8-12 modules per CEFR level
2. Every module must contain at least 2 units

Given current unit counts, max feasible modules with min 2 units/module are:

- A1: max `12 / 2 = 6`
- C2: max `14 / 2 = 7`

To keep the mapping implementable and avoid single-unit modules, this taxonomy uses:

- A1=6, A2=8, B1=10, B2=9, C1=8, C2=7 (total 48 modules)

If strict 8-12 modules must be enforced for A1/C2, at least one of these must change: unit inventory size, min-units-per-module rule, or cross-level module assignment policy.

## Design principles

- Life-theme first: module names are learner-facing scenarios, not grammar labels.
- CEFR progression: concrete personal themes at A1/A2, societal and abstract themes at C1/C2.
- Deterministic mapping: every unit id maps to exactly one module.
- Structural consistency: numbered grammar variants are grouped into the same module within each CEFR level.
- Mixed coverage: all `MIXED` units are explicitly assigned with rationale.

## Topic naming inspiration (from `topics`)

- A1/A2 grounding: `Family and self`, `House, home, and daily life`, `Food and drink`, `Shopping, money, and personal finance`, `Travel, transport and holidays`.
- B1/B2 expansion: `Education, study, and language`, `Workplace and jobs`, `Communication`, `Collaboration`, `Critical thinking`.
- C1/C2 abstraction: `Media, arts, literature, and entertainment`, `Politics and society`, `Law and crime`, `Science and technology`.

## Distribution summary

| CEFR | Units | Modules | Min Units/Module | Max Units/Module |
|---|---:|---:|---:|---:|
| A1 | 12 | 6 | 2 | 2 |
| A2 | 22 | 8 | 2 | 4 |
| B1 | 27 | 10 | 2 | 5 |
| B2 | 22 | 9 | 2 | 4 |
| C1 | 18 | 8 | 2 | 3 |
| C2 | 14 | 7 | 2 | 2 |

## Pedagogical Progression by CEFR Level

### A1 Progression

- Start from concrete personal identity and immediate home context, then move into routine actions and polite social coordination.
- End with functional beginner control for ability, simple intent, detail, and negation in everyday survival communication.

### A2 Progression

- Expand from personal description to practical home/shopping/service use-cases with stronger quantity and reference handling.
- Add clearer timeline control (past/future), then consolidate coherence through clause linking and discourse markers.

### B1 Progression

- Shift from practical daily communication to work-study collaboration, report framing, and interaction repair.
- Progress into layered narratives, process explanation, and multi-clause argument building with stronger stance control.

### B2 Progression

- Move into professional/public communication with strategic decision language, risk framing, and negotiation constraints.
- Consolidate persuasive argumentation, evidence-based retrospection, and high-precision service/process communication.

### C1 Progression

- Develop nuanced identity and stance expression, then strengthen rhetorical focus and diplomacy in high-stakes interaction.
- End with tighter media discourse control, policy/process framing, and precision reference management.

### C2 Progression

- Begin with expert critique and abstract argument architecture, then deepen precision in formal reference and institutional language.
- End with sophisticated alternative-framing and rebuttal competence across complex societal and professional scenarios.

---

## A1 Module Taxonomy
| Module Code | Module Name (EN) | Module Name (CN) | Description (EN) | Description (CN) | Unit IDs |
|---|---|---|---|---|---|
| A1-M01 | Me and People Around Me | 我与身边的人 | Build basic identity talk about yourself, family, and familiar people. | 用基础表达介绍自己、家人和熟悉的人。 | 415, 417 |
| A1-M02 | Daily Routines in Action | 日常作息与行动 | Describe daily habits and common actions in simple present-time contexts. | 在日常场景中描述习惯与常见行动。 | 416, 418 |
| A1-M03 | Home and Things Around Me | 我的家与身边事物 | Name and describe everyday objects using basic qualifiers and references. | 用基础限定与描述词谈论家中和身边物品。 | 411, 407 |
| A1-M04 | Friendly Conversation Basics | 友好对话基础 | Link short ideas for polite, simple social communication. | 把简短信息连接起来，完成礼貌的基础交流。 | 409, 410 |
| A1-M05 | Ability, Choices, and Simple Plans | 能力、选择与简单计划 | Express what you can do and what you plan to do next. | 表达你能做什么，以及接下来打算做什么。 | 413, 412 |
| A1-M06 | Clear Meaning: Detail and No | 清晰表达：细节与否定 | Add key details and clearly say what is not true. | 补充关键信息，并清楚表达否定含义。 | 408, 414 |

## A2 Module Taxonomy
| Module Code | Module Name (EN) | Module Name (CN) | Description (EN) | Description (CN) | Unit IDs |
|---|---|---|---|---|---|
| A2-M01 | People and Products in Daily Life | 日常生活中的人物与物品 | Describe people and things with richer detail for everyday communication. | 在日常交流中更细致地描述人物与事物。 | 419, 420, 432 |
| A2-M02 | Home, Shopping, and Quantity | 居家购物与数量表达 | Handle reference, amount, and choice in practical shopping and home contexts. | 在居家和购物场景中表达指代、数量与选择。 | 424, 425, 437, 438 |
| A2-M03 | Routine Tasks and Practical Actions | 例行任务与实际行动 | Manage recurring tasks clearly in present-time activity contexts. | 在当下行动场景中清晰表达例行任务。 | 436, 440 |
| A2-M04 | Plans and Possibilities | 计划与可能性 | Discuss future arrangements, ability, permission, and likelihood. | 讨论未来安排、能力、许可与可能性。 | 426, 428, 429, 430 |
| A2-M05 | Questions and Problem Checks | 提问与问题核对 | Ask alternatives, verify details, and correct misunderstandings. | 提出选择性问题、核对信息并纠正误解。 | 439, 431 |
| A2-M06 | Past Moments and Experience Sharing | 过去经历与经验分享 | Recount past events with clearer sequence and supporting detail. | 按更清晰的顺序和细节讲述过去经历。 | 434, 421 |
| A2-M07 | Connected Ideas for Speaking and Writing | 口语写作的衔接表达 | Connect clauses and discourse markers into short coherent messages. | 用从句和语篇衔接词组织简短连贯表达。 | 422, 423, 427 |
| A2-M08 | Services, Instructions, and Directions | 服务流程与方向指引 | Understand procedures, instructions, and movement in public spaces. | 理解并表达公共场景中的流程、指令与方向。 | 433, 435 |

## B1 Module Taxonomy
| Module Code | Module Name (EN) | Module Name (CN) | Description (EN) | Description (CN) | Unit IDs |
|---|---|---|---|---|---|
| B1-M01 | Work and Study Communication | 学习与职场沟通 | Report information and organize messages for class and workplace collaboration. | 在学习和职场协作中组织信息并进行汇报。 | 449, 466 |
| B1-M02 | Describing People, Products, and Situations | 人物、产品与情境描述 | Produce richer descriptive language for recommendation and comparison. | 使用更丰富的描述语言进行推荐与比较。 | 441, 442, 457 |
| B1-M03 | Efficient Daily Performance | 高效日常执行 | Describe actions, routines, and process flow with greater precision. | 更精准地描述行动、日常与执行流程。 | 443, 462, 467 |
| B1-M04 | Planning, Duty, and Possibility | 规划、责任与可能性 | Negotiate plans, obligations, and hypothetical options in real contexts. | 在真实场景中协商计划、责任与假设可能。 | 450, 452, 453, 454, 455 |
| B1-M05 | Problem-Solving Conversations | 问题解决型对话 | Challenge assumptions and resolve misunderstandings through interaction. | 通过互动质疑假设并解决误解。 | 456, 465 |
| B1-M06 | Narratives and Reflection | 叙事与复盘反思 | Tell layered stories and reflect on past developments. | 讲述多层次事件并对过往发展进行复盘。 | 459, 460 |
| B1-M07 | Processes and Space in Real Life | 真实场景中的流程与空间 | Explain service processes and movement across locations. | 说明服务流程以及跨地点的行动路径。 | 458, 461 |
| B1-M08 | Building Complex Arguments | 构建复杂论证 | Link coordinated and subordinated ideas into multi-step arguments. | 将并列与从属信息连接为多步骤论证。 | 444, 445, 446 |
| B1-M09 | Reference and Ownership in Context | 语境中的指代与所属 | Track who and what is being referenced in longer communication. | 在较长表达中准确追踪人物与事物指代。 | 448, 463, 464 |
| B1-M10 | Collaboration and Emphasis | 协作表达与重点强化 | Coordinate with others while highlighting key points clearly. | 在协作交流中清晰突出重点信息。 | 447, 451 |

## B2 Module Taxonomy
| Module Code | Module Name (EN) | Module Name (CN) | Description (EN) | Description (CN) | Unit IDs |
|---|---|---|---|---|---|
| B2-M01 | Professional Profiles and Offerings | 专业形象与方案呈现 | Present people, roles, and offerings in polished professional language. | 用更专业的语言呈现人物角色与方案内容。 | 468, 480 |
| B2-M02 | Formal Reporting and Public Communication | 正式汇报与公开沟通 | Organize reporting language for stakeholders and public audiences. | 面向利益相关方和公众组织正式汇报表达。 | 473, 488 |
| B2-M03 | Strategy, Risk, and Decisions | 策略、风险与决策 | Evaluate options, risks, obligations, and probable outcomes. | 评估选项、风险、义务与可能结果。 | 474, 476, 477, 478 |
| B2-M04 | Negotiation and Constraint Management | 协商与约束管理 | Handle conflict, limitations, and trade-offs in negotiation contexts. | 在协商场景中处理冲突、限制与权衡。 | 479, 471 |
| B2-M05 | Case Histories and Evidence Review | 案例经历与证据回顾 | Analyze prior events and evidence to support present conclusions. | 通过回顾过往事件与证据支持当前结论。 | 482, 483 |
| B2-M06 | Policy, Process, and Compliance | 政策流程与合规表达 | Explain institutional rules, procedures, and compliance requirements. | 说明制度规则、流程和合规要求。 | 481, 472 |
| B2-M07 | Real-Time Operations and Execution | 实时运营与执行 | Coordinate ongoing actions with precise timing and action detail. | 以精确的时间与动作细节协调实时执行。 | 485, 489, 469 |
| B2-M08 | Public Argument and Focus | 公共论证与信息聚焦 | Build persuasive claims and foreground key information in discussion. | 在讨论中构建有说服力的论点并突出重点。 | 470, 475 |
| B2-M09 | Services, Reference, and Navigation | 服务场景中的指代与导航 | Give clear reference and directional guidance in complex service settings. | 在复杂服务场景中清晰表达指代与路径指引。 | 484, 486, 487 |

## C1 Module Taxonomy
| Module Code | Module Name (EN) | Module Name (CN) | Description (EN) | Description (CN) | Unit IDs |
|---|---|---|---|---|---|
| C1-M01 | Identity and Nuanced Characterization | 身份建构与细腻刻画 | Characterize people and concepts with nuanced descriptive precision. | 以细腻且精准的方式刻画人物与概念。 | 490, 501 |
| C1-M02 | High-Performance Interaction | 高阶实时互动 | Sustain fluent high-pressure interaction in formal spoken contexts. | 在正式高压口语场景中保持流畅互动。 | 504, 507 |
| C1-M03 | Structured Argument and Rhetorical Focus | 结构化论证与修辞聚焦 | Shape argument architecture and rhetorical emphasis for persuasion. | 通过结构与修辞焦点提升论证说服力。 | 492, 493, 495 |
| C1-M04 | Influence, Diplomacy, and Stance | 影响力、外交表达与立场 | Express stance, uncertainty, and diplomacy in sensitive communication. | 在敏感沟通中表达立场、不确定性与外交策略。 | 498, 499, 500 |
| C1-M05 | Policy and Procedure Language | 政策与流程语言 | Describe formal processes, responsibilities, and institutional control. | 描述正式流程、职责分工与制度控制。 | 502, 494 |
| C1-M06 | Strategic Time Framing | 战略时间框架 | Switch between retrospective and prospective framing for decisions. | 在决策表达中灵活切换回顾与前瞻框架。 | 496, 503 |
| C1-M07 | Media Narrative and Critical Questions | 媒体叙事与批判性提问 | Organize extended discourse and probe assumptions critically. | 组织较长语篇并以批判性问题检验假设。 | 497, 506 |
| C1-M08 | Precision and Reference Control | 精准修饰与指代控制 | Control fine-grained precision and cohesion in dense discourse. | 在复杂语篇中控制细粒度修饰与衔接指代。 | 491, 505 |

## C2 Module Taxonomy
| Module Code | Module Name (EN) | Module Name (CN) | Description (EN) | Description (CN) | Unit IDs |
|---|---|---|---|---|---|
| C2-M01 | Cultural Critique and Evaluation | 文化批评与评估 | Evaluate ideas, values, and artifacts with expert-level nuance. | 以专家级细腻度评估观念、价值与文化产物。 | 508, 513 |
| C2-M02 | Advanced Argument Architecture | 高阶论证架构 | Build layered reasoning with tight logical and rhetorical control. | 以严密逻辑与修辞控制构建层级化论证。 | 510, 511 |
| C2-M03 | Formal Reference Precision | 正式语篇中的精确指代 | Maintain exact reference across complex academic and policy discourse. | 在复杂学术与政策语篇中保持精确指代。 | 512, 521 |
| C2-M04 | Strategic Possibility and Obligation | 策略性可能与义务判断 | Express subtle probability, expectation, and obligation at expert level. | 在高阶表达中呈现细微的可能性、预期与义务。 | 516, 517 |
| C2-M05 | Scenario Planning and Retrospection | 情景预判与复盘回溯 | Model future scenarios while contrasting past trajectories. | 对未来情景进行预判并与过去轨迹对照。 | 514, 520 |
| C2-M06 | Institutional Process Communication | 制度流程沟通 | Describe high-stakes institutional processes and constraints precisely. | 精准描述高风险制度流程及其约束条件。 | 519, 509 |
| C2-M07 | Nuanced Opposition and Alternatives | 细腻反驳与替代方案 | Present sophisticated counter-positions and alternative pathways. | 提出高阶反驳观点与替代路径方案。 | 518, 515 |

---

## A1 Unit Mapping
| Unit ID | Unit Title | Grammar Sub-Category | Module Code |
|---:|---|---|---|
| 407 | ADJECTIVES | combining | A1-M03 |
| 408 | ADVERBS | adverb phrases - form | A1-M06 |
| 409 | CLAUSES | coordinated | A1-M04 |
| 410 | CONJUNCTIONS | coordinating | A1-M04 |
| 411 | DETERMINERS | articles | A1-M03 |
| 412 | MIXED | future simple (with will and shall) | A1-M05 |
| 413 | MODALITY | can | A1-M05 |
| 414 | NEGATION | negation | A1-M06 |
| 415 | NOUNS | noun phrases | A1-M01 |
| 416 | PRESENT | present continuous | A1-M02 |
| 417 | PRONOUNS | indefinite - thing, -one, -body etc | A1-M01 |
| 418 | VERBS | linking | A1-M02 |

## A2 Unit Mapping
| Unit ID | Unit Title | Grammar Sub-Category | Module Code |
|---:|---|---|---|
| 419 | ADJECTIVES (1) | combining | A2-M01 |
| 420 | ADJECTIVES (2) | superlatives | A2-M01 |
| 421 | ADVERBS | adverb phrases - form | A2-M06 |
| 422 | CLAUSES (1) | comparatives | A2-M07 |
| 423 | CLAUSES (2) | phrases/exclamations | A2-M07 |
| 424 | DETERMINERS (1) | articles | A2-M02 |
| 425 | DETERMINERS (2) | quantity | A2-M02 |
| 426 | FUTURE | future continuous | A2-M04 |
| 427 | MIXED | discourse markers in writing | A2-M07 |
| 428 | MODALITY (1) | adjectives | A2-M04 |
| 429 | MODALITY (2) | may | A2-M04 |
| 430 | MODALITY (3) | will | A2-M04 |
| 431 | NEGATION | negation | A2-M05 |
| 432 | NOUNS | noun phrases | A2-M01 |
| 433 | PASSIVES | passives: form | A2-M08 |
| 434 | PAST | past continuous | A2-M06 |
| 435 | PREPOSITIONS | prepositions | A2-M08 |
| 436 | PRESENT | present continuous | A2-M03 |
| 437 | PRONOUNS (1) | demonstratives | A2-M02 |
| 438 | PRONOUNS (2) | quantity | A2-M02 |
| 439 | QUESTIONS | alternatives | A2-M05 |
| 440 | VERBS | linking | A2-M03 |

## B1 Unit Mapping
| Unit ID | Unit Title | Grammar Sub-Category | Module Code |
|---:|---|---|---|
| 441 | ADJECTIVES (1) | combining | B1-M02 |
| 442 | ADJECTIVES (2) | superlatives | B1-M02 |
| 443 | ADVERBS | adverb phrases - form | B1-M03 |
| 444 | CLAUSES (1) | comparatives | B1-M08 |
| 445 | CLAUSES (2) | coordinated | B1-M08 |
| 446 | CLAUSES (3) | subordinated | B1-M08 |
| 447 | CONJUNCTIONS | coordinating | B1-M10 |
| 448 | DETERMINERS | articles | B1-M09 |
| 449 | DISCOURSE MARKERS | discourse markers in writing | B1-M01 |
| 450 | FUTURE | future continuous | B1-M04 |
| 451 | MIXED | focus | B1-M10 |
| 452 | MODALITY (1) | adjectives | B1-M04 |
| 453 | MODALITY (2) | expressions with be | B1-M04 |
| 454 | MODALITY (3) | must | B1-M04 |
| 455 | MODALITY (4) | would | B1-M04 |
| 456 | NEGATION | negation | B1-M05 |
| 457 | NOUNS | noun phrases | B1-M02 |
| 458 | PASSIVES | get and have | B1-M07 |
| 459 | PAST (1) | past continuous | B1-M06 |
| 460 | PAST (2) | present perfect continuous | B1-M06 |
| 461 | PREPOSITIONS | prepositions | B1-M07 |
| 462 | PRESENT | present continuous | B1-M03 |
| 463 | PRONOUNS (1) | demonstratives | B1-M09 |
| 464 | PRONOUNS (2) | reflexive | B1-M09 |
| 465 | QUESTIONS | alternatives | B1-M05 |
| 466 | REPORTED SPEECH | reported speech | B1-M01 |
| 467 | VERBS | patterns_that clauses | B1-M03 |

## B2 Unit Mapping
| Unit ID | Unit Title | Grammar Sub-Category | Module Code |
|---:|---|---|---|
| 468 | ADJECTIVES | combining | B2-M01 |
| 469 | ADVERBS | adverb phrases - form | B2-M07 |
| 470 | CLAUSES | comparatives | B2-M08 |
| 471 | CONJUNCTIONS | coordinating | B2-M04 |
| 472 | DETERMINERS | articles | B2-M06 |
| 473 | DISCOURSE MARKERS | discourse markers in writing | B2-M02 |
| 474 | FUTURE | future continuous | B2-M03 |
| 475 | MIXED | focus | B2-M08 |
| 476 | MODALITY (1) | adjectives | B2-M03 |
| 477 | MODALITY (2) | expressions with be | B2-M03 |
| 478 | MODALITY (3) | must | B2-M03 |
| 479 | NEGATION | negation | B2-M04 |
| 480 | NOUNS | noun phrases | B2-M01 |
| 481 | PASSIVES | get and have | B2-M06 |
| 482 | PAST (1) | past continuous | B2-M05 |
| 483 | PAST (2) | past simple | B2-M05 |
| 484 | PREPOSITIONS | prepositions | B2-M09 |
| 485 | PRESENT | present continuous | B2-M07 |
| 486 | PRONOUNS (1) | demonstratives | B2-M09 |
| 487 | PRONOUNS (2) | reflexive | B2-M09 |
| 488 | REPORTED SPEECH | reported speech | B2-M02 |
| 489 | VERBS | linking | B2-M07 |

## C1 Unit Mapping
| Unit ID | Unit Title | Grammar Sub-Category | Module Code |
|---:|---|---|---|
| 490 | ADJECTIVES | combining | C1-M01 |
| 491 | ADVERBS | adverb phrases - form | C1-M08 |
| 492 | CLAUSES | comparatives | C1-M03 |
| 493 | CONJUNCTIONS | coordinating | C1-M03 |
| 494 | DETERMINERS | possessives | C1-M05 |
| 495 | FOCUS | focus | C1-M03 |
| 496 | FUTURE | future continuous | C1-M06 |
| 497 | MIXED | discourse markers in writing | C1-M07 |
| 498 | MODALITY (1) | adjectives | C1-M04 |
| 499 | MODALITY (2) | might | C1-M04 |
| 500 | NEGATION | negation | C1-M04 |
| 501 | NOUNS | noun phrases | C1-M01 |
| 502 | PASSIVES | get and have | C1-M05 |
| 503 | PAST | past perfect simple | C1-M06 |
| 504 | PRESENT | present continuous | C1-M02 |
| 505 | PRONOUNS | demonstratives | C1-M08 |
| 506 | QUESTIONS | alternatives | C1-M07 |
| 507 | VERBS | patterns_with to and -ing | C1-M02 |

## C2 Unit Mapping
| Unit ID | Unit Title | Grammar Sub-Category | Module Code |
|---:|---|---|---|
| 508 | ADJECTIVES | combining | C2-M01 |
| 509 | ADVERBS | adverb phrases - form | C2-M06 |
| 510 | CLAUSES | comparatives | C2-M02 |
| 511 | CONJUNCTIONS | coordinating | C2-M02 |
| 512 | DETERMINERS | demonstratives | C2-M03 |
| 513 | FOCUS | focus | C2-M01 |
| 514 | FUTURE | future in the past | C2-M05 |
| 515 | MIXED | alternatives | C2-M07 |
| 516 | MODALITY (1) | adverbs | C2-M04 |
| 517 | MODALITY (2) | ought | C2-M04 |
| 518 | NEGATION | negation | C2-M07 |
| 519 | PASSIVES | get and have | C2-M06 |
| 520 | PAST | past continuous | C2-M05 |
| 521 | PRONOUNS | possessive | C2-M03 |

---

## Module -> Unit Mapping Artifact (Complete)

```text
A1
A1-M01 -> [415, 417]
A1-M02 -> [416, 418]
A1-M03 -> [411, 407]
A1-M04 -> [409, 410]
A1-M05 -> [413, 412]
A1-M06 -> [408, 414]

A2
A2-M01 -> [419, 420, 432]
A2-M02 -> [424, 425, 437, 438]
A2-M03 -> [436, 440]
A2-M04 -> [426, 428, 429, 430]
A2-M05 -> [439, 431]
A2-M06 -> [434, 421]
A2-M07 -> [422, 423, 427]
A2-M08 -> [433, 435]

B1
B1-M01 -> [449, 466]
B1-M02 -> [441, 442, 457]
B1-M03 -> [443, 462, 467]
B1-M04 -> [450, 452, 453, 454, 455]
B1-M05 -> [456, 465]
B1-M06 -> [459, 460]
B1-M07 -> [458, 461]
B1-M08 -> [444, 445, 446]
B1-M09 -> [448, 463, 464]
B1-M10 -> [447, 451]

B2
B2-M01 -> [468, 480]
B2-M02 -> [473, 488]
B2-M03 -> [474, 476, 477, 478]
B2-M04 -> [479, 471]
B2-M05 -> [482, 483]
B2-M06 -> [481, 472]
B2-M07 -> [485, 489, 469]
B2-M08 -> [470, 475]
B2-M09 -> [484, 486, 487]

C1
C1-M01 -> [490, 501]
C1-M02 -> [504, 507]
C1-M03 -> [492, 493, 495]
C1-M04 -> [498, 499, 500]
C1-M05 -> [502, 494]
C1-M06 -> [496, 503]
C1-M07 -> [497, 506]
C1-M08 -> [491, 505]

C2
C2-M01 -> [508, 513]
C2-M02 -> [510, 511]
C2-M03 -> [512, 521]
C2-M04 -> [516, 517]
C2-M05 -> [514, 520]
C2-M06 -> [519, 509]
C2-M07 -> [518, 515]
```

---

## MIXED + Numbered Variant Handling

### Numbered Variant Grouping Policy

All numbered variants stay in one module within the same CEFR level:

- A2: `ADJECTIVES (1-2)` -> `A2-M01`; `DETERMINERS (1-2)` + `PRONOUNS (1-2)` -> `A2-M02`; `MODALITY (1-3)` -> `A2-M04`.
- B1: `ADJECTIVES (1-2)` -> `B1-M02`; `CLAUSES (1-3)` -> `B1-M08`; `MODALITY (1-4)` -> `B1-M04`; `PAST (1-2)` -> `B1-M06`; `PRONOUNS (1-2)` -> `B1-M09`.
- B2: `MODALITY (1-3)` -> `B2-M03`; `PAST (1-2)` -> `B2-M05`; `PRONOUNS (1-2)` -> `B2-M09`.
- C1: `MODALITY (1-2)` -> `C1-M04`.
- C2: `MODALITY (1-2)` -> `C2-M04`.

### MIXED Unit Assignment Rationale

| Unit ID | CEFR | Grammar Sub-Category | Assigned Module | Rationale |
|---:|---|---|---|---|
| 412 | A1 | future simple (with will and shall) | A1-M05 | Future intent naturally pairs with basic ability and plan-making in beginner life scenarios. |
| 427 | A2 | discourse markers in writing | A2-M07 | Discourse markers are cohesion tools, best taught with clause-linking for short coherent writing. |
| 451 | B1 | focus | B1-M10 | Focus structures support emphasizing priorities in collaboration and team communication. |
| 475 | B2 | focus | B2-M08 | Focus structures are central to persuasive public argument and controlled emphasis. |
| 497 | C1 | discourse markers in writing | C1-M07 | Advanced media-style narrative requires explicit discourse organization and critical framing. |
| 515 | C2 | alternatives | C2-M07 | Alternative framing is core to high-level rebuttal and nuanced counter-positioning. |

---

## SQL checks for completeness and consistency

Use these checks after Task 3 populates `modules` and `units.module_id`.

```sql
-- 1) All units mapped exactly once (no orphan module_id)
SELECT COUNT(*) AS total_units,
       COUNT(*) FILTER (WHERE module_id IS NOT NULL) AS mapped_units,
       COUNT(*) FILTER (WHERE module_id IS NULL) AS unmapped_units
FROM units;
-- Expected: total_units=115, mapped_units=115, unmapped_units=0

-- 2) No cross-level module assignment
SELECT COUNT(*) AS cross_level_rows
FROM units u
JOIN modules m ON u.module_id = m.id
WHERE u.cefr_level_id <> m.cefr_level_id;
-- Expected: 0

-- 3) Every used module has >=2 units
SELECT m.id, cl.code AS cefr, m.name_en, COUNT(u.id) AS unit_count
FROM modules m
JOIN cefr_levels cl ON cl.id = m.cefr_level_id
LEFT JOIN units u ON u.module_id = m.id
GROUP BY m.id, cl.code, m.name_en
HAVING COUNT(u.id) < 2
ORDER BY cl.code, m.name_en;
-- Expected: 0 rows

-- 4) Module counts by level (this taxonomy)
SELECT cl.code, COUNT(m.id) AS module_count
FROM modules m
JOIN cefr_levels cl ON cl.id = m.cefr_level_id
GROUP BY cl.code, cl.sort_order
ORDER BY cl.sort_order;
-- Expected: A1=6, A2=8, B1=10, B2=9, C1=8, C2=7

-- 5) Numbered variants are not split across modules
WITH numbered AS (
  SELECT u.id,
         cl.code,
         REGEXP_REPLACE(u.title, ' \([0-9]+\)$', '') AS base_title,
         u.module_id
  FROM units u
  JOIN cefr_levels cl ON cl.id = u.cefr_level_id
  WHERE u.title ~ ' \([0-9]+\)$'
)
SELECT code, base_title, COUNT(DISTINCT module_id) AS module_variants
FROM numbered
GROUP BY code, base_title
HAVING COUNT(DISTINCT module_id) > 1
ORDER BY code, base_title;
-- Expected: 0 rows

-- 6) MIXED units are fully assigned with module names
SELECT u.id, cl.code, u.grammar_sub_category, m.name_en
FROM units u
JOIN cefr_levels cl ON cl.id = u.cefr_level_id
LEFT JOIN modules m ON m.id = u.module_id
WHERE u.grammar_super_category = 'MIXED'
ORDER BY cl.sort_order;
-- Expected: 6 rows, none with NULL module name

-- 7) Full CEFR-level distribution sanity
SELECT cl.code,
       COUNT(u.id) AS units_in_level,
       COUNT(DISTINCT u.module_id) AS used_modules,
       MIN(cnt.units_per_module) AS min_units_per_module,
       MAX(cnt.units_per_module) AS max_units_per_module
FROM cefr_levels cl
JOIN units u ON u.cefr_level_id = cl.id
JOIN (
  SELECT module_id, COUNT(*) AS units_per_module
  FROM units
  GROUP BY module_id
) cnt ON cnt.module_id = u.module_id
GROUP BY cl.code, cl.sort_order
ORDER BY cl.sort_order;
-- Expected: used_modules = [6,8,10,9,8,7], min_units_per_module >= 2
```
