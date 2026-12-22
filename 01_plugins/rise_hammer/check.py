"""Execute compiled ground transitions in Unicorn. GU animation, pad and contacts are stubs."""
from pathlib import Path
import csv,struct,sys
from elftools.elf.elffile import ELFFile
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM,UC_HOOK_CODE
from unicorn.arm_const import *
run=Path(sys.argv[1])
import re
STOP=int(re.search(r'HM_STOP=(\d+)',(run/'sound.h').read_text())[1])
def check_handling_audio():
    def rows(name):
        with (run/name).open(encoding='utf-8-sig') as stream:
            return list(csv.reader(stream))[1:]
    voices=rows('voices.csv')
    keys=rows('keys.csv')
    routes=re.findall(r'^\{(\d+),(\d+),(\d+),(\d+)\}',(run/'sound.h').read_text(),re.M)
    assert len(keys)==len(routes) and STOP==len(voices)
    for key,route in zip(keys,routes):
        mid,f,wel=map(int,key[:3])
        m,t,j,n=map(int,route)
        assert (m,t)==(mid,f)
        if wel==4:
            assert j==STOP
            continue
        assert n and j+n<=STOP and all(int(z[1])==wel for z in voices[j:j+n])
        if 35<=j:
            assert m in (2,10,11,12,13,141,142,157,158,159,160,300,303,314,323,615,616,617,618)
    for new,(old,db) in enumerate(((5,2),(8,2),(9,2),(10,1),(11,1),(12,2),(13,1)),35):
        assert voices[new][1:7]==voices[old][1:7]
        assert abs(float(voices[new][7])-float(voices[old][7])-db)<.01
    assert [float(v[8]) for v in voices[17:21]]==[-27,-20,-20,-19]
    print('Hammer audio: charge levels, handling-only gains and',len(keys),'timed keys')
check_handling_audio()
u=Uc(UC_ARCH_ARM,UC_MODE_ARM)
u.mem_map(0,0x2400000)
u.reg_write(UC_ARM_REG_FPEXC,0x40000000)
def put(p,n,t='I'):u.mem_write(p,struct.pack('<'+t,n))
def read(p,t='I'):return struct.unpack('<'+t,u.mem_read(p,struct.calcsize(t)))[0]
with (run/'hammer.elf').open('rb') as f:
    elf=ELFFile(f)
    for seg in elf.iter_segments():
        if seg['p_type']=='PT_LOAD':u.mem_write(seg['p_vaddr'],seg.data())
    sym={s.name:s['st_value'] for s in elf.get_section_by_name('.symtab').iter_symbols()}
    linkage={elf.get_section_by_name('.dynsym').get_symbol(r['r_info_sym']).name:r['r_offset'] for r in elf.get_section_by_name('.rel.plt').iter_relocations()}
    assert sym['menu_bss_end']<=0xc0000,'move simulation stubs beyond plugin BSS'
    for at in linkage.values():put(at,0xc0000)
a=0x100000
pad=0x120000
put(0x2126888,pad)
put(a,0x130000)
put(0x1300c4,0xc1000)
put(a+0x2506,16,'H')
put(a+0x250a,7,'H')
put(a+0x13e0,600.,'f')
put(a+0x1c,1.,'f')
put(sym['owner'],a)
# Motion binding, equipment, contact and charge-drain services are the only
# simulated parts. Decisions, windows and the per-hit writes run ARM code.
table=list(csv.reader((run/'ground.csv').open()))
end={int(i):args for i,mid,k,*args in table if k=='end'}
import ground,re
all_rows=table
table=[row for row in table if int(row[0]) in ground.ground_nodes]
def slot(i):return int(end[i][8])
def var(k,n,t='I'):put(sym[k],n,t)
def get(k,t='I'):return read(sym[k],t)
training_skill=0
def stub(u,pc,size,d):
    def reg(i):return u.reg_read(UC_ARM_REG_R0+i)
    result=0
    if pc==0x27f678:put(a+0x14a0,aim,'H')
    if pc==0xc1000:
        put(a+0x4b4,1280+reg(2)-5000,'H')
        put(a+0x500,u.reg_read(UC_ARM_REG_S1))
    if pc==0x11765e0:
        put(a+0x2508,read(a+0x2506,'H'),'H')
        put(a+0x250c,read(a+0x250a,'H'),'H')
        put(a+0x2506,reg(1),'H')
        put(a+0x250a,reg(2),'H')
    if pc==0x2cbfcc and get('rollId'):
        var('binding_roll',0,'B')
        put(a+0x4b4,1280+slot(get('rollId')),'H')
        put(a+0x2b40,12.,'f')
        put(a+0x500,1,'f')
    if pc==0x2864c4:result=int(reg(1)==training_skill)
    if pc==0x2a5ce4:
        put(a+0x13e0,max(0,read(a+0x13e0,'f')-1),'f')
    if pc==0x2b7240:
        record=a+reg(1)*0xb8
        put(record+0x3054,read(record+0x3054,'H')+1,'H')
        put(record+0x30d4,0,'B')
        for k in (0x30b4,0x30b8):put(record+k,1.,'f')
    u.reg_write(UC_ARM_REG_R0,result)
    u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
for addr in (0xc0000,0xc1000,0x11765e0,0x1176570,0x2b7240,0x2b8178,0x27f678,0x2864c4,0x2a5ce4,0x2cbfcc,0x2a25a8,0x2a2560,0x2e5810):
    u.hook_add(UC_HOOK_CODE,stub,begin=addr,end=addr)
def call(fn,*args):
    u.reg_write(UC_ARM_REG_SP,0xf0000)
    u.reg_write(UC_ARM_REG_LR,0xc2000)
    for i in range(4):u.reg_write(UC_ARM_REG_R0+i,args[i] if i<len(args) else 0)
    u.reg_write(UC_ARM_REG_S0,0)
    u.emu_start(sym[fn],0xc2000,count=15000)
    assert u.reg_read(UC_ARM_REG_PC)==0xc2000,fn
R,X,A,B,Y=512,4096,8192,16384,32768
def frame(t,press=0,hold=0):
    put(a+0x500,max(0,t-1),'f')
    put(pad+0x1d0,hold)
    put(pad+0x1e0,press)
    fn={1:'evade',2:'walk'}.get(read(a+0x2506,'H'),'tick')
    call(fn,a,0,0,0)
def stick(on,angle=0):
    global aim
    aim=angle&65535
    put(a+0x1410,127 if on else 0,'H')
    put(a+0x14a0,angle&65535,'H')
BRAVE_NODES={4133,4134,4136,4159,4160,4161,4162,4166,4167,4169,4172,4173,4174,4175,4179,4180,4269,4304,4305,4309,4310,4447,4448,4449,4478,4480}
def enter(i,mode=None,when=0):
    walk=i in [843,1928,1931,1934,1935,1936]
    put(a+0x2506,2 if walk else 1 if i<4000 or i==4269 else 16,'H')
    put(a+0x250a,0 if walk else 6 if i<4000 or i==4269 else 7,'H')
    put(a+0x2749,1,'B')
    put(a+0x13e0,600.,'f')
    put(a+0x2b40,12. if i in [234,235,236,239,4269] else 0.,'f')
    put(a+0xfec,0,'H')
    stick(i in (843,4093,4290,4300,4308,4483,4305,4448,4480))
    if mode is None:mode=int(4139<=i<=4157 or i in (4307,4308,4481,4483))
    changed=i in BRAVE_NODES or bool(when&1)
    var('strength',int(mode or changed),'B')
    var('courage',int(changed or bool(when&16) or i==4303),'B')
    var('water',int(bool(when&4) or 4225<=i<=4228),'B')
    var('turn',0)
    var('spinInput',0,'B')
    var('active',0)
    var('next',0)
    put(a+0x30d4,0,'B')
    var('rollId',i if i in [234,235,236,239,4269] else 0)
    if get('rollId'):put(a+0x4b4,1280+slot(i),'H')
    call('init_charge',a)
    call('play',a,i,0,10)
    var('rollId',0)
    assert current()==i,(i,current())
def current():return get('node') if get('active') else 0
def before(i,to,cmd,t,raw):
    hold=R if cmd in (174,5) or i in (4092,4093,4094,4100,4286,4290,4291,4293,4294,4299,4300,4307,4308,4481,4483,4304,4305,4309,4310,4447,4448,4449,4478,4480) else 0
    if cmd==10:stick(raw not in (4,49),32768 if raw==15 else 0)
    if cmd==9:
        hold=0
        if i in (4299,4300):
            var('level',2)
            to=(4084 if i==4300 else 4079) if raw==4301 else (4080 if i==4300 else 4078)
        elif get('courage','B'):to=4136 if read(a+0x1410,'H') else 4133
        elif get('strength','B'):to=4154 if read(a+0x1410,'H') else 4151
        else:to=4063 if read(a+0x1410,'H') else 4060
    if to==99:to=4298 if get('strength','B') else 4306
    if to==1:to=4269 if raw==4269 else 236
    if to==4:to=0
    return to,{1:A,2:X,5:A,8:0,9:0,10:0,11:0,23:Y,24:B,174:R}[cmd],hold
def run_edges():
    count={}
    for i,mid,k,*v in table:
        i=int(i)
        enter(i,when=int(v[-1]) if k=='edge' else 0)
        if k=='edge':
            to,cmd,t,stop,pre,start,blend,raw,angle,when=map(int,v)
            if i in (4092,4447) and t>=float(end[i][2]):
                # Authored, but the F30 cut to 302 precedes both windows per route.
                stick(True)
                frame(30,0,R)
                assert current()==(4093 if i==4092 else 4448) and read(a+0x500,'f')==17
                count['later_than_cut']=count.get('later_than_cut',0)+1
                continue
            if (i,to) in ((4146,4059),(4090,4059),(4157,4059),(4179,4059),(4180,4059),(4227,4059)) or (cmd==9 and raw==298):t+=1
            if cmd==11:var('countered',1,'B')
            to,key,hold=before(i,to,cmd,t,raw)
            if cmd==8:
                frame(t-3)
                frame(t-1)
                assert current()==i
                frame(t)
                assert current()==i
                put(a+0x30d4,1,'B')
                put(a+0x30cc,200)
                put(a+0x30d0,300)
            frame(t,key,hold)
            assert current()==to,(i,cmd,t,raw,current(),to)
            if not to:assert read(a+0x250a,'H')==(3 if raw==246 else 2)
            elif to==1928:assert read(a+0x500,'f')==6
            elif cmd!=9:assert read(a+0x500,'f')==start+1,(i,to,start)
        elif k=='hit':
            j,t,length,mv,ko,exhaust,stop,ele,status,part,kind,attr,shape,work=map(int,v[:-1])
            if i==4081 and t>=32:var('turn',1);t-=32
            frame(t)
            assert (read(a+0x3058,'H'),read(a+0x3076,'B'),read(a+0x3079,'B'))==(mv,ko,exhaust),(i,j,t)
            assert read(a+0x30a8)==shape,(i,j,shape)
            assert read(a+0x3080,'f')==length+1,(i,j,t,length)
            assert read(a+0x308c,'B')==(stop if stop>1 else 0)
            assert abs(read(a+0x30b4,'f')*100-status)<.01
            assert abs(read(a+0x30b8,'f')*100-part)<.01
        else:
            assert abs(float(v[5])-read(a+0x2b40,'f'))<.001,(i,v)
        count[k]=count.get(k,0)+1
    print('ARM action coverage',count)
run_edges()

# Check the first pre-input frame, with separated ownership of early X on
# the spin and the overlap between F60 and the F82 reservation.
early=0
for i,mid,k,*v in table:
    if k!='edge':continue
    i=int(i)
    to,cmd,t,stop,pre,start,blend,raw,angle,when=map(int,v)
    if not pre or t==0 or cmd not in (1,2,23,24,5):continue
    enter(i,when=when)
    to,key,hold=before(i,to,cmd,t,raw)
    frame(max(0,t-pre),key,hold)
    if i==4080 and t==82:
        assert current()==4085
        enter(i)
        frame(t-pre+1,key,hold)
    if raw==4178 and current()==4225:
        # The preceding F60..70 Water Strike gate consumes this same A
        # during the nominal F61..70 pre-window of the later option.
        assert t==71 and pre==10
        continue
    assert current()==i,(i,current(),cmd)
    frame(t,0,hold)
    assert current()==to,(i,current(),to)
    early+=1
print('Buffered windows',early)
for i in [4042,4045,4050]:
    enter(i)
    for t in range(98):frame(t)
    assert current()==i
print('All three Big Bang misses refused the hit-only branch')
def held_for(frames,mode,skill):
    global training_skill
    training_skill=skill
    enter(4286,mode)
    for j in range(frames-1):frame(j,0,R)
    frame(frames-1)
    return current()
for mode,targets in enumerate(((4060,4070,4078),(4151,4139,4146))):
    for k,j in [(69,0),(70,1),(119,1),(120,2)]:
        assert held_for(k,mode,0)==targets[j],(k,mode,current())
    for skill in (0x98,0x10a,0x11c,0x125):
        for k,j in [(59,0),(60,1),(101,1),(102,2)]:
            assert held_for(k,mode,skill)==targets[j],(k,mode,skill,current())
training_skill=0
print('Focus and ordinary boundaries, both modes')
for f in (0,6,13,24,35):
    enter(4059)
    frame(f)
    assert current()==4059 and get('charge','f')==0.
    frame(36)
    assert current()==4286 and get('charge','f')==0.
    frame(0)
    assert current()==4060
enter(4306)
frame(45,0,R)
assert not get('strength','B') and get('charge','f')==0 and not read(a+0x2b40,'f')
frame(46,0,R)
assert current()==4307 and get('strength','B')
enter(4298,1)
assert abs(read(a+0x2b40,'f')-7.9)<.01 and get('strength','B')
frame(46)
assert current()==4299 and get('level')==2 and get('charge','f')==120. and not get('strength','B')
enter(4286,1)
put(a+0x13e0,1.,'f')
frame(1,0,R)
assert current()==4151 and not read(a+0x13e0,'f')
for f in (55,97,98,125,126,150):
    for on in (30,65,105,135):
        if on>f:continue
        enter(4475)
        frame(on,R,R)
        frame(f,A,R)
        expected=2 if f>=126 and on<58 else 1 if f>=98 and on<98 else 0
        assert current()==4481 and get('level')==expected,(on,f,current(),get('level'))
        assert get('charge','f')==(0,70,120)[expected]
        assert abs(read(a+0x2b40,'f')-7.9)<.01
        frame(70)
        assert current()==(4151,4139,4146)[expected]
enter(4475)
frame(40,R,R)
frame(110)
frame(120,R,R)
frame(128,A,R)
assert get('level')==0
print('Charge start, exhaustion, both swaps and spinning charge carry')
for delta,expected in ((0,236),(8192,234),(-8192,235),(24576,239),(-24576,239)):
    enter(4146)
    stick(True,delta)
    frame(150,B)
    stick(False)
    frame(160)
    assert current()==expected,(delta,current())
    assert abs(read(a+0x2b40,'f')-7.9)<.01
for delta,expected in ((0,4093),(32768,4092)):
    enter(236)
    stick(True,delta)
    frame(35,R,R)
    assert current()==expected,(delta,current())
for source,t,key,expected in ((4029,56,X,4551),(4038,66,X,4551),(4043,30,A,1820),(4475,51,A,10923)):
    enter(source)
    stick(True,17000)
    frame(t,key,R if source==4475 else 0)
    assert 0<read(a+0xfec,'H')<=2731
    stick(False)
    for k in range(2,5):frame(k,R if source==4475 else 0,R if source==4475 else 0)
    assert read(a+0xfec,'H')==expected,(source,read(a+0xfec,'H'))
print('Buffered directions, front-roll charge and transition angle limits')

# A held direction may switch F35 to MOT14/15. An X/A tap on either
# side of that boundary must still reach the F44 forward roll branch.
for angle,exit_id in ((0,340),(32768,338)):
    for key,when,target in ((X,0,4027),(A,0,4029),(A,4,4225)):
        for tap in (33,34,35,36,39,43,44):
            enter(236,when=when)
            stick(True,angle)
            for t in range(33,45):
                frame(t if current()==236 else t-34,key if t==tap else 0)
                if t<44:assert current() in (236,exit_id),(angle,tap,t,current())
            assert current()==(exit_id if tap==33 else target),(angle,key,tap,current())
enter(4290)
stick(True,32768)
frame(3,0,R)
assert current()==4294
for t in range(2,13):frame(t,0,R)
assert read(a+0xfec,'H')==32768
stick(True,16384)
assert current()==4294
for t in range(13,20):frame(t,0,R)
assert current()==4290 and read(a+0xfec,'H')==16384
enter(4294)
stick(False)
frame(2,0,R)
assert current()==4291
for src in (4290,4291):
    enter(src)
    stick(src==4291)
    frame(2,A,R)
    assert current()==4306,(src,current())
enter(4293)
stick(False)
frame(2,0,R)
assert current()==4291
for src in (4293,4290,4294,4092,4093,4094,4447,4448,4449,4300,4305,4308):
    enter(src)
    stick(True,16384)
    frame(2,0,R)
    for t in range(3,8):frame(t,0,R)
    assert read(a+0xfec,'H')==16384,(src,current())
for src in (4286,4293,4290,4291,4294):
    enter(src)
    stick(True,16384)
    frame(2,B,R)
    assert current()==236 and read(a+0xfec,'H')==16384,(src,current())
    assert abs(read(a+0x2b40,'f')-7.9)<.01
print('Charge steering, brake, roll direction, invulnerability and F34..44 X/A continuity')

for src,offset in ((236,0),(340,34),(338,34)):
    for tap,stamina,ok in ((39,600,False),(40,600,True),(49,149,False)):
        enter(src)
        put(a+0x13e0,float(stamina),'f')
        stick(src!=236)
        frame(tap-offset,B)
        frame(50-offset)
        assert (current()==236 and read(a+0x500,'f')==1)==ok,(src,tap,current())
enter(4027)
frame(65,B)
frame(74)
assert current()==4027
frame(75)
assert current()==236
enter(4027)
frame(82,0,R)
assert current()==4027
frame(90,0,R)
assert current()==4289
for src,cut in ((234,44),(235,44),(239,83)):
    enter(src)
    frame(cut-10,B)
    frame(cut-1)
    assert current()==src
    frame(cut)
    assert current()==236,(src,current())
print('Repeat roll F40..50, low stamina, overhead B F65/75 and charge F90')
enter(4080)
frame(94,X)
frame(96)
assert current()==4081
frame(16)
assert current()==4088
enter(4080)
frame(96)
frame(16)
frame(17,X)
assert current()==4081
frame(32)
assert current()==4081 and get('turn')==1
frame(15)
assert current()==4081
frame(16)
assert current()==4090
enter(4080)
frame(96)
for _ in range(2):
    frame(16)
    frame(32)
assert current()==4082
frame(16,X)
assert current()==4090
print('Spin motion crossing and late reservation')


for branch in (0,1,2,3):
    enter(4080)
    frame(87)
    assert read(a+0x3025,'B') and get('carry_hit','B')
    for i in range(3):
        put(a+0x3050,0x4100)
        token=read(a+0x3054,'H')
        frame(96 if not i else 32)
        assert current()==(4082 if i==2 else 4081)
        assert read(a+0x3025,'B')==1 and read(a+0x3054,'H')==token
        assert read(a+0x3050)==0x4000
        if i==branch:
            frame(16,X)
            assert current()==(4088 if not i else 4090)
            assert not read(a+0x3025,'B') and not get('own_hit','B')
            break
        frame(25)
        assert read(a+0x3054,'H')==token+1
        assert bool(get('carry_hit','B'))==(i==1)
print('Spin carry across all three cuts, no repeat target, X deletes outstanding hit')

# Test both shoulder bindings at idle, on a swing, and through a roll.
for flag,key in ((0,R),(1,0x800)):
    put(0x1897f78,0x155000)
    put(0x155000+0x446e,flag,'B')
    enter(4027)
    frame(90,0,key)
    assert current()==4289
    enter(236)
    frame(35,0,key)
    assert current()==4094
    var('active',0)
    put(a+0x2506,1,'H')
    put(a+0x250a,0,'H')
    put(a+0x4b4,1310,'H')
    frame(15,0,key)
    assert current()==4059
    frame(12,A,key)
    assert current()==4306
put(0x1897f78,0)
print('Shoulder swap at idle, swing and roll')
# Actual playback requests. The sound service receives the same positional
# request IDs as the live Forge build, but does not run a mixer in this test.
sounds=[]
def audio_stub(u,pc,size,d):
    sounds.append(u.reg_read(UC_ARM_REG_R3))
    u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
u.hook_add(UC_HOOK_CODE,audio_stub,begin=0x4ee980,end=0x4ee980)
put(0x1896f5c,0x140000)
put(sym['snd']+4,0x150000)
def cues():return [q for q in sounds if 18<=q<=22]
def last(i):return read(sym['lengths']+4*int(end[i][7]))-1
for mode in (0,1):
    for src in [4041,4044,4047,4049,4052,4059,4075,4091,4094,4100,4288,4289,4093]:
        enter(src,mode)
        sounds.clear()
        frame(last(src),0,R)
        assert current()==(4290 if src==4093 else 4286) and cues()==[18],(src,cues())
    enter(4093,mode)
    sounds.clear()
    stick(False)
    frame(15,0,R)
    assert current()==4291 and cues()==[18]
    frame(18,0,R)
    frame(18,0,R)
    frame(last(4291),0,R)
    assert current()==4286 and sounds.count(17)==2 and sounds.count(STOP)==1 and cues()==[18],sounds
    stick(True)
    frame(1,0,R)
    assert current()==4293 and sounds.count(STOP)==2
    frame(last(4293),0,R)
    assert current()==4290
    stick(False)
    frame(1,0,R)
    frame(last(4291),0,R)
    assert current()==4286 and cues()==[18]
    enter(4059,mode)
    sounds.clear()
    frame(36,0,R)
    for i in range(1,120):frame(i,0,R)
    frame(120)
    assert cues()==[18,19,20,22] and sounds.count(17)==sounds.count(STOP)==1,sounds
for src,expected in ((4306,[18]),(4298,[20])):
    enter(src,src==4298)
    sounds.clear()
    frame(46,0,R)
    next_id=current()
    frame(last(next_id),0,R)
    assert current()==4286 and cues()==expected,(src,cues())
enter(4475)
sounds.clear()
frame(37,R,R)
frame(58,0,R)
frame(98,0,R)
frame(121,A,R)
assert current()==4481 and get('charge','f')==70
frame(last(4481),0,R)
assert current()==4286 and cues()==[18,19,19]
for j in range(1,51):frame(j,0,R)
assert get('charge','f')==120 and get('level')==1,(get('charge','f'),cues())
frame(51)
assert current()==4146 and cues()==[18,19,19,20,22]
for alt,early,expected in ((0,False,4080),(1,False,4475),(0,True,4084),(1,True,4475)):
    enter(4299 if early else 4286,0)
    var('level',2)
    var('alt_spin',alt,'B')
    stick(True)
    sounds.clear()
    frame(2,X)
    assert current()==expected and cues()==([22] if expected==4080 else []),(alt,early,current(),cues())
var('alt_spin',0,'B')
print('Charge cues, movement loop stops, exact 70 carry and both spin settings')
# Execute the real Courage branches, including strict thresholds and
# motion cut timing. No target nodes are injected after the first input.
def as_courage(i=4286):
    enter(i,1)
    var('courage',1,'B')
    var('water',1,'B')
enter(4059)
var('courage',1,'B')
frame(20,A,R)
assert current()==4303 and not get('strength','B')
frame(last(4303),0,R)
assert current()==4304 and get('strength','B') and not read(a+0x2b40,'f')
for skill,threshold in [(0,120),(0x98,102)]:
    training_skill=skill
    for moving in (False,True):
        for full in (False,True):
            as_courage()
            sounds.clear()
            n=threshold-1+full
            for j in range(1,n):frame(j,0,R)
            stick(moving)
            frame(n)
            assert current()==((4166,4169) if full else (4133,4136))[moving],(skill,moving,full,current())
            assert cues()==[22 if full else 21],cues()
            stick(False)
            frame(49,0,R)
            assert current() in (4133,4136,4166,4169)
            frame(50,0,R)
            assert current()==4309 and get('chain')==1 and get('charge','f')==60 and not get('level')
            for j in range(2,55):frame(j,0,R)
            assert current()==4286 and abs(get('charge','f')-(113 if not skill else 120))<.01,(skill,get('charge','f'))
            for j in range(1,7 if full else 1):frame(j,0,R)
            stick(moving)
            frame(7 if full else 1)
            assert current()==((4172,4175) if full or skill else (4159,4162))[moving],(skill,moving,full,current())
            stick(False)
            frame(50,0,R)
            assert current()==4310 and get('chain')==2 and get('charge','f')==120 and not get('level')
            frame(2)
            assert current()==4310 and get('level')==2
            frame(60)
            assert current()==4286 and get('chain')==2
            frame(1)
            assert current()==4180 and not get('chain')
training_skill=0
for src,t,expected in ((4038,58,4309),(4040,72,4310),(4040,93,4310),(4066,70,4309),(4226,30,4309),(4227,72,4310),(4227,93,4310)):
    as_courage(src)
    frame(t,0,R)
    assert current()==expected and get('charge','f')==(60 if expected==4309 else 120)
for src,t in ((4166,61),(4172,101)):
    enter(src)
    frame(t,0,R)
    assert current()==src
    frame(last(src))
    assert current()==0 and not get('chain')
for t,expected in ((55,0),(97,0),(98,1),(125,1),(126,2),(150,2)):
    for on in (30,65,105,135):
        if on>t:continue
        enter(4475)
        var('courage',1,'B')
        frame(on,R,R)
        frame(t,A,R)
        pos=expected if on<58 else (1 if on<98 and expected else 0)
        assert current()==4478 and get('level')==2 and get('chain')==pos,(on,t,current(),get('chain'))
        assert abs(read(a+0x2b40,'f')-7.9)<.01
        frame(73)
        assert current()==4478
        frame(74)
        assert current()==(4166,4172,4180)[pos],(on,t,current())
# The data contains a low-level third finisher. A normal 148
# starter already reaches max at F2. Exercise the selector in isolation
# without treating the forced input state as a reachable play route.
as_courage()
var('chain',2)
frame(1)
assert current()==4179 and not get('chain')
for keep in (0,1,2):
    enter(4309)
    sounds.clear()
    for j in range(2,38):frame(j,0,R)
    frame(38,B,R)
    assert current()==4269 and get('chain')==1 and abs(get('charge','f')-97)<.001
    assert abs(read(a+0x2b40,'f')-7.9)<.01
    frame(34)
    assert current()==4269
    frame(35,0,R if keep else 0)
    if keep:
        assert current()==4449 and abs(get('charge','f')-97)<.001
        if keep==1:frame(15)
        else:
            frame(last(4449),0,R)
            assert current()==4286 and abs(get('charge','f')-97)<.001
            for j in range(1,24):frame(j,0,R)
            assert get('level')==2
            frame(24)
    assert current()==(4172 if keep==2 else 4159) and 18 not in cues(),(keep,current(),cues())
enter(4309)
frame(54,0,R)
frame(2,B,R)
assert current()==236 and not get('chain') and not get('level') and not get('charge','f')
print('Courage: early/full, movement, Focus, extra starters, timeout, spin and retained vs ordinary evade')
# Stub the downstream function only. Check packet consumption independently
# from the 28..35 animation transfer and from the 24..74 follow-up.
var('native_damage',0xc0000)
put(a+0x13d6,120,'H')
def damage(t,kind=2,magnitude=21,actor=a):
    put(actor+0x500,t,'f')
    put(actor+0x31e0,1,'B')
    put(actor+0x3216,kind,'B')
    put(actor+0x321c,magnitude,'h')
    call('water_damage',actor,0,0,0)
    return not read(actor+0x31e0,'B')
for t,expect in ((0,False),(9.99,False),(10,True),(20,True),(27,True),(28,True),(34,True),(35,True),(35.9,True),(36,False),(45,False)):
    enter(4225)
    sounds.clear()
    assert damage(t)==expect,(t,get('countered','B'))
    assert bool(get('countered','B'))==expect and not read(a+0x2b40,'f')
    if expect:
        # The same packet cannot re-enter after clearing the pending byte.
        call('water_damage',a,0,0,0)
        assert not read(a+0x31e0,'B')
        if t<27:
            assert damage(t+1,31,19),t
            assert not damage(t+1,25,1)
            assert damage(27,43,0)
        assert not read(a+0x2b40,'f')
        if t<27:
            frame(27)
            assert current()==4225
        frame(max(28,t+1))
        assert current()==4226 and 23 not in sounds and not read(a+0x2b40,'f')
        assert not damage(1,31,19) and not get('countered','B')
        frame(2)
        frame(2)
        frame(5)
        assert sounds.count(23)==1 and not damage(10)
    else:
        frame(max(28,t+1))
        assert current()==4225 and 23 not in sounds
for kind in (25,26,27,28,29,58,67,68,70):
    enter(4225)
    assert not damage(20,kind)
enter(4225)
assert not damage(23,2,-2) and not damage(23,actor=a+0x8000)
put(a+0x13d6,0,'H')
assert not damage(26)
put(a+0x13d6,120,'H')
assert damage(26,2,0)
enter(4225)
var('water',0,'B')
assert not damage(12)
enter(4225)
put(a+0x4b4,0,'H')
assert not damage(12)
for button in (A,X):
    for t,yes in ((1,False),(13,False),(14,False),(23,False),(24,True),(74,True),(75,False)):
        enter(4226)
        frame(t,button)
        assert current()==(4227 if yes else 4226),(button,t,current())
        if t<24:
            frame(24)
            assert current()==(4227 if t>=14 else 4226)
        if yes:
            frame(27)
            assert (read(a+0x3058,'H'),read(a+0x3076,'B'))==(120,30)
            assert not read(a+0x2b40,'f')
for t,result in ((71,4227),(72,4228),(92,4228),(93,4059)):
    enter(4227)
    frame(t,0,R)
    assert current()==result
enter(4226)
frame(last(4226))
assert current()==0
print('Water: multiple eligible packets before 174, vulnerability from 174, owner/status/motion guards, no global iframe, one cue, X/A/no follow, R')
# Quick charge taps survive the cut but don't fabricate charge levels.
for src,t,dest in [(236,35,4094),(234,35,4059),(235,35,4059),(239,50,4100),
        (4133,50,4309),(4136,50,4309),(4166,50,4309),(4169,50,4309),
        (4159,50,4310),(4162,50,4310),(4172,50,4310),(4175,50,4310)]:
    for lead in (11,10,4):
        enter(src)
        frame(t-lead,R,R)
        frame(t-1)
        assert current()==src
        frame(t)
        assert current()==(src if lead==11 else dest),(src,lead,current())
for src in (4290,4291,4286,4293,4294):
    for yaw in (16384,32768,49152):
        enter(src,0)
        stick(True,yaw)
        frame(3)
        assert current()==4063
        stick(False)
        for t in range(1,13):
            now=read(a+0xfec,'H')
            assert abs((now-(prev if t>1 else 0)+32768)%65536-32768)<=2731
            prev=now
            if t<12:frame(t+1)
        assert current()==4063 and read(a+0xfec,'H')==yaw,(src,yaw,current(),read(a+0xfec,'H'))
enter(4093,0)
stick(False);frame(40)
assert current()==4060,current()
enter(4133)
frame(42,R,R);frame(45,X);frame(50)
assert current()==4066,current()
enter(236)
frame(30,R,R);frame(34,X);frame(35);frame(44)
assert current()==4027
print('Quick charge: directional roll, both Courage links, replacement, brake and exact release yaw')
# A tap reserves one legal follow, without advancing its opening.
for src,tap,at,key,target in [(4060,28,38,X,4066),(4038,55,65,B,236),(4078,90,100,B,236),
        (4059,1,10,A,4306),(4040,94,104,B,236),(234,34,44,X,4027),(239,73,83,A,4029)]:
    enter(src)
    hold=R if src==4059 else 0
    frame(tap,key,hold)
    frame(at-1,0,hold)
    assert current()==src,(src,current())
    frame(at,0,hold)
    assert current()==target,(src,current(),target)
enter(4307)
stick(True)
frame(20,B,R)
frame(30,0,R)
assert current()==236
enter(4038)
frame(54,B)
frame(65)
assert current()==4038
enter(4027)
frame(50,X)
frame(55,A)
frame(60)
assert current()==4027
frame(65)
assert current()==4031
for src,cut,nxt,at,dest in [(4042,73,4043,30,4045),(4045,33,4046,20,4050),(4050,36,4051,20,4048)]:
    for contact_ok in (0,1):
        enter(src);frame(cut-2,A)
        var('connected',contact_ok,'B')
        frame(cut)
        assert current()==(nxt if contact_ok else src)
        if contact_ok:
            frame(at-1);assert current()==nxt
            frame(at);assert current()==dest
for key,target in [(A,4306),(B,236)]:
    enter(4289)
    frame(50,key,R)
    frame(56,0,R)
    assert current()==4286
    frame(1,0,R)
    assert current()==target,(current(),target)
print('Follow: grounded reservations, latest valid tap, Big Bang contact gates and charge handoff')
# Invoke the exact hit handler with a simulated native hit notification.
# Only the strengthened swing can emit shell 0/1. Shell 2 needs the slam.
var('native_collision',0xc0000)
for i,src,trigger,params in [(0,(4133,4136,4166,4169),21,(16,10,10)),
                             (1,(4159,4162,4172,4175),16,(24,20,10)),
                             (2,(4179,4180),50,(40,27,10))]:
    for n in src:
        lane=a+0xb8
        put(lane+0x3025,0,'B')
        enter(n)
        def touch():
            put(a+0x30d4,1,'B')
            put(a+0x30cc,0x21002)
            put(a+0x30d0,0x31002)
        if i==2:
            frame(16)
            touch()
            frame(17)
            frame(40)
            frame(49)
            assert not read(lane+0x3025,'B')
        frame(trigger)
        frame(trigger+1)
        assert not read(lane+0x3025,'B')
        touch()
        frame(trigger+2)
        assert not read(lane+0x3025,'B')
        frame(trigger+3)
        yes=n in (4166,4169,4172,4175,4180)
        assert read(lane+0x3025,'B')==yes,n
        if yes:
            assert (read(lane+0x3058,'H'),read(lane+0x3076,'B'),read(lane+0x3079,'B'))==params
            assert read(lane+0x3080,'f')==11 and read(lane+0x30a8)==14
            token=read(lane+0x3054,'H')
            put(lane+0x30d4,1,'B')
            put(lane+0x30cc,0x21002)
            put(lane+0x30d0,0x31002)
            for k in range(4,14):frame(trigger+k)
            assert read(lane+0x3054,'H')==token
            enter(4225)
            assert not read(lane+0x3025,'B')
var('native_collision',0)
print('Courage: conditional delayed single shell, finisher first contact excluded, cancel cleanup')
for first,angle,expected in ((1931,0,843),(1935,0,843),(1934,0,843),(1936,0,843)):
    enter(first)
    stick(True,angle)
    frame(last(first))
    assert current()==expected,(first,current())
for delta,expected in ((-7282,1934),(-7281,1931),(7281,1931),(7282,1935)):
    enter(1928)
    stick(True,delta)
    frame(10)
    assert current()==expected,(delta,current())
enter(843)
stick(True,32768)
frame(16)
assert current()==1936
for t in range(2,13):frame(t)
assert read(a+0xfec,'H')==32768
assert current()==843
# Free gait must brake on the first neutral sample, even mid-pivot.
for step in (1931,1934,1935,1936,843):
    enter(step)
    stick(False)
    frame(2)
    assert current()==1928,(step,current())
    stick(True,16384)
    frame(2)
    assert current()==1935,(step,current())
    for t in range(3,8):frame(t)
    assert read(a+0xfec,'H')==16384
    stick(True,-16384)
    for t in range(8,20):frame(t)
    assert read(a+0xfec,'H')==49152,(step,read(a+0xfec,'H'))
    stick(False)
    frame(8)
    assert current()==1928
enter(1935)
stick(True,32768)
for t in range(1,13):frame(t)
assert read(a+0xfec,'H')==32768
# Don't lose a committed direction on neutral, or leak it into a new move.
for mode,lv,expected,first in [(0,0,4063,20),(0,1,4073,16),(0,2,4080,9),
                               (1,0,4154,20),(1,1,4142,18),(1,2,4157,26)]:
    enter(4290,mode)
    var('level',lv)
    var('charge',float((0,75,120)[lv]),'f')
    stick(True,32768)
    frame(4)
    assert current()==expected,(lv,current())
    stick(False)
    prev=0
    for t in range(1,first+1):
        if t>1:frame(t)
        yaw=read(a+0xfec,'H')
        assert abs((yaw-prev+32768)%65536-32768)<=(3641 if expected==4080 else 2731)
        prev=yaw
    assert yaw==32768,(expected,yaw)
enter(4290,0);stick(True,32768);frame(4)
enter(4027);frame(2)
assert read(a+0xfec,'H')==0
print('Drawn walk, bounded turns, release aim at first hit and interrupted aim')
enter(4146)
for g,n in ((1,2),(1,3),(1,6),(1,13),(1,14),(16,7),(16,12)):
    call('allow',a,g,n,0)
    assert read(a+0x2506,'H')==16 and read(a+0x250a,'H')==9,(g,n)
call('allow',a,64,4,0)
assert read(a+0x2506,'H')==64
enter(4059)
call('allow',a+0x8000,16,12,0)
assert read(a+0x250a,'H')==12
put(0x1896f5c,0)
print('Walking sectors, dedicated turn, damage and non-owner passthrough')

exec(Path(__file__).with_name('silk_checks.py').read_text(encoding='utf8'))

exec(Path(__file__).with_name('terrain_checks.py').read_text(encoding='utf8'))

# Exercise activation with an intact fixture and with missing/mismatched
# resources. Forge and GU lookups return isolated addresses in this VM.
# Use a non-zero image base for forge_onUpdate, just as in Recomp.
BASE=0x200000
session=0x142000
equip=0x143000
motfile=0x144000
motdata=0x145000
sizefile=0x146000
sizedata=0x147000
var('base',BASE)
var(next(k for k in sym if k.startswith('installed.')),1)
var('loaded',1,'B')
# Explicit opted-in v0.6 setup for the in-quest ownership fixture.
for p in range(3):put(sym['prefs']+8+p,108,'B')
var('owner',0)
var('active',0)
put(BASE+0x188c76c,session)
put(BASE+0x188ca48,session+0x100)
put(BASE+0x1885b58,session+0x200)
put(a,BASE+0x174ac20)
put(a+0x13c4,equip)
put(a+0x13d6,120,'H')
put(a+0xf18,motfile)
put(a+0x319c,sizefile)
put(equip+1236,2,'B')
put(motfile+0x64,motdata)
bank_count=int(re.search(r'BANK_COUNT=(\d+)',(run/'clips.h').read_text())[1])
put(motdata+6,bank_count,'H')
size,count,shift=map(int,re.search(r'HTS_LEN=(\d+), HTS_COUNT=(\d+), HTS_SHIFT=(\d+)',(run/'clips.h').read_text()).groups())
put(sizefile+0x54,size)
put(sizefile+0x64,sizedata)
for off,v in ((0,0x535448),(8,count),(128,1),(132,864+shift),(864+shift,255),(876+shift,0x42c80000),(888+shift,0x42480000),
              (144,1),(148,960+shift),(152,1),(156,1008+shift),(16+8*(count-1),1),(20+8*(count-1),size-48)):put(sizedata+off,v)
for j in range(1+max(int(row[7]) for row in end.values())):
    ptr=0x160000+16*j
    put(motdata+8+4*read(sym['slots']+4*j),ptr)
    put(ptr+8,read(sym['lengths']+4*j))
def owner_stub(u,pc,size,d):
    u.reg_write(UC_ARM_REG_R0,a if pc==BASE+0x2772c4 else 1)
    u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
for q in [BASE+0x3f8634,BASE+0x2772c4]:
    u.hook_add(UC_HOOK_CODE,owner_stub,begin=q,end=q)
def owner_check(v):
    call('forge_onUpdate')
    assert get('owner')==v,(v,get('owner'))
owner_check(a)
# Same callback and 60 Hz step for free locomotion, hit reactions, lying
# still and recovery. No animation-step replacement during damage.
def passive_checks():
    saved=[(off,typ,read(a+off,typ)) for off,typ in [(0x2506,'H'),(0x250a,'H'),(0x2505,'B'),(5,'B'),(0x2514,'I'),(0x1c,'f')]]
    ptr=sym['bug_left']
    var('fall_mask',2)
    for g,n,mode,phase in [(1,0,0,1),(64,2,0,2),(64,4,4,2),(64,119,4,1),(64,4,2,1)]:
        for off,v,typ in [(0x2506,g,'H'),(0x250a,n,'H'),(0x2505,mode,'B'),(5,phase,'B'),(0x2514,0,'I')]:put(a+off,v,typ)
        for dt in (0.,1.,.5,3.):
            put(a+0x1c,dt,'f')
            var('burst_left',90.,'f')
            for j in range(3):put(ptr+4*j,20.,'f')
            owner_check(a)
            assert get('burst_left','f')==90.-dt
            for j in range(3):
                expected=20.-dt*(1. if mode else 1.2)*(1.25 if j==1 else 1.)
                assert abs(read(ptr+4*j,'f')-expected)<.001,(g,n,mode,phase,j,dt)
    for off,typ,v in saved:put(a+off,v,typ)
    var('burst_left',.25,'f')
    put(ptr,.25,'f')
    owner_check(a)
    assert not read(ptr,'f') and not get('burst_left','f')
    var('burst_left',60.,'f')
    put(motfile+0x64,0)
    owner_check(0)
    assert not any(read(ptr+j*4,'f') for j in range(3)) and not get('burst_left','f')
    put(motfile+0x64,motdata)
    owner_check(a)
    print('Passive resources: idle, hit, down, get-up, airborne, zero and fractional dt, expiry and actor unload')
passive_checks()
for addr,bad,t in [(sizedata+132,864,'I'),(sizedata+864+shift,8,'I'),(sizedata+876+shift,0,'I'),(sizedata+8,16,'I'),(sizefile+0x54,976,'I'),(sizefile+0x64,0,'I'),
                   (motdata+6,255,'H'),(ptr+8,0,'I'),(a+0x13c8,1,'I'),(equip+1241,1,'B'),
                   (equip+1236,3,'B'),(a+0x13d6,0,'H'),(session+64,3,'I')]:
    good=read(addr,t)
    # Resource validation runs at mount time, not for each motion tick.
    put(motfile+0x64,0)
    owner_check(0)
    put(motfile+0x64,motdata)
    put(addr,bad,t)
    owner_check(0)
    put(addr,good,t)
    owner_check(a)
put(sym['prefs']+8,1,'B')
put(sym['prefs']+9,2,'B')
def depart_again(expected):
    put(BASE+0x188ca48,0)
    owner_check(0)
    assert get('quest_slot')==3
    put(BASE+0x188ca48,session+0x100)
    owner_check(expected)
depart_again(0)
put(session+64,1)
owner_check(a)
assert get('alt_spin','B')
put(session+64,2)
owner_check(a)
assert not get('alt_spin','B')
print('Owner, equipment, actor, wake-up resources and isolated hunter settings')

exec(Path(__file__).with_name('book_checks.py').read_text(encoding='utf8'))
exec(Path(__file__).with_name('style_checks.py').read_text(encoding='utf8'))

