"""Per-node ARM VFX audit. Simulate clip clocks, not route reachability or GU rendering."""
import json
from pathlib import Path
source=Path(__file__).with_name('check.py').read_text()
exec(source.split('def before(')[0])
fsm=json.loads((run/'fsm.json').read_text())
def bits(x):
    return struct.unpack('<I',struct.pack('<f',x))[0]
def capture(u,pc,size,user):
    ident=u.reg_read(UC_ARM_REG_R1)
    assert 0<=ident<28
    pos=struct.unpack('<3f',u.mem_read(u.reg_read(UC_ARM_REG_R2),12))
    assert pos in (head,(0.,92.,0.)),(i,m,f,ident,pos)
    events.append(f'{f}/{ident}/'+('head' if pos==head else 'body'))
    req.append((f,ident))
    u.reg_write(UC_ARM_REG_R0,1)
    u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
u.hook_add(UC_HOOK_CODE,capture,begin=sym['fx_at'],end=sym['fx_at'])
put(sym['hfx']+8,1)
put(a+0x23a0,0x160000)
put(0x160030,a)
put(a+0x2749,1,'B')
rows=[]
checks=0
for key,mot,k,*args in all_rows:
    if k!='end':continue
    i=int(key);m=int(mot)
    var('node',i);var('next',0);var('turn',0)
    var('strength',int(i in BRAVE_NODES or 4139<=i<=4157 or i==4481),'B')
    var('page',int(i in (2987,2988,2992)),'B')
    var('courage',int(i in BRAVE_NODES),'B')
    p=sym['moves']+772*read(sym['index_of']+2*i,'H')
    length=read(sym['lengths']+4*read(p))
    assert read(sym['motid']+2*read(p),'H')==m,(i,m)
    req=[];windows=[];active=[];events=[]
    for j in range(6):
        t,n,power=struct.unpack('<III',u.mem_read(p+36+56*j,12))
        if power:active.append((t,n,power))
    put(sym['hfx']+16,-1.,'f');put(sym['hfx']+20,0);put(sym['hfx']+28,0)
    for f in range(65 if i==4081 else length):
        if i==4081 and f==33:var('turn',1)
        clock=f-32 if i==4081 and f>=33 else f
        # Sweep through four orthogonal head poses and a translated grip.
        x,z=((1,0),(0,1),(-1,0),(0,-1))[(f+i)%4]
        head=(128*x+7.,48.,128*z-12.)
        u.mem_write(0x1600d0,struct.pack('<7f',x,0,z,0,7,48,-12))
        call('fx_frame',a,bits(clock),bits(1))
        if active:call('hit',a,p,bits(clock))
        if m>=1000 or 161<=m<=194:
            call('thread_window',m,bits(clock))
            family=u.reg_read(UC_ARM_REG_R0)
            if family:
                if not windows or windows[-1][1]!=f-1:windows.append([f,f,family])
                else:windows[-1][1]=f
    for t,n,power in active:
        if not any(g==t and 21<=v<=26 and f'{g}/{v}/head' in events for g,v in req):
            raise AssertionError((i,m,t,n,power,length,req))
        checks+=1
    assert len(req)==len(set(req)),(i,m,req)
    if m==193:assert (active[1][0],16) in req
    if m==174:assert (2,13) in req
    if m in (196,197):assert (4,5 if m==196 else 9) in req
    if m in (619,1250,1251):assert (32,5 if get('page','B') else 19) in req
    tag=';'.join(f'{x}-{y}/{z}' for x,y,z in windows)
    if i in (1161,1162,1210,1211,1212,1213,1110,1111,1166,1167,1174,1175):tag='pulling && age < release'
    rows.append([i,m,fsm[key][0],length,' '.join(f'{t}-{t+n-1}' for t,n,_ in active),
                 ' '.join(events),tag])
with (run/'fx.csv').open('w',encoding='utf-8-sig',newline='') as out:
    w=csv.writer(out);w.writerow(['node','MOT','action','frames','attack','frame/id/mount','silk']);w.writerows(rows)
print(len(rows),'nodes',len({x[1] for x in rows}),'MOT',checks,'attack windows',sum(bool(x[5]) for x in rows),'lit nodes')

# Run the actual renderer against two different GU origin samples.
manager,child,resource,gen,particle,wrist=range(0x170000,0x176000,0x1000)
line=sym['thread_fx']
var('active',5);var('group',16);var('action',7);var('node',4229)
put(a+0x4b4,0x505,'H')
put(0x18509e8,manager);put(0x188a0d4,manager)
put(line,a);put(line+4,manager);put(line+12,child);put(line+16,4);put(line+20,0)
put(line+40,1,'B')
put(sym['hfx']+12,resource)
put(child,0x17317dc);put(child+0xf4,resource)
put(gen+8,child);put(gen+0xb0,particle);put(gen+0xd4,0x100,'H')
put(particle+125,13,'B')
put(0x1300d0,0xc3000);var('hm_draw',0xc4000)
draws=[]
def render_stub(u,pc,size,user):
    if pc==0xc3000:
        assert u.reg_read(UC_ARM_REG_R1)==(12 if step%3 else 8)
        u.reg_write(UC_ARM_REG_R0,wrist)
    else:draws.append(pc)
    u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
for addr in (0xc3000,0xc4000):u.hook_add(UC_HOOK_CODE,render_stub,begin=addr,end=addr)
for j in range(3):
    put(line+24+4*j,[330.,420.,186.][j],'f')
    for sample in range(2):put(particle+32+16*sample+4*j,200*sample-40*j,'f')
for step in range(12):
    put(line+16,(1,2,3)[step%3])
    for j in range(3):put(wrist+48+4*j,step*10+j,'f')
    call('draw_hm_thread',gen)
    assert len(draws)==step+1
    for sample in range(2):
        for vertex,target in ((0,wrist+48),(12,line+24)):
            for j in range(3):
                point=read(particle+256+16*(sample*13+vertex)+4*j,'f')+read(particle+32+16*sample+4*j,'f')
                assert abs(point-read(target+4*j,'f'))<.001
for addr,fmt,val in [(a+0x1054,'B',1),(a+0x4b4,'H',0),(gen+0xd4,'H',0),(particle+125,'B',9),(0x18509e8,'I',0)]:
    prev=read(addr,fmt);put(addr,val,fmt);call('draw_hm_thread',gen);put(addr,prev,fmt)
    assert len(draws)==12
put(child+0xf4,resource+8);call('draw_hm_thread',gen);assert len(draws)==13
print('ARM silk: 12 wrist poses x 2 samples, 5 invalidation guards and native forwarding OK')
