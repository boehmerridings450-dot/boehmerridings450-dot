# AgentEval · 外贸询盘回归评测

[在线查看报告](https://boehmerridings450-dot.github.io/boehmerridings450-dot/agenteval/web/)

业务问题是客户修改数量后是否仍被去重、来源异常时能否阻止误跟进，以及模型输出能否直接传给下游接口。固定四个标签「跟进、补问、复核、重复」，逐项对比结果。所有输入由合成企业和保留域名构造。

## [ModelRouter 询盘网关](https://boehmerridings450-dot.github.io/boehmerridings450-dot/agenteval/web/router.html)

基于本次离线对比，优先 Flash。公司名为空、HTTPS 或域名检查失败直接复核。超时或 5xx 重试一次，429 或格式错误直接切换 Pro，备用失败返回人工标记。只缓存主模型成功结果。两个模型共用供应商，无法隔离供应商整体故障。

- python router_eval.py 用已保存的 36 条结果回放，10 条规则分流，模拟调用 26 次。缓存有效期内原样重放无新增调用。另用模拟上游验证并发合并、限流和 6 条 DSH 故障用例。python -m unittest -v 运行测试，TEST_REDIS_URL 指向独立空 Redis 时还会验证跨实例读取。
- 默认不调用云端。仅在可信本机开启 ROUTER_LIVE=1 并设置 DEEPSEEK_API_KEY，启动后在 /docs 选 POST /api/router/classify，提交 history 数组与 row 对象，字段见下例。会向 DeepSeek 发送输入并产生费用。GET /api/router/metrics 提供进程计数。REDIS_URL 可选，未配置则使用进程内缓存。
- 示例输入 `{"history":[],"row":{"company":"Bay","domain":"bay.example","source":"https://bay.example","qty":"20","product":"pump"}}`
- 单用户本机演示，默认 60 请求/秒、4 并发、缓存 300 秒。限流和相同请求合并仅在一个进程内生效。无公网鉴权、租户隔离或真实工单派发，请勿直接暴露到公网。

## 真实模型对比 · 2026-12-17

固定 v3 并附相同 JSON 示例，温度 0、关闭思考。取 18 条开发、12 条新增和 6 条边界样本。逐条对两个模型并行发起请求，等待该对返回再发下一对。每模型 36 次，含网络往返。单轮复用题集，不能推断线上效果。P95 取升序第 35 个值。

| 模型 | 严格命中 | P50 / P95 毫秒 | 输入 / 缓存命中 / 输出 | 36 次估算费用 |
| --- | --- | --- | --- | --- |
| deepseek-flash | 36/36 | 505.35 / 949.52 | 9263 / 1792 / 191 | ¥0.00827 |
| deepseek-v4-pro | 31/36 | 908.33 / 1135.57 | 9155 / 4736 / 205 | ¥0.02336 |

按[当次空闲时段价格](https://api-docs.deepseek.com/zh-cn/quick_start/pricing/)分别计算命中、未命中输入和输出，非实际账单。Pro 在 3 条 HTTP 来源上误判。事后加协议检查，原批次回放为 34/36，仍错 T001 和 H08，需独立验证。原始分类及用量在 data/paired.json。python export.py 仅回放。重新调用需自行配置 DEEPSEEK_API_KEY 并移走旧的 paired.json，运行 python benchmark.py 会产生费用，价格参数需随时段更新。

## 三组补充实验不能合并

| 实验 | A | B | 解释 |
|---|---:|---:|---|
| 18 个开发样本 | DSH v2 14/18 | DSH v3 18/18 | 3 个标签越界，1 个空白公司名误判。v3 根据这些错误修改 |
| 12 个新增组合样本 | 历史规则 11/12 | DSH v3 12/12 | 冻结提示词后新增，单轮批量，未重复采样 |
| 546 条规则用例 | 历史规则 456/546 | 修订规则 546/546 | 18 类模板 × 30 组变体 + 6 条独立构造的边界样本。修复非法端口、URL 用户信息、零宽空产品三类问题，各 30 条 |

v2/v3 指提示词版本。每批 DSH 使用一次 headless 会话，输入只含历史与当前记录，不给答案。模型底层版本及 Token 未由命令行报告。留存的是分类字符串数组，页面按位置严格匹配，无效枚举按错计。样本少、模板重复、有开发集反馈，结果不能外推到真实客户或整个 Agent。只测试结构化询盘路由，不包含采集和 CRM 写入。

## 本地使用

- 解压后双击 web/index.html 可看报告、筛选错例、导出 JSON。公开站点采用此模式，不接收评测请求。
- Python 3.12 执行 `python -m pip install -r requirements.txt`，再执行 `python -m uvicorn app:app --host 127.0.0.1 --port 8769` 或 Windows 双击 start.cmd。打开 http://127.0.0.1:8769 可新建规则评测和读取历史。默认 SQLite。
- 可选本地 Ollama。启动前设置环境变量 EVAL_MODELS 为已安装模型名，用英文逗号隔开。按需配置 OLLAMA_URL，默认 http://127.0.0.1:11434。模型 A/B 单次各 1 到 54 条，串行执行。可选模型裁判，裁判意见不改变严格匹配分。P95 统计单次分类请求，Token 合计只包含分类器输入与输出，缺项不估算，裁判另计。服务仅供本机使用。
- Docker Compose 可选。先设置 AGENTEVAL_PASSWORD 为随机的长字母数字串，执行 `docker compose up --build`。使用 PostgreSQL 存储运行历史。不要同时启动两个 8769 服务。

## 复现和检查

1. `python cases.py` 重建 data/cases.jsonl。每条用例单独初始化历史。cases.py 定义预期，trade.py 是原始路由，engine.py 加入输入校验和报告对比。
2. `python export.py` 重跑规则并读取 data 下 pilot、retry、unseen 三份 DSH 输出，生成 web/results.js。此命令不发起模型调用。holdout.py 可打印新样本盲测输入。更换模型需另跑，不能将回放算作实时推理。
3. `python -m unittest -v` 测试评测逻辑、接口限制、错误处理及模拟模型和裁判。可选安装 Playwright 和 Chromium 后运行 `python verify_ui.py` 做浏览器测试。
4. 选中 T001 可查看原始输出「新客户跟进」与接口枚举「跟进」的差异。T210 展示空白公司名。新增样本 H11 用于检查零宽字符。

前端为 Vue 3 本地发行包，许可见 web/vue-LICENSE.txt。
