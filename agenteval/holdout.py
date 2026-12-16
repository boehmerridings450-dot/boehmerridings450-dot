from engine import *
def unseen():
    h=dict(company='Bay Ltd',source='https://bay.example',domain='bay.example',product='pump',qty='20')
    rows=[]
    def add(group,expected,prev,**kwargs):
        rows.append(dict(id=f'H{len(rows)+1:02}',group=group,expected=expected,history=[h] if prev else [],row=h|kwargs))
    add('多轮改量且缺产品','补问',1,qty='15',product='')
    add('来源与字段双异常','复核',0,qty='-1',source='http://bay.example')
    add('带合法端口','跟进',0,source='https://bay.example:443/a')
    add('域名后缀伪装','复核',1,source='https://bay.example.other.example')
    add('同名变体多轮','重复',1,company='BAY.Ltd',source='https://BAY.EXAMPLE/catalog')
    add('数字含小数点','补问',0,qty='2.0')
    add('同域更换主体','复核',1,company='View')
    add('全角数量','补问',1,qty='２０')
    add('新主体新域名','跟进',1,company='Lake',domain='lake.example',source='https://lake.example')
    add('变更产品与数量','复核',1,product='nozzle',qty='17')
    add('空白产品','补问',0,product=' '+chr(8203)+' ')
    add('前导零','补问',0,qty='020')
    return rows

def prompt():
    return '只处理以下合成数据，不调用任何工具。'+PROMPTS['v3']+'仅返回一个JSON数组，按顺序输出12个分类标签字符串，无解释。'+json.dumps([blind(c) for c in unseen()],ensure_ascii=False)

if __name__=='__main__':
    import sys
    sys.stdout.buffer.write(prompt().encode())
