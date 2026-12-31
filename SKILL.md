---
name: business-troubleshooting-skill
description: 业务系统线上问题排查：状态与流程异常/链路断点静默缺失/重复与幂等失效/数据不一致/规则配置主数据问题/外部依赖异常/异步时序竞态/部分成功与补偿异常/权限身份问题/变更引入/容量限流积压/人工流程外操作/实现与PRD预期不符/计算精度/输入数据质量/生命周期清理等业务问题时使用。双层设计——Agent 调查层（排查思路、工具契约、知识与代码索引）+ 人决断层（按 PM/运营/程序员分受众输出，最终决断人审）。业务无关，靠 profile 适配具体系统；只做上层编排，依赖日志/只读数据/代码读取等基础工具。不用于服务健康、容器、K8s 等基础设施排查。
---

# 业务线上问题排查（business-troubleshooting-skill）

查的是业务问题：单据为什么卡住、状态为什么没流转、该生成的为什么没生成、
金额为什么对不上、规则为什么没生效。不是服务挂没挂、容器健不健康。

## 双层结构

**第一层 · Agent 调查层**：排查思路、工具契约、知识与代码库索引，
Agent 用它把根因查到证据能支撑的最远处。
**第二层 · 人决断层**：排查不总能到根因，也常需要业务判断。
按受众（PM / 运营 / 程序员）给不同输出，**最终决断永远人审**——
Agent 给 verdict + 证据 + 选项，交人决断。unresolved 是一等答案，
宁可说查到哪、缺什么，也不编造根因。

## 前提：没有证据面就没有排查

本 Skill 只做上层编排。接入一个业务系统前，先按
[references/tool-contracts.md](references/tool-contracts.md) 核对证据面：
**必需**（缺一不可）：线上日志查询、线上数据只读读取（只读 API 或从库）、
关联项目代码读取。**推荐**：配置/开关查询、变更事件（发布/重启/外部依赖调整）、
上下游回执查询、知识库召回。缺必需项时明说降级到什么程度，
不假装能查。系统适配写进 profile（templates/profile.yaml），
领域速查（表名/单号形态/状态枚举）只进 profile，不进 Skill 本体。

## 排查链三段

1. **入口治理**：归一问题描述（对象/现象/时间/影响面）→ 知识路由定对象归属（1.5 强制）→ 去重聚合与并发防重
   （重复出现 vs 正在恶化分开）→ 形态分类（十六类形态，见 investigation-mindset）
   → 召回历史案例（过三门才复用）→ 确定性检查先行。
2. **证据调查**：定界与 onset → 判新旧/慢性 → 什么变了（发布/配置/主数据/外部）
   → 过度代表分析（哪类单据/组织/渠道占比异常）→ 切片取证（三交叉）
   → 影响面与止血选项。详见 [references/workflow.md](references/workflow.md)。
3. **决断与沉淀**：verdict 卡 + 分受众输出 → 人审决断 → 处置/补偿按纪律执行
   并验证状态变化 → 结构化打标 → 知识沉淀（PR 化）→ 评测回流。

## 铁律（违反即停）

1. **三交叉**：代码给判定条件、日志给运行时取值、数据给当前与历史状态；
   三者不能同时支撑的结论只能写「推断/待确认 + 怎么确认」。
2. **否定结论四前提**：说「没发生/不存在/不是这个原因」前，
   检索条件、时间窗、数据源覆盖、量级对照四项必须验过。
3. **0 命中先怀疑自己**：换短标识、缩窗口、去过滤，取已知有数据的
   对照窗口验证查询方式，再下「不存在」结论。
4. **错误分层**：原始错误 → 包装错误 → 衍生错误，找到最早且
   不属于失败处理逻辑的那条；兜底值会掩盖真实故障。
5. **只读默认**：写操作/补偿走人审 + 可逆优先 + 一次一轮 + 验收看状态字段
   变化不看返回码。补偿假成功是十六类形态之一。
6. **结论三级**：已证 / 推断 / 待确认写法不同；业务口径与系统事实
   分开取证、分开结论。
7. **先路由后深挖**：报障标识符先经 profile 域信号词与标识符登记表
   路由到候选域、逐域定对象归属，再进判别清单；未路由先深挖
   单一域得出的结论无效。见 workflow 入口治理 1.5。

## 路由

- [references/investigation-mindset.md](references/investigation-mindset.md) — 十六类形态、五证据面、判别法
- [references/form-checklists.md](references/form-checklists.md) — 十六类逐类判别清单（信号/顺序/排除/交人决断）
- [references/workflow.md](references/workflow.md) — 排查链三段详解
- [references/profile-setup.md](references/profile-setup.md) — 新系统接入：profile 生成与冒烟验证
- [references/tool-contracts.md](references/tool-contracts.md) — 必需/推荐工具、契约、接入适配矩阵
- [references/human-decision.md](references/human-decision.md) — 分受众输出、决断包、升级路径
- [references/safety-governance.md](references/safety-governance.md) — 脱敏覆盖表、权限、写操作、补偿纪律
- [references/learning-loop.md](references/learning-loop.md) — 轨迹、打标、召回、知识提炼沉淀、评测与进化
- [references/knowledge-adapter.md](references/knowledge-adapter.md) — 知识契约：工作区沉淀（必有）与无库/内部/外部知识库适配
- [scripts/setup.py](scripts/setup.py) — 初始化脚手架：建工作区、校验 profile 完整性
- [templates/](templates/) — profile / verdict 报告 / 轨迹 / 打标 schema / 工具目录
- [examples/](examples/) — profile 适配示例（脱敏示意）
