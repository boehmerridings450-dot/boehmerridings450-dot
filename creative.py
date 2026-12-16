"""生成可复核的拍摄计划，不调用模型。"""


def plan(selected: str, detected: str, scenes: list[str], clips: dict[str, str]) -> dict:
    selected, detected = selected.strip(), detected.strip()
    if not (selected or detected) or (selected and detected and selected != detected):
        return {"status": "确认品类", "choices": [x for x in (selected, detected) if x]}
    if not scenes or any(not shot.strip() for shot in scenes):
        raise ValueError("请先填写分镜内容")
    missing = [shot for shot in scenes if not clips.get(shot)]
    return {
        "category": selected or detected,
        "status": "补拍或改写" if missing else "待剪辑",
        "missing": missing,
        "timeline": [clips.get(shot) for shot in scenes],
    }

