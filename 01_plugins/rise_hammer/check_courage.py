"""Summarize the focused 0.4 comparison after evidence.py and combat_proof.py.
Read only reduced tables. A missing run never counts as a successful test.
"""
import csv,sys
from pathlib import Path
from collections import Counter,defaultdict
from evidence import write
import ground

def validate(root,full=False):
    def read(name):
        with (root/(name+'.csv')).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
    new=set(ground.nodes)-set(ground.base_nodes)
    nodes={int(x['node']):x for x in read('gu_nodes')}
    assert len(nodes)==121 and len(new)==31
    todo=[i for i in sorted(new) if not int(nodes[i]['entered'])]
    assert set(nodes)==set(ground.nodes)
    routes=read('gu_routes')
    checks=[['node','mot','command','raw','start','end','queue','target','cond','result','test','at_s','last','actual','first','notes']]
    for row in routes:
        i,goal,w,c=map(int,(row['source'],row['target'],row['condition'],row['command']))
        if i not in new and goal not in new and w&0x15==0 and int(row['raw'])!=4269:continue
        note=''
        if i==4179:note='low-level third finisher, isolated selector only'
        if i==4447 and float(row['start'])>30:note='303 cuts to 302 at F30'
        if i in (4172,4175) and int(row['raw'])==4178:note='F61-70 press consumed by earlier option'
        if c==11:note='guard must already have caught an incoming hit'
        checks.append([i,row['mot'],c,row['raw'],row['start'],row['end'],row['queue'],goal,w,row['result'],
                       row['test'],row['time'],row['lastFrame'],row['next'],row['nextFrame'],note])
    tally=Counter(q[9] for q in checks[1:])
    print('v0.4 nodes',len(new)-len(todo),'/',len(new),'absent',todo,'edges',dict(tally))
    print('Outstanding',[(r[0],r[7],r[4]) for r in checks[1:] if r[9]=='not observed' and r[0]!=4179])
    write(root/'phase3.csv',checks)
    tails=[x for x in read('gu_continuations') if int(x['source']) in new]
    print('Natural transitions',len(tails),'absent',[q['source'] for q in tails if q['result']!='live'])
    fresh={int(nodes[i]['MOT']) for i in new}-{int(nodes[i]['MOT']) for i in ground.base_nodes}
    sounds=[q for q in read('gu_keys') if int(q['MOT']) in fresh]
    n=len([q for q in sounds if q['result']=='logged' and float(q['correlation'] or 0)>=.12])
    waves=read('gu_mixed')
    good={int(q['request']) for q in waves if float(q['bestCorrelation'])>=.12}
    print('New MOT keys with matching mix',n,'/',len(sounds),'voices',len(good))
    incoming=read('gu_water')
    captures=read('steam_water')
    assert len(captures)==16 and all(int(q['WEL'])==10 and abs(float(q['cueF174'])-2)<.1 and not float(q['maxMuteki']) for q in captures)
    assert all(not float(q['maxInv']) for q in incoming)
    assert all((q['counter']=='1' and float(q['endF174'] or 0)>=2)==(q['waterCueF']=='2') for q in incoming)
    for q in incoming:
        if q['counter']=='1' and not q['waterCueF']:
            assert q['endF174']=='1.0' and q['nextClip']=='1445' and int(q['hpAfter'])<int(q['hpIncoming'])
    assert all(any(q['counter']==str(int(10<=t<=35)) and float(q['fIncoming'] or -1)==t for q in incoming) for t in (9,10,35,36))
    assert all(any(q['after174']=='1446' and int(q['buttonOnNext'] or '0')&button for q in incoming) for button in (4096,8192))
    actual={round(float(q['endF174']))+1 for q in incoming if q['after174']=='1446'}
    early=[q for q in incoming if q['after174']=='1310' and '@23.0' in q['priorAorXFrame']]
    late=[q for q in incoming if q['after174']=='1310' and '@75.0' in q['priorAorXFrame']]
    print('Follow-ups',dict(Counter(q['after174'] for q in incoming if q['counter']=='1' and q['packet']=='1')),'F24/F74',actual&{24,74},'F23/F75 refused',len(early),len(late))
    assert any(q['counter']=='1' and q['test']=='second' and int(q['hpAfter'])<int(q['hpIncoming']) for q in incoming)
    assert any(q['counter']=='1' and q['mainContact']=='0' for q in incoming)
    shells=read('gu_shells')
    refs={int(q['shell']):q for q in read('shells')}
    for q in shells:
        i=int(q['shell'])
        x=refs[i]
        assert int(q['primaryNode']) in ((4166,4169),(4172,4175),(4180,))[i]
        assert q['primaryID']!=q['secondaryID']
        assert (q['MV'],q['KO'],q['exhaust'],q['radius'])==(x['mv'],x['ko'],x['exhaust'],x['radius_cm'])
        if i==2:assert float(q['mainContactF'])>=49.9
    labels=defaultdict(set)
    for q in shells:
        if int(q['HPAfterWindow'])<int(q['monsterHPOnQueue']) and int(q['contact']):labels[q['test']].add(int(q['shell']))
    print('All three visible secondary HP losses',[k for k,v in labels.items() if len(v)==3])
    attempts={(q['test'],q['use']) for q in incoming}
    succeeded={(q['test'],q['use']) for q in incoming if q['counter']=='1'}
    print('Water uses',len(attempts),'packets',sum(bool(q['counter']) for q in incoming),
          'blocked',sum(q['counter']=='1' for q in incoming),'transitions',len(succeeded))
    if full:
        assert todo==[4179] and tally==Counter({'live':134,'cut at 30':2,'not observed':3})
        assert all(q['result']=='live' for q in tails)
        assert n==len(sounds)==28 and good==set(range(24))
        assert {24,74}<=actual and early and late
        assert all(labels[k]=={0,1,2} for k in ('mixed','waterend','delivery'))
        assert any(q['after174']=='1446' and q['test']=='counter' for q in incoming)
        assert {q['test'] for q in read('gu_disabled')}=={'vanilla'}
        samples=[(x[10],x[11]) for x in checks[1:] if x[9]=='live']
        assert len(samples)==len(set(samples)), 'one input was reused for two distinct branches'
        for q in checks[1:]:
            if q[9]!='live':continue
            f=float(q[12])+1.
            assert f>=int(q[4])-.2 and (not int(q[5]) or f<=int(q[5])+.2), q
        actions=read('gu_actions')
        yaw={int(y['yawIn'])-int(x['yawOut']) for x,y in zip(actions,actions[1:]) if
             x['test']==y['test']=='carry' and x['node']=='4226' and y['node']=='4227'}
        assert yaw=={-4551,4551},yaw
        legacy=[q['node'] for q in actions if q['test']=='legacy' and q['node']]
        assert {'4029','4306','4307','4146'}<=set(legacy) and not set(map(int,legacy))&new, legacy
        timing=[q['event'] for q in read('gu_events') if q['test']=='timing']
        for node,charge in [(4133,119000),(4166,120000),(4159,119000),(4172,120000),
                            (4133,118824),(4180,121000)]:
            assert any(x.startswith('node=%d '%node) and ' charge_milli=%d '%charge in x for x in timing)
        assert any('count100=12000 focus1000=1176' in x for x in timing)
        for q in shells:
            if q['test']!='delivery':continue
            ref=refs[int(q['shell'])]
            assert abs(float(q['firstF'])-float(q['mainContactF'])-float(ref['start']))<.2
            assert abs(float(q['lastF'])-float(q['firstF'])+1-float(ref['length']))<.2
        assert all(any(q['kind']=='2' and float(q['fIncoming'])==f and
                        int(q['hpIncoming'])-int(q['hpAfter'])==int(q['damage'])==21 for q in incoming)
                   for f in (9,36))
        print('Distinct in-window samples, carry turn, legacy selector, charge and collision timings passed')
        final=[q for q in read('gu_tigrex') if q['build']=='final']
        assert {int(q['case']) for q in final}==set(range(1,7))
        duo=[q for q in final if q['case']=='5']
        assert len(duo)==2 and {q['kind'] for q in duo}=={'2','31'}
        assert all(q['accepted']=='1' and q['cueCount']=='1' and q['cueFrame']=='2'
                 and q['heroHP']==q['HPAfter173'] and q['nextClip']=='1445'
                 and float(q['maxInv'])==0. for q in final if q['case']!='6')
        assert any(q['case']=='1' and q['kind']=='43' and q['damage']=='0' for q in final)
        assert any(q['case']=='6' and (q['nextGroup'],q['nextAct'])==('64','12') for q in final)
        assert any(q['test']=='retake' and q['counter']=='1' and q['nextClip']=='1445'
                   and int(q['hpAfter'])<int(q['hpIncoming']) for q in incoming)
        assert labels['retake']=={0,1,2}
        print('Tigrex roar and two successive attacks in 173, post-transfer damage and three follow-ups passed')
        split=[q for q in incoming if q['test']=='split']
        assert any(q['packet']=='2' and q['fIncoming']=='27.0' and q['hpIncoming']==q['hpAfter'] for q in split)
        for f in (1,2):
            assert any(q['fIncoming']=='27.0' and float(q['endF174'])==f and int(q['cueCount'])==f-1
                       and int(q['hpIncoming'])-int(q['hpAfter'])==23 for q in split)
        print('Two hits before transfer, interrupt on 174 F1/F2 and timing of success cue passed')
        print('Phase 3 focused checks passed')
if __name__=='__main__':
    p=Path(sys.argv[1]).resolve()
    if not (p.parent/'.mhgu-task').is_file() or p.name!='evidence':raise ValueError('use the task evidence directory')
    validate(p,'--full' in sys.argv)
