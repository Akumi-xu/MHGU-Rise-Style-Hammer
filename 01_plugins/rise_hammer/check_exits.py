"""Sample attack exits in compiled ARM. Native contacts/terrain are not emulated."""
from pathlib import Path
import json
exec(Path(__file__).with_name('check.py').read_text().split('\nrun_edges()')[0])
bank=0x190000
var('bank',bank)
count=int(re.search(r'BANK_COUNT=(\d+)',(run/'clips.h').read_text())[1])
put(bank+6,count,'H')
for j in range(256,count):put(bank+8+j*4,0x200000+64*j)
fsm=json.loads((run/'fsm.json').read_text())
attacks={int(x[0]) for x in all_rows if x[2]=='hit'}
mot={int(x[0]):int(x[1]) for x in all_rows if x[2]=='end'}
rows=[]
def start(i,when=0):
    put(a+0x2505,0,'B')
    var('connected',0,'B')
    enter(i,when=when)
def record(i,way,t,expected):
    actual=current()
    assert actual==expected,(i,way,t,expected,actual)
    assert read(a+0x500,'f')==1,(i,way,read(a+0x500,'f'))
    rows.append([i,mot[i],fsm[str(i)][0],way,t,actual,read(a+0xfec,'H'),'ARM'])
for i in sorted(attacks|{i for i,x in mot.items() if x==131}|{4054,4043,4046,4051,4226,234,235,239}):
    edges=[list(map(int,row[3:])) for row in all_rows if int(row[0])==i and row[2]=='edge']
    last=int(float(end[i][2])) or read(sym['lengths']+4*int(end[i][7]))-1
    if not any(q[1]==24 for q in edges) and i not in (234,235,239):
        rows.append([i,mot[i],fsm[str(i)][0],'motion / landing',last,end[i][0],'-','table'])
        continue
    for yaw,dest in [(0,1931),(16384,1935),(32768,1935),(49152,1934)]:
        start(i)
        if i in (234,235,239):frame(49 if i==239 else 34)
        stick(True,yaw);frame(last)
        record(i,'walk '+str(yaw),last,dest)
        assert read(a+0x2506,'H')==2
        assert abs((read(a+0xfec,'H')+32768)%65536-32768)<=2731
    for target,cmd,t,stop,pre,entry,blend,raw,angle,when in edges:
        if cmd not in (24,174):continue
        if cmd==24:
            for yaw,dest in [(0,236),(16384,234),(32768,239),(49152,235)]:
                start(i,when);stick(True,yaw)
                frame(t-5,B);assert current()==i,(i,t,current())
                frame(t);record(i,'roll '+str(yaw),t,dest if raw!=236 else 236)
        else:
            for offset in (0,1):
                start(i,when);stick(True,16384);frame(t+offset,R,R)
                if current()==target:break
            record(i,'charge',t+offset,target)
for i,t in [(234,34),(235,34),(239,49)]:
    for sign in (-1,1):
        start(i);stick(True,sign*16384);frame(t)
        assert read(a+0xfec,'H')==sign*2731%65536
        frame(t+1)
        assert read(a+0xfec,'H')==sign*5461%65536
        frame(t+2)
        assert read(a+0xfec,'H')==sign*5461%65536
start(4082);stick(True);frame(134,B);frame(145)
assert current()==4082
with (run/'exits.csv').open('w',encoding='utf-8-sig',newline='') as out:
    w=csv.writer(out);w.writerow(['node','MOT','action','route','frame','dest','yaw','method']);w.writerows(rows)
print(len(attacks),'attacks',len(set(x[0] for x in rows)),'nodes',sum(x[-1]=='ARM' for x in rows),'ARM exits')
