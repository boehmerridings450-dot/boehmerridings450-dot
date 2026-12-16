# 龙声杰 · AI 应用开发与企业交付

我做过制造业 ERP、外贸询盘处理和电商内容工具。下面三个项目分别回答模型怎么选、失败怎么处理、检索结果怎么验证。

**[打开交互作品集](https://boehmerridings450-dot.github.io/boehmerridings450-dot/)**

| 源码 | 实验 | 演示 |
|---|---|---|
| [AgentEval](https://github.com/boehmerridings450-dot/AgentEval) | 同一批 36 条合成询盘，比较两款模型的误判、P95 延迟和费用。 | [交互](https://boehmerridings450-dot.github.io/boehmerridings450-dot/agenteval/web/) · [12 秒回放](https://boehmerridings450-dot.github.io/boehmerridings450-dot/demos/AgentEval.mp4) |
| [ModelRouter](https://github.com/boehmerridings450-dot/ModelRouter) | 切换 6 组故障，查看超时重试、备用模型与人工复核。 | [交互](https://boehmerridings450-dot.github.io/boehmerridings450-dot/agenteval/web/router.html) · [12 秒回放](https://boehmerridings450-dot.github.io/boehmerridings450-dot/demos/ModelRouter.mp4) |
| [Enterprise-RAG](https://github.com/boehmerridings450-dot/boehmerridings450-dot/tree/main/Enterprise-RAG) | 48 条改写中，重排让 8 条进入前三，另有 2 条退步。 | [交互](https://boehmerridings450-dot.github.io/boehmerridings450-dot/rag/) · [12 秒回放](https://boehmerridings450-dot.github.io/boehmerridings450-dot/demos/Enterprise-RAG.mp4) |

## 业务案例

| 推荐体验 | 可以检查什么 |
| --- | --- |
| [AgentEval · 评测看板](https://boehmerridings450-dot.github.io/boehmerridings450-dot/agenteval/web/) | [项目源码](agenteval/) · 逐条复盘 4 个错误，另看 12 条新增样本与 546 条规则回归 |
| [视频粗剪 · 匹配决策](https://boehmerridings450-dot.github.io/boehmerridings450-dot/#cut) | 固定第一名得分，提高第二名得分，观察何时转人工 |
| [ERP · 发货分摊](https://boehmerridings450-dot.github.io/boehmerridings450-dot/#erp) | 两行相同物料，已发 12 件时检查两行余额 |
| [企业知识检索 · Top K](https://boehmerridings450-dot.github.io/boehmerridings450-dot/#search) | 查看 12 道离线题的目标章节排名，比较 Top 1 到 Top 5 |
| [外贸销售 · 询盘去重](https://boehmerridings450-dot.github.io/boehmerridings450-dot/#eval) | 查看数量变更导致的误判，比较修复前后的处理结果 |

**[下载离线作品集](https://github.com/boehmerridings450-dot/boehmerridings450-dot/archive/HEAD.zip)** · 解压后双击 `index.html`，无需登录或 API Key。

| 场景 | 可以验证的行为 | 查看实现 |
| --- | --- | --- |
| TradeAgent · 询盘核验 | 同一客户改量时转复核，输入缺失时补问 | [规则](https://github.com/boehmerridings450-dot/boehmerridings450-dot/blob/HEAD/trade.py) |
| CommerceFlow · 多账号运营 | 接管 B 的咨询，再重试 A，观察两个任务是否互相影响 | [交互演示源码](https://github.com/boehmerridings450-dot/boehmerridings450-dot/blob/HEAD/index.html) |
| CreativeStudio · 商品内容 | 品类冲突先确认，缺镜头时输出补拍清单 | [分镜规则](https://github.com/boehmerridings450-dot/boehmerridings450-dot/blob/HEAD/creative.py) |
| AgentEval · 离线回归 | 逐条比对预期和实际结果，按类别统计错例 | [评测脚本](https://github.com/boehmerridings450-dot/boehmerridings450-dot/blob/HEAD/evaluate.py) |

### [在线对比两种判断规则](https://boehmerridings450-dot.github.io/boehmerridings450-dot/#eval)

```mermaid
flowchart LR
 A[询盘字段] --> B{公司与来源一致?}
 B -->|否| C[销售复核]
 B -->|是| D{字段完整?}
 D -->|否| E[补问]
 D -->|是| F{历史需求}
 F -->|无记录| G[跟进]
 F -->|数量或商品改变| C
 F -->|相同| H[重复]
```

在 cases.csv 最后两行，Zen 先询价 10 件画框，再改为 20 件。只按公司去重会漏掉第二次询盘。这里保留首次有效记录，用后续询盘的商品和数量做比较。实际部署还需要订单号、采购人和时间窗口。

### 本地验证

Python 3.10+，仅用标准库。在解压目录执行

```bash
python evaluate.py
python -m unittest -v
```

评测覆盖 24 条合成询盘。把最后一条的数量改回 10 且保持预期不变，可以看到误差行和非零退出码。
这些是使用 AI 辅助整理的离线示例，仅验证规则与交互，不含商业源码、模型推理、真实账户操作或线上业绩。
