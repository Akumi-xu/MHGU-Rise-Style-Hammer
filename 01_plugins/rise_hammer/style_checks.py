"""v0.7 native box values, guard conditions and Hunter Art handoff.
Run from check.py after the ImGui, file and owner fixtures.
"""
def result(fn,*args):
    call(fn,*args)
    return u.reg_read(UC_ARM_REG_R0)
def hud_controls():
    front=get('hm_front')
    assert front in (1,2)
    # HmGauge holds 6 floats, four unsigned words and nine bools.
    return tuple(u.mem_read(sym['hm_views']+52*(front-1)+47,2))
store.clear()
put(session+64,2)
put(a+0x2749,0,'B')
put(a+0x2505,0,'B')
put(a+0x2506,1,'H')
put(a+0x250a,0,'H')
put(a+0x1054,1,'B')
var('active',0)
restart()
assert not get('owner') and skills()==red and not store
menu('On','Apply')
assert not get('owner')
depart_again(a)
assert decoded(1)==(0x484d0701,1,109,109,108,0x48,10,10,10,0,0,0,0x48,0x35)
var('style_hunter',2)
def read_box(tab):
    var('edit_book',tab)
    return tuple(result('book_choice',i) for i in (0,1,2,3,4,6,7,8))
assert read_box(0)==(1,1,0,2,1,0,1,1)
assert read_box(1)==(1,0,1,0,0,0,1,1)
put(session+64,1)
assert not any(read_box(1))
put(session+64,2)
for i,(hints,icon,split,button) in enumerate(((0,1,0,'Hints'),(0,0,0,'Icon'),
        (0,0,1,'Split'),(1,0,1,'Hints'),(1,1,1,'Icon'),(1,1,0,'Split'))):
    menu(button,'Apply')
    restart()
    code=split+2*(1-hints)+4*(1-icon)
    assert decoded(i%2)[9:12]==(0,0,code)
    assert read_box(0)[5:]==read_box(1)[5:]==(split,hints,icon)
    menu_shown=False
    owner_check(a)
    assert hud_controls()==(hints,icon)
    menu_shown=True
    owner_check(a)
    assert not get('hm_front')
menu_shown=False
for area,group7,n7,visible in ((1,1,0,1),(1,512,0,0),(1,512,1,0),(1,1,0,1),
        (255,2,0,0),(2,64,0,1),(0,1,112,0),(0,1,113,0),(0,1,0,1)):
    put(a+0x1054,area,'B')
    put(a+0x2506,group7,'H')
    put(a+0x250a,n7,'H')
    owner_check(a)
    assert bool(get('hm_front'))==bool(visible)
for n7 in (2,5):
    put(a+0x2506,512,'H')
    put(a+0x250a,n7,'H')
    owner_check(a)
    assert not get('hm_front')
    put(a+0x2506,1,'H')
    put(a+0x250a,0,'H')
    owner_check(a)
    assert not get('hm_front')
    put(a+0x13d6,0,'H')
    owner_check(0)
    put(a+0x13d6,100,'H')
    owner_check(a)
    assert get('hm_front')
menu_shown=True
for magic,ctrl in ((0x484d0501,2),(0x484d0701,8)):
    store[paths[0]]=struct.pack('<II3BB3B3B2B',magic,8,109,109,108,0x48,10,10,10,0,0,ctrl,0x48,0x35)
    before=store.copy()
    restart()
    menu('Hints','Apply')
    assert get('readonly','B') and get('owner')==a and store==before
del store[paths[0]]
restart()
assert not get('readonly','B') and get('owner')==a
print('Style: opt-in, five choices per scroll, independent hints/icon, split, profile guards, migration, cutscene and transition HUD')

# Observe stock call-through and all three live slots. Queries run in the
# plugin, the stub only stands in for GU or another hook in the chain.
art_events=[]
art_stubs={BASE+0x285fd4:'release'}
for j,k in enumerate(('id','sp','bind','gain')):
    pc7=0xb7000+4*j
    art_stubs[pc7]=k
    var('stock_art_'+k,pc7)
def art_handler(u,pc,size,user):
    op=art_stubs[pc]
    x,y,z=[u.reg_read(UC_ARM_REG_R0+i) for i in range(3)]
    art_events.append((op,x,y,z))
    u.reg_write(UC_ARM_REG_R0,{'id':123,'sp':1}.get(op,0))
    u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
for pc7 in art_stubs:u.hook_add(UC_HOOK_CODE,art_handler,begin=pc7,end=pc7)
raw_art=struct.pack('<4H',1,2,0,1)
u.mem_write(equip+0x240,raw_art)
u.mem_write(a+0x2758,struct.pack('<6H',50,52,43,420,500,630))
u.mem_write(a+0x2768,b'\1\1\1')
var('arts_ready',1,'B')
owner_check(a)
assert [e[0] for e in art_events]==['release']*3+['bind'],art_events
assert [e[1:] for e in art_events[:3]]==[(a,0,j) for j in range(3)]
assert not any(u.mem_read(a+0x2758,12)) and not any(u.mem_read(a+0x2768,3))
assert bytes(u.mem_read(equip+0x240,8))==raw_art
art_events.clear()
owner_check(a)
for slot7 in range(3):
    assert result('quest_art_id',equip+4,slot7)==result('quest_art_sp',equip+4,slot7)==0
call('quest_art_gain',a,55)
assert not art_events
for query,slot7 in ((equip+4,3),(equip+8,0)):
    assert result('quest_art_id',query,slot7)==123 and result('quest_art_sp',query,slot7)==1
other=0x173000
call('quest_art_bind',other)
call('quest_art_gain',other,72)
assert [e[0] for e in art_events]==['id','sp','id','sp','bind','gain']
assert art_events[-1][1:3]==(other,72)
for field7,fmt7,diff in ((equip+1241,'B',1),(equip+1236,'B',8),(a+0x13c8,'I',1),
                          (a,'I',0),(a+0x13c4,'I',other)):
    temp7=read(field7,fmt7)
    put(field7,diff,fmt7)
    assert result('quest_art_id',equip+4,0)==123
    put(field7,temp7,fmt7)
# Switching style with Forge affects the next departure, not the native
# strip already built for this quest. Test real resource loss separately.
art_events.clear()
put(motfile+0x64,0)
owner_check(0)
assert not get('art_owner') and [e[:2] for e in art_events]==[('bind',a)]
put(motfile+0x64,motdata)
owner_check(a)
art_events.clear()
menu('On','Apply')
assert get('owner')==get('art_owner')==a and not art_events
assert result('quest_art_id',equip+4,1)==0
put(a+0x13d6,0,'H')
owner_check(0)
put(a+0x13d6,100,'H')
owner_check(a)
depart_again(0)
assert not get('art_owner')
assert result('quest_art_id',equip+4,1)==123
call('quest_art_gain',a,68)
assert art_events[-1][:3]==('gain',a,68)
menu('On','Apply')
assert not get('owner') and not get('art_owner')
depart_again(a)
assert get('owner')==get('art_owner')==a and get('art_record')==equip
art_events.clear()
put(a+0x13d6,0,'H')
owner_check(0)
assert not get('art_owner') and not art_events
put(a+0x13d6,100,'H')
owner_check(a)
assert [e[0] for e in art_events]==['release']*3+['bind']
art_events.clear()
put(a+0x13c4,0)
owner_check(0)
assert not get('art_owner') and not art_events and bytes(u.mem_read(equip+0x240,8))==raw_art
print('Hunter Arts: ID/SP query, local charge and release, stock rebind, chained forwarding, faint, detached equipment, no record writes')

# The large and compact GU status views must not rename another hunter,
# a different weapon, or a Guild style waiting for the next departure.
def status_checks():
    ui,cursor=0x174000,0x174400
    put(a+0x13c4,equip)
    put(ui+76,equip)
    put(ui+80,cursor)
    owner_check(a)
    events=[]
    var('native_status_large',0xb7500)
    var('native_status_small',0xb7504)
    def status_stub(u,pc,size,d):
        if pc==BASE+0x56ea08:
            events.append((u.reg_read(UC_ARM_REG_R1),u.reg_read(UC_ARM_REG_R2),cstr(u.reg_read(UC_ARM_REG_R3))))
        u.reg_write(UC_ARM_REG_R0,equip if pc==BASE+0x275a30 else 0x72)
        u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
    for pc in (0xb7500,0xb7504,BASE+0x56ea08,BASE+0x275a30):
        u.hook_add(UC_HOOK_CODE,status_stub,begin=pc,end=pc)
    def show(record=equip):
        events.clear()
        put(ui+76,record)
        assert result('status_large',ui,record,1)==0x72
        assert result('status_small',ui)==0x72
        return [(n,k) for n,k,t in events]
    expected=[(0x5c,1),(0x14,1),(0x14,2),(0x69,2)]
    assert show()==expected and events[0][2]=='崛起风格'
    put(cursor+13,1,'B')
    assert show()==[expected[0],expected[-1]]
    put(cursor+13,0,'B')
    assert show(other)==[]
    for off,value in ((1236,14),(1241,3)):
        prior=read(equip+off,'B')
        put(equip+off,value,'B')
        assert show()==[]
        put(equip+off,prior,'B')
    menu('On','Apply')
    assert show()==expected and result('quest_art_id',equip+4,0)==0
    depart_again(0)
    assert show()==[] and result('quest_art_id',equip+4,0)==123
    menu('On','Apply')
    assert show()==[]
    put(BASE+0x188ca48,0)
    owner_check(0)
    assert show()==expected
    print('Status: local labels, detail cursor, other records and weapons, both deferred switch directions, return to town')
status_checks()
