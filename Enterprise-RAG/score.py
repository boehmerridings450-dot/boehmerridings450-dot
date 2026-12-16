from pathlib import Path
import json
scores=json.loads(Path(__file__).with_name('ranks.json').read_text('utf8'))
for name,ranks in scores.items():
    assert len(ranks)==60
    for group in [ranks[:12],ranks[12:]]:
        print(name,len(group),sum(0<x<=3 for x in group),round(sum(1/x for x in group if x)/len(group),3))
assert all((x<=8)==(y<=8) for x,y in zip(scores['混合'],scores['重排序']))
