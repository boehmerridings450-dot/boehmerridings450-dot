# 龙声杰 · AI 应用开发与产品交付

我关注 AI 在业务流程里最容易出错的环节。比如，客户把 10 件改成 20 件，系统应该提醒销售，还是把消息当成重复询盘？

**[打开在线作品集](https://boehmerridings450-dot.github.io/boehmerridings450-dot/)**　·　[询盘核验](https://boehmerridings450-dot.github.io/boehmerridings450-dot/#trade)　·　[多账号运营](https://boehmerridings450-dot.github.io/boehmerridings450-dot/#commerce)　·　[商品分镜](https://boehmerridings450-dot.github.io/boehmerridings450-dot/#creative)　·　[回归评测](https://boehmerridings450-dot.github.io/boehmerridings450-dot/#eval)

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
