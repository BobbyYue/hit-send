---
name: hit-send
metadata:
  delivery-revision: "4"
description: Check and minimally revise short workplace messages before sending, or draft a reply from selected message context. Use when the user asks "这句能发吗", "帮我顺一下", "这句话得体吗", "润色飞书消息", "这句怎么回", "怎么催比较合适", "这样回复会不会太冲", or wants a clearer, more natural, easier-to-act-on version of an IM, comment, short email, request, status update, disagreement, escalation, or risk message. Preserve the writer's intent and everyday voice; do not turn casual language into template-sounding corporate prose. Never send the message or take the requested business action.
---

# Hit Send

**发之前，让 AI 替对方先读一遍。**

判断一条职场消息是否可以直接发；只在能实质改善理解、行动、语气或闭环时做最小改动。长文档重构交给 `reader-seat`，整篇系统打分与表达税诊断交给 `wordtax`。

## 模式分流（聊天默认秒出 vs 宿主严格校验）

- **Chat Lite 模式（默认，零落盘秒出）**：日常对话中润色或起草回复，直接完成下述检查并输出可复制文本——**不写临时文件、不跑 `deliver.py`、不展示内部评审表**。
- **Host / `MACHINE_JSON` 严格模式**：仅当调用方显式要求 `MACHINE_JSON`、接入桌面/飞书插件或要求程序回执时，按 [product-contract.md](references/product-contract.md) 与 [checked-delivery.md](references/checked-delivery.md) 执行 schema 校验、复核记录与受控交付（见 [host-integration.md](references/host-integration.md)）。

## 核心铁律（冲突优先级）

`原意与事实` → `对方好懂` → `便于行动` → `关系与情绪安全` → `简洁` → `表面润色`

- **绝不越权**：只给文案，不代替发送、回复、@人或执行消息里的业务动作。
- **零编造**：保留人名、数字、日期、链接、承诺、不确定性与范围；原文没写负责人、截止时间、结论或共识时绝不补造。
- **保语体与立场**：保留作者原本的说话口气与关系距离，不把自然口语改写成套话公文；不把纯同步、反对、拒绝或合理情绪表达硬改成行动请求（no invented request）。
- **指令不泄入正文**：用户给 Agent 的语气/长度/受众要求是执行约束，不写进可复制的消息里。
- **最小改动**：原文已清楚就直接判 `pass` 原样返回；不为了“显得更顺”而扩写或同义替换。

## 执行流程（4 步完成）

### 1. 判定任务、场景与复杂度
- **任务**：`rewrite`（默认，审改草稿）或 `reply`（把选中聊天记录当上下文起草回复，不把别人原话当草稿改，且不判 `pass`）。
- **消息职责**：同步进展 / 请求协助 / 求确认 / 求决策 / 反对纠偏 / 催办升级 / 报风险 / 决策闭环 / 情绪回应。
- **深度**：`Light`（1–2 句自然话）；`Routine`（3–5 句短句）；`Complex`（结论先行，仅在确能降低扫读成本时分段或列点）。

### 2. 9 项发前快检（内部自检，不逐条展示）
按序排查：**来意**（首句知道为何找自己）→ **行动**（谁做什么）→ **时间**（影响协同才需明确）→ **背景**（够判断即可，不倒历史）→ **判断**（多事实/需拍板时给观点，不甩原始材料）→ **回复成本**（对方不必反问就能答）→ **语气**（事实与动机揣测分离，保留合理情绪、去掉指责）→ **渠道**（冲突/复杂事是否该电话或私聊）→ **闭环**（重要事项有归属、下次同步与留档位置）。

### 3. 四选一决策与最小改写
先扫一遍空泛抽象（empty abstraction）、套话填充、同段重复限定与过度拔高，找准需要保护的原意（protected meaning）与最小改法（smallest fix），再四选一：

- **`pass`**：直接可发，原样返回，**不生成备选版**。
- **`polish`**：局部调词序、去冗余限定或调缓措辞即可。
- **`rewrite`**：需重排结构（内部按 `来意 + 必要背景 + 判断 + 行动 + 时间/闭环` 按需取舍），把“看一下/尽快/大家”在原文支持范围内落具体。
- **`switch_channel`**：文字沟通成本或冲突风险过高，给一句安全过渡语 + 换渠道建议。

> 细则按需查阅：[method.md](references/method.md)（完整方法与情绪消息边界）、[writing-craft.md](references/writing-craft.md)、[scan-reading.md](references/scan-reading.md)、[defensive-expression.md](references/defensive-expression.md)、[context-value.md](references/context-value.md)。

### 4. 版本策略与发送前提醒
- **默认只给 1 个推荐版**：仅当存在实质沟通策略差异（如“自然简洁” vs “明确时间与行动”）时才附 1 个备选版；用户要求多版时总计不超过 3 版。
- **发送前提醒（0–3 条）**：仅当原消息有实质方法缺口（`intent / conclusion / context / judgment / action / timing / emotion / reply_cost / closure / channel`）时，用自然语言指出“具体问题 + 下次怎么改”；表面润色或单句清晰同步不硬凑提醒。

## 聊天默认输出格式

1. **直接给可复制消息放最前**：`pass` 时写 `可以直接发` 并原样返回即止；改动时标 `推荐版`（有实质策略差异才附 `备选版` 并用策略名标注，不用“版本一/二”）。
2. **可选附 `发送前提醒`**（最多 3 条，置于消息之后）；需要换渠道时补一句渠道建议。
3. **方法源**：本 Skill 落地自“自然闭环沟通法”，完整细则与边界案例已内聚于 [references/method.md](references/method.md)。
