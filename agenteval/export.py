import json
from engine import ROOT,offline,pilot
from engine import compare, report, RULES
from holdout import unseen
cases=unseen()
pred=json.loads((ROOT/'data/unseen.json').read_text('utf8'))
hold=compare(report(cases,RULES[0]),report(cases,'DSH','v3',pred))
from benchmark import paired
result={'模型实测':paired(),'盲测复盘':pilot(),'新样本验证':hold,'规则回归':offline()}
for k,v in result.items():
    print(k,v['left']['hit'],v['right']['hit'],v['changes'])
(ROOT/'web/results.js').write_text('window.reports='+json.dumps(result,ensure_ascii=False,separators=(',',':')),'utf8')
