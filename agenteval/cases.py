"""Independent fixtures. Each test gets its own history, never a previous test's state."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LABELS = ['跟进','补问','复核','重复']

def suite():
    rows = []
    for i in range(30):
        host = f'buyer{i}.example'
        name = ['星海','Apex','NORD','Luna','港湾'][i%5]+f' {i}'
        source = 'https://'+host
        base = dict(company=name, domain=host, source=source, product=['灯具','Tea','USB','杯子','Cable','Bag','鞋'][i%7],qty=str(5+i*7))
        def add(group, expected, previous=False, **changes):
            rows.append(dict(id=f'T{len(rows)+1:03}', group=group, expected=expected,
                             history=[base] if previous else [], row=base|changes))
        add('完整询盘','跟进')
        add('带路径来源','跟进',source=source+'/rfq?item='+str(i))
        add('大写域名','跟进',source=source.upper())
        add('重复提交','重复',True)
        add('别名归一','重复',True,company=name.replace(' ','.').upper())
        add('数量变化','复核',True,qty=str(6+i*7))
        add('产品变化','复核',True,product='Screen')
        add('同域异名','复核',True,company='Beta')
        add('同名异域','复核',True,domain='else.example',source='https://else.example')
        add('来源冲突','复核',source=source+'.other.example')
        add('非加密来源','复核',source=source.replace('https','http'))
        add('缺公司名','复核',company='　')
        add('缺产品','补问',product='')
        add('无效数量','补问',qty=['0','01','３','-1','1.5',''][i%6])
        add('多轮缺字段','补问',True,qty='')
        add('无效端口','复核',source=source+':99999')
        add('内嵌凭据','复核',source='https://alias@'+host)
        add('隐形空产品','补问',product=chr(8203))
    for i, item in enumerate(json.loads((ROOT/'data/independent.json').read_text('utf8'))):
        rows.append(dict(id=f'D{i+1:03}',group='独立边界',expected=item.pop('expected'),history=[],row=item))
    return rows

def sample(n):
    cases=suite()
    if n==len(cases):
        return cases
    # Interleave scenarios instead of simply taking the first customer.
    ordered=[cases[i*18+j] for i in range(30) for j in range(18)]
    return [ordered[(j%18)+18*((j+j//18)%30)] for j in range(min(n,540))]+cases[540:540+max(0,n-540)]

if __name__=='__main__':
    (ROOT/'data/cases.jsonl').write_text(''.join(json.dumps(c,ensure_ascii=False)+'\n' for c in suite()),'utf8')
