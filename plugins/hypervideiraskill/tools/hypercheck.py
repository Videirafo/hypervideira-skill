"""Original offline validation CLI. No network, writes, or third-party dependencies."""
import argparse,json,math,statistics,sys

def number(v,minimum=0):
    if isinstance(v,bool) or not isinstance(v,(float,int)) or not math.isfinite(v) or v<minimum:
        raise ValueError('invalid numeric value')
    return v

def ratio(target, baseline):
    target=number(target)
    if not isinstance(baseline,list) or not baseline: raise ValueError('baseline required')
    baseline=[number(x) for x in baseline]
    mean=statistics.mean(baseline); median=statistics.median(baseline)
    if mean<=0: raise ValueError('zero baseline')
    return {'ratio':target/mean,'mean':mean,'median':median,'n':len(baseline),'exploratory':len(baseline)<10}

def retention(duration,position,before,after):
    duration=number(duration); position=number(position); before=number(before); after=number(after)
    if duration==0 or position>100: raise ValueError('duration must be positive; position 0–100')
    return {'seconds':duration*(position/100),'drop_pp':before-after,'causality':'not established'}

def chapters(duration,starts):
    duration=number(duration)
    if not isinstance(starts,list): raise ValueError('starts must be a list')
    starts=[number(x) for x in starts]
    if any(x!=int(x) for x in starts): raise ValueError('chapter timestamps must be whole seconds')
    reasons=[]
    if len(starts)<3: reasons.append('at least three chapters')
    if not starts or starts[0]!=0: reasons.append('first timestamp must be zero')
    if any(b-a<10 for a,b in zip(starts,starts[1:]+[duration])): reasons.append('each chapter must span at least ten seconds, including the last')
    return {'valid':not reasons,'reasons':reasons,'policy':'check current platform requirements separately'}

def intervals(items):
    if not isinstance(items,list): raise ValueError('intervals must be a list')
    spans=[]; seen=set()
    for item in items:
        if not isinstance(item,dict) or not isinstance(item.get('id'),str) or not item['id'] or item['id'] in seen: raise ValueError('unique nonempty string id required')
        start,end=number(item['start']),number(item['end']); resource=item.get('resource','default')
        if not isinstance(resource,str) or not resource or start>=end: raise ValueError('invalid resource or interval')
        seen.add(item['id']);spans.append((resource,start,end,item['id']))
    spans.sort(); conflicts=[]
    for i,(res,start,end,id_) in enumerate(spans):
        for res2,start2,end2,id2 in spans[i+1:]:
            if res2!=res or start2>=end: break
            if start<end2: conflicts.append([id_,id2])
    return {'valid':not conflicts,'conflicts':conflicts,'note':'same time unit and timezone required; server concurrency not tested'}

def frames(fps,seconds):
    fps=number(fps); seconds=number(seconds)
    if fps==0 or seconds==0: raise ValueError('positive fps and duration required')
    raw=fps*seconds
    if not math.isfinite(raw): raise ValueError('frame count overflow')
    count=math.ceil(raw)
    return {'frames':count,'duration_seconds':count/fps,'rounding':'ceil'}

def budget(available,tasks,reserve=0):
    available=number(available); reserve=number(reserve)
    if reserve>available or not isinstance(tasks,list): raise ValueError('invalid budget')
    total=math.fsum(number(x) for x in tasks)
    remaining=available-reserve-total
    return {'total':total,'remaining':remaining,'fits':remaining>=-1e-9,'reserve':reserve}

def hook(scores):
    if not isinstance(scores,list) or len(scores)!=5 or any(type(v)!=int or not 0<=v<=2 for v in scores): raise ValueError('five integer scores between 0 and 2 required')
    return {'score':sum(scores),'maximum':10,'type':'editorial rubric, not prediction'}

OPS={'ratio':ratio,'retention':retention,'chapters':chapters,'intervals':intervals,'frames':frames,'budget':budget,'hook':hook}
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('operation',choices=OPS);p.add_argument('json',help='JSON object of named parameters, or - to read stdin');a=p.parse_args(argv)
    try:
        raw=sys.stdin.read(1_000_001) if a.json=='-' else a.json
        if len(raw)>1_000_000: raise ValueError('input too large')
        data=json.loads(raw)
        if not isinstance(data,dict): raise ValueError('JSON object required')
        if a.operation=='intervals' and isinstance(data.get('items'),list) and len(data['items'])>1000: raise ValueError('at most 1000 intervals')
        result=OPS[a.operation](**data)
        print(json.dumps(result,ensure_ascii=False,allow_nan=False));return 0
    except (ValueError,TypeError,KeyError,OverflowError) as e:
        print(json.dumps({'error':str(e)},ensure_ascii=False),file=sys.stderr);return 2
if __name__=='__main__': sys.exit(main())
