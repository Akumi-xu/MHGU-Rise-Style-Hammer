"""Run from check.py after its owner/resource fixture. Only Forge ImGui
and file services are simulated. The loaded plugin's ARM code does all
preview, switching, format validation, readback, and commit decisions.
"""
store={}
selected_button=''
file_pos=0
file_name=None
save_ok=True
write_limit=20
menu_shown=True
header_open=True
writes=0
paths=('savedata:/rise_hammer_a.bin','savedata:/rise_hammer_b.bin')
def cstr(at):
    return bytes(u.mem_read(at,180)).split(b'\0')[0].decode()
def host(u,pc,size,d):
    global file_pos,file_name,writes
    op=services[pc]
    r0,r1,r2,r3=[u.reg_read(UC_ARM_REG_R0+i) for i in range(4)]
    val=0
    if op=='igCollapsingHeader_TreeNodeFlags':val=int(header_open)
    elif op=='forge_fs_mountSaveData':val=int(save_ok)
    elif op=='forge_graphics_isMenuOpen':val=int(menu_shown)
    elif op in ('igCheckbox','igButton','igRadioButton_Bool'):
        if selected_button and cstr(r0).endswith(selected_button):
            if op=='igCheckbox':put(r1,1-read(r1,'B'),'B')
            val=1
    elif op=='fopen':
        file_name=cstr(r0)
        assert file_name in paths,file_name
        if cstr(r1)=='wb':
            writes+=1
            store[file_name]=b''
        if file_name in store:val=0x180000
        file_pos=0
    elif op in ('fwrite','fread'):
        assert r3==0x180000 and r1==1
        if op=='fread':
            raw=store[file_name][file_pos:file_pos+r2]
            if raw:u.mem_write(r0,raw)
            val=len(raw)
        else:
            assert r2==20
            val=min(write_limit,r2)
            store[file_name]=bytes(u.mem_read(r0,val))
        file_pos+=val
    u.reg_write(UC_ARM_REG_R0,val)
    u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
services={}
for n,(key,at) in enumerate(linkage.items()):
    pc=0xa3000+n*4
    services[pc]=key
    put(at,pc)
    u.hook_add(UC_HOOK_CODE,host,begin=pc,end=pc)
def menu(*buttons):
    global selected_button
    for button in buttons:
        selected_button='##hm'+button
        call('forge_onImGuiRender')
        call('forge_onUpdate')
    selected_button=''
def restart():
    var('quest_slot',3)
    var('loaded',0,'B')
    var('selected',3)
    var('readonly',0,'B')
    u.mem_write(sym['prefs'],b'\0'*20)
    call('forge_onUpdate')
def skills():
    return tuple(get(n,'B') for n in ('alt_spin','courage','water'))+(
        get('silk_x'),get('silk_a'),get('split_keys','B'))
def decoded(slot):
    return struct.unpack('<II3BB3B3B2B',store[paths[slot]])
red=(0,1,1,2,1,0)
blue=(1,0,1,0,0,0)
put(session+64,2)
put(a+0x2749,1,'B')
put(a+0x2505,0,'B')
put(a+0x2506,1,'H')
put(a+0x250a,0,'H')
put(a+0x4b4,1310,'H')
var('active',0)
restart()
assert not get('owner') and skills()==red and not store
# A hunter without an active style retains Guild. Load the exact v0.5/v0.6
# profile to exercise migration and the existing locked-draw tests.
store[paths[1]]=struct.pack('<II3BB3B3B2B',0x484d0501,1,108,108,108,0x48,10,10,10,0,0,0,0x48,0x35)
restart()
assert get('owner')==a and skills()==red and get('loaded','B') and not writes
store.clear()
put(sym['prefs']+4,0)
assert get('owner')==a and skills()==red and not store
menu('On','Apply')
assert get('owner')==a and not store
var('active',30)
menu('Alt')
var('active',0)
menu('Apply')
assert skills()==red and not store
menu('Alt','Side','Blue','Courage','Split','X1','A1')
assert skills()==red and not store and not get('page')
menu('Cancel','Apply')
assert skills()==red and not store
menu('Blue','X1','Split')
menu_shown=False
call('forge_onUpdate')
menu_shown=True
menu('Apply')
assert not store and skills()==red
menu('Alt')
header_open=False
menu('Apply')
header_open=True
menu('Apply')
assert not store and skills()==red
menu('Alt','Side','Strength','X0','A0','Blue','Courage','Spin','X1','A1','Split')
assert not store and skills()==red
menu('Apply')
assert decoded(1)==(0x484d0701,1,108,108,2,0x48,10,10,92,0,0,1,0x48,0x35)
assert writes==1 and skills()==(1,0,0,0,0,1)
var('strength',1,'B')
call('apply_page',1)
assert get('page')==1 and get('strength','B') and skills()==(0,1,1,1,1,1)
menu('Blue','Courage','Apply')
assert writes==1 and get('page')==1
call('apply_page',0)
assert get('strength','B') and skills()==(1,0,0,0,0,1)
assert writes==1
restart()
assert not get('page') and not get('strength','B') and skills()==(1,0,0,0,0,1)
call('apply_page',1)
assert skills()==(0,1,1,1,1,1)
put(a+0x2749,0,'B')
menu('On','Apply')
assert get('owner')==a and writes==2 and len(store)==2
depart_again(0)
restart()
assert not get('owner') and read(sym['prefs']+4)==2
put(session+64,1)
owner_check(a)
assert skills()==red
call('apply_page',1)
assert skills()==blue
menu('Blue','X2')
put(session+64,2)
menu('Apply')
assert writes==2 and get('owner')==0
store[paths[0]]=store[paths[0]][:6]
restart()
assert get('owner')==a and skills()==(1,0,0,0,0,1) and read(sym['prefs']+4)==1
for foreign in (b'future-format-data',store[paths[1]]+b'x',
                struct.pack('<II3BB3B3B2B',0x484d0501,4,0,0,48,0x48,0,0,0,0,0,0,0x48,0x35)):
    store[paths[0]]=foreign
    restart()
    menu('On','Apply')
    assert get('readonly','B') and get('owner')==a and store[paths[0]]==foreign and writes==2
print('Scroll menu: both pages and split, apply/cancel/close, locks, reload, hunter switch, interrupted and future files')
store.clear()
legacy=struct.pack('<II4B',0x484d0301,2,1,2,0,0x48)
store[paths[0]]=legacy
restart()
assert get('owner')==a and skills()==(0,0,0,2,1,0) and len(store)==1
var('strength',1,'B')
menu('Courage','Apply')
assert skills()==(0,1,0,2,1,0) and not get('strength','B')
assert store[paths[0]]==legacy and decoded(1)[1:5]==(3,97,98,100)
restart()
menu('Water','Apply')
restart()
assert skills()==red and decoded(0)[1:5]==(4,97,98,108)
put(session+64,1)
owner_check(a)
assert skills()==(1,0,0,2,1,0)
put(session+64,0)
owner_check(0)
legacy=struct.pack('<II4B',0x484d0401,8,12,0,6,0x48)
store[paths[0]]=legacy
put(session+64,2)
restart()
assert skills()==(1,1,0,2,1,0) and store[paths[0]]==legacy
save_ok=False
menu('Water','Apply')
assert get('failed','B') and skills()==(1,1,0,2,1,0)
save_ok=True
write_limit=19
menu('Apply')
assert get('failed','B') and len(store[paths[1]])==19 and store[paths[0]]==legacy
write_limit=20
restart()
assert skills()==(1,1,0,2,1,0) and read(sym['prefs']+4)==8
menu('Water','Apply')
restart()
assert skills()==(1,1,1,2,1,0) and store[paths[0]]==legacy and decoded(1)[1:5]==(9,108,96,110)
print('Settings: v0.3 and v0.4 migration, off and existing flags, mount and short write failure, recovery')
