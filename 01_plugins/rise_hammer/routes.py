"""Match adjacent live action samples to source commands, independent of ARM unit tests."""
import csv
from collections import Counter,defaultdict

def candidates(i,to,cmd,raw):
    if to==1:return {4269} if raw==4269 else {234,235,236,239}
    if to==99:return {4298,4303,4306}
    if to==4:return {-3,-9}
    if cmd==9:
        if raw==4301:return {4079,4084,4475}
        if raw==298:return {4078,4080,4475}
        brave={4133,4136,4159,4162,4166,4169,4172,4175,4179,4180}
        if i in (4269,4447,4448,4449,4478,4480,4305):return brave
        return {4060,4063,4070,4073,4078,4080,4139,4142,4146,4151,4154,4157,4475}|brave
    if to==4449:return {4447,4448,4449}
    if to==4094:return {4092,4093,4094}
    if to==340:return {338,340}
    if to==1931:return {1931,1934,1935}
    return {to}

def routes(run,out,actions):
    live=defaultdict(list)
    for p,q in zip(actions[1:],actions[2:]):
        if not p[6] or p[0]!=q[0] or p[17]!=str(q[4]) or p[18]!=q[1]:continue
        target=int(q[6]) if q[6] else -int(q[5] or 0)
        live[int(p[6]),target].append((p,q))
    ends=[['source','MOT','target','sourceCut','expectedFirst','result','test','last','first','time','observed']]
    def natural(i,mid,to,t,entry):
        items=[(p,q) for p,q in live.get((i,to),[]) if abs(float(q[7])-entry)<.3]
        sample=['']*4
        if items:
            p,q=items[-1]
            sample=[p[0],p[8],q[7],q[1]]
        ends.append([i,mid,to,t,entry,'live' if items else 'not observed',*sample,len(items)])
    for row in csv.reader((run/'ground.csv').open()):
        if row[2]=='end' and int(row[3]):
            natural(int(row[0]),int(row[1]),int(row[3]),float(row[5]),float(row[4]))
    natural(4081,111,4081,32,0)
    natural(4081,111,4082,32,1)
    if (run/'steam_cuts.csv').is_file():
        source=defaultdict(list)
        prior=None
        for q in csv.DictReader((run/'steam_cuts.csv').open(encoding='utf-8-sig')):
            q['arrival']=int(prior['prevMOT']) if prior and prior['MOT']==q['prevMOT'] else 0
            prior=q
            source[int(q['prevMOT']),int(q['MOT'])].append(q)
        mids={int(x[0]):int(x[1]) for x in csv.reader((run/'ground.csv').open()) if x[2]=='end'}
        ends[0].extend(['nextMOT','steamPairs','steamWithinFrame','steamTick','steamLast','steamFirst'])
        for row in ends[1:]:
            mid=mids[row[2]]
            pool=source[int(row[1]),mid]
            # Both Strength entrances use 314. A regular change from
            # 142 and a spin transfer from 196 are distinct paths.
            if row[0] in (4308,4483):
                arrival=142 if row[0]==4308 else 196
                pool=[q for q in pool if q['arrival']==arrival]
            good=[q for q in pool if row[5]=='live' and
                  abs(float(q['last'])-float(row[7]))<1 and abs(float(q['first'])-float(row[8]))<1]
            sample=(good or pool or [{}])[0]
            row.extend([mid,len(pool),len(good),*[sample.get(x,'') for x in ('tick','last','first')]])
    with (out/'gu_continuations.csv').open('w',newline='',encoding='utf-8-sig') as s:
        csv.writer(s).writerows(ends)
    print('Unseen continuations',[(v[0],v[2]) for v in ends[1:] if v[5]!='live'])
    data=[['source','mot','command','raw','start','end','queue','target','expectedFirst','result','test','time','lastFrame','next','nextFrame','held','press','count','condition']]
    missing=defaultdict(list)
    tally=Counter()
    for row in csv.reader((run/'ground.csv').open()):
        if row[2]!='edge':continue
        i,mid,to,cmd,t,e,pre,entry,blend,raw,yaw,when=map(int,row[:2]+row[3:])
        result='not observed'
        best=['']*7
        seen=0
        quality=-1
        for dest in sorted(candidates(i,to,cmd,raw)):
            for p,q in live.get((i,dest),[]):
                f=float(p[8])+1
                # Half-open releases can target different leaves at the shared frame.
                # Frame tolerance covers a missed sample, never an extra node.
                if f+1<t or (e and f>e+1):continue
                # Water Strike X and A converge. A captured transition
                # alone is insufficient to tell which button caused it.
                if i==4226 and to==4227 and not int(p[20])&{1:8192,2:4096}[cmd]:continue
                if i==4080 and cmd==2 and f>t+1:continue
                if cmd==23 and (raw==246 and q[3]!='3' or raw==245 and q[3]!='2'):continue
                if abs(float(q[7])-(entry+1))>.3:continue
                seen+=1
                result='live'
                # Prefer the final differential run and retain the
                # earliest stable sample when several tests tie.
                weight=(4 if p[0] in ('delivery','layout','footwork','swing','spincuts','power','holdroutes','other','finishes','roundend') else 0)
                weight+=int((not e or t<=f<=e) and (cmd!=23 or int(p[20])&0x8000!=0))
                if weight>quality:
                    best=[p[0],q[1],p[8],dest,q[7],p[19],p[20]]
                    quality=weight
        if i in (4092,4447) and t>30:
            cuts=live.get((i,i+1),[])
            if cuts and any(float(q[7])==17 for p,q in cuts):
                result='cut at 30'
                p,q=next((p,q) for p,q in cuts if float(q[7])==17)
                best=[p[0],q[1],p[8],i+1,q[7],p[19],p[20]]
        if result=='not observed':missing[i].append(f'{to}.{raw}' if cmd in (9,10) else str(to))
        tally[result]+=1
        data.append([i,mid,cmd,raw,t,e,pre,to,entry+1 if result!='cut at 30' else 17,result,*best,seen,when])
    with (out/'gu_routes.csv').open('w',newline='',encoding='utf-8-sig') as s:
        csv.writer(s).writerows(data)
    print('Edges',dict(tally))
    if missing:print(' '.join(f'{i}:'+','.join(links) for i,links in missing.items()))

