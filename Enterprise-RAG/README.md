# Enterprise RAG · ERP 文档检索实验

![运行截图](preview.jpg)

[演示视频](https://boehmerridings450-dot.github.io/boehmerridings450-dot/demos/Enterprise-RAG.mp4)

```mermaid
flowchart LR
  用户问题 --> BM25和向量检索 --> RRF融合 --> 前八块重排 --> 原文编号
```


[交互报告](https://boehmerridings450-dot.github.io/boehmerridings450-dot/rag/) · [匿名排名](ranks.json) · [核心检索代码](retrieval.py)

一次检索失败可能有两个原因。目标章节没有进入候选集，或者进入了候选集却被排在后面。把候选范围固定在 8 块，就能分别验证这两类问题。

|策略|原题 Top 3 / 12|改写 Top 3 / 48|改写 MRR|
|---|---:|---:|---:|
|双字覆盖|11|34|0.549|
|BM25|10|35|0.556|
|BGE 向量|7|27|0.519|
|RRF 融合|10|32|0.557|
|融合后重排|11|41|0.729|

51 段文档按 500 字切分，重叠 40 字，共 66 块。RRF 常数为 60。混合检索前 8 块覆盖 44 道改写，重排后 41 道进入前三。相较 BM25 有 8 条新增命中、2 条退步。原题每题改写四次，不能视为 60 个独立业务意图。此处只评估检索。未评估答案准确率、线上时延或并发吞吐。

## 复现范围

运行 `python score.py` 可复算匿名排名指标。直接打开 web/index.html 或运行 `docker compose up --build` 访问 http://127.0.0.1:8771 查看报告。容器仅提供报告。

检索示例另用 10 段合成文本，输出来源编号和文本。安装 requirements.txt 后，在 models 下按以下两款模型的短名称建目录，各放入 tokenizer.json 和 onnx/model_quantized.onnx（放到同级，保留文件名），执行 `python retrieval.py 仓库怎样查批次来源`。首次加载校验权重 SHA256。

- [bge-small-zh-v1.5](https://huggingface.co/Xenova/bge-small-zh-v1.5) 用于编码
- [bge-reranker-base](https://huggingface.co/Xenova/bge-reranker-base) 用于前 8 块重排

原始业务文档和问题没有公开。合成样本用于运行流程，不能还原原始语料上的实验。