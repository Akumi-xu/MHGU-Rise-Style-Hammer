from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'rise_switch_axe'))
import source_sa as s
d=Path(sys.argv[1]).resolve()
if d.parent!=Path(__file__).resolve().parents[2]/'02_build/latest/runs' or not (d/'.mhgu-task').is_file():raise ValueError(d)
shell='hammer_shell_collider.rcol.20'
folder='player/shell/hammer/shell/'
stages=('1st','2nd','3rd')
def shell_file(i,label,k):
    return folder+f'hammershell000/user_data/{k}/id00{i}_afterhitbravemaxchargeattack_{label}_{k}.user.2'
inputs=['player/fsm/hammer/hammer.motfsm2.43','player/hit/hammer.rcol.20','player/mot/plw_hammer_100.motlist.528','player/userdata/playeruserdataquestcommon.user.2','player/userdata/playeruserdatahammer.user.2',folder+'collision/'+shell]
inputs+=['player/userdata/playeruserdatawireskillsubtractgage.user.2']
inputs+=[shell_file(i,label,k) for i,label in enumerate(stages) for k in ('hit','move')]
impact=folder+'hammershell010/'
impact_root=impact+'user_data/afterhitshell_impactpulls.user'
impact_prefab=impact+'prefab/afterhitshell_impactpulls.pfb.17'
impact_parts=[impact+'user_data/'+k+'/afterhitshell_impactpulls_'+k+'.user' for k in ('move','hit')]
inputs+=[impact_prefab,impact_root+'.2',*[p+'.2' for p in impact_parts]]
print(s.extract(d,inputs))
doc=s.MotfsmFile()
doc.set_rsz_type_info_path(s.REASY/'source/resources/data/dumps/rszmhrise.json')
doc.read((d/'hammer.motfsm2.43').read_bytes())
doc.type_registry.get_type_info(0x320b4a45)['crc']='15902356'
g=s.MotfsmGraph(doc)
def obj(a):
 return [a.class_name.split('.')[-1].replace('PlayerFsm2Action','').replace('PlayerFsm2Condition',''),{f.name:f.value for f in a.fields if f.name not in ('v0_ID','v1_ID','v0_Enabled','v1_GUID')}] if a else ['',{}]
def enabled_action(a):
 key,val=obj(a)
 # Fsm keeps disabled actions (including a second HunterWire and hits)
 # in the same array. A disabled motion on 4286 names its inherited pose.
 if a and key!='PlayerPlayMotion2' and any(f.name=='v0_Enabled' and not f.value for f in a.fields):
    key='disabled.'+key
 return [key,val]
rows={}
links={}
import struct
raw=doc.source
start,at=struct.unpack_from('<QQ',raw,24)
count,size=struct.unpack_from('<II',raw,48)
maps=dict(struct.iter_unpack('<Ii',raw[start:start+8*count]))
def timing(n,e):
 if e.kind=='state':
    k=n.states[e.position].TransitionMaps
    if k in maps:
        _,flags,end,start,blend=struct.unpack_from('<IIfff',raw,at+36*maps[k])
        events=[obj(doc.references.object_instance('transition_events',x)) for x in n.states[e.position].mStates.values]
        links[f'{i}/{e.position}']=[e.target,flags,events,list(struct.unpack_from('<4f',raw,at+36*maps[k]+20))]
        return [end,start,blend]
for i,n in enumerate(g.nodes):
 if not (any(w in g.path(i).lower() for w in ('utsusemi','wire','kakeri','jumpswap','escape_damage_fly')) or g.path(i).startswith(('root.atk.', 'root.atk_start.')) or 0<=i<=1215 or 1903<=i<=1982 or any((act:=doc.references.action(ref.id_hash,ref.ex_id)) and any(f.name=='v4_MotionID' and f.value in (1,2,3,9,104) for f in act.fields) for ref in n.actions) or 4027<=i<=4495):continue
 rows[i]=[g.path(i),[enabled_action(doc.references.action(r.id_hash,r.ex_id)) for r in n.actions],[[e.target,e.kind,*obj(doc.references.object_instance('conditions',e.condition)),timing(n,e)] for e in g.outgoing[i]]]
(d/'links.json').write_text(json.dumps(links,default=str))
(d/'fsm.json').write_text(json.dumps(rows,default=str))
(d/'hits.json').write_text(json.dumps(s.collisions(d,'hammer.rcol.20'),default=str))

# PLW player prefab in the active Switch overlay. Fail closed on a different layout.
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'hbg_mobile_repair/rise_audio_source_20261115'))
from inspect_rise_fsm import parse_rsz
pak=s.bm.Pak(s.bm.RISE_PAK.parent/'re_chunk_000.pak.patch_014.pak')
try:prefab=pak.data(3214)
finally:pak.f.close()
objrows,_=parse_rsz(prefab,prefab.index(b'RSZ\0'))
thresholds=[[v['fields'][key] for key in ('_ChargeFrame_Lv1','_ChargeFrame_LvMax')]
            for v in objrows if 'ChargeLvFrame' in v.get('type','')][:3]
if thresholds!=[[70,120],[70,120],[120,0]]:raise ValueError(thresholds)
(d/'charge.json').write_text(json.dumps(thresholds))
common=(d/'playeruserdataquestcommon.user.2').read_bytes()
if len(common)!=1832:raise ValueError("resolve EscapeMutekiTimerData for this overlay")
timer=struct.unpack_from('<f',common,1088)[0]
if abs(timer-7.9)>.001:raise ValueError(timer)
(d/'timers.json').write_text(json.dumps([timer]))

def user_fields(filename):
    raw=(d/filename).read_bytes()
    src,_=parse_rsz(raw,raw.index(b'RSZ\0'))
    fields,=[x['fields'] for x in src if x.get('fields')]
    return fields

user=user_fields('playeruserdatahammer.user.2')
(d/'hammer_user.json').write_text(json.dumps(user,default=str))
initial=[0,user['BraveStartChageTime_2'],user['BraveStartChageTime_3']]
assert initial==[0,60,120]
# Bind each move to its own hit request. The sphere belongs to HammerShell000,
# not to the carried weapon. Read the request's group and the group's first shape.
raw=(d/shell).read_bytes()
groups,_,requests=struct.unpack_from('<3Q',raw,48)
assert raw[:4]==b'RCOL' and struct.unpack_from('<I',raw,16)[0]==6
collisions=s.collisions(d,shell)
shells=[]
for i,label in enumerate(stages):
    def name(k):return Path(shell_file(i,label,k)).name
    hit_id,=user_fields(name('hit'))['_hitDataIDList']
    move=user_fields(name('move'))
    assert not any(move['_posOfs']) and move['_lifeTime']==1
    req,group,slot=struct.unpack_from('<III',raw,requests+48*hit_id)
    assert req==hit_id==i
    count,_,at=struct.unpack_from('<IIQ',raw,groups+80*group+32)
    kind,_,x,y,z,radius=struct.unpack_from('<II4f',raw,at+72)
    assert count==kind==1 and x==y==z==0
    shells.append(dict(id=req,group=group,slot=slot,radius=radius*100,hit=collisions[req]))
# Shell010 does not register its RCOL on creation. The move file owns
# the independent countdown, then the first hit ID is offset by level.
def ref(blob,path):
    return path.lower() in blob.decode('utf-16-le',errors='ignore').lower()
shell010=(d/Path(impact_prefab).name).read_bytes()
assert ref(shell010,impact_root) and ref(shell010,folder+'collision/hammer_shell_collider.rcol')
root=(d/Path(impact_root+'.2').name).read_bytes()
assert all(ref(root,path) for path in impact_parts)
motion,hit_param=[user_fields(Path(path+'.2').name) for path in impact_parts]
base_hit,=hit_param['_hitDataIDList']
assert base_hit==3 and motion['_lifeTime']==3 and motion['_BurstWaitTime']==12 and motion['_DestroyWaitTime']==60
(d/'impact.json').write_text(json.dumps(dict(motion,first=base_hit)))
for i in range(base_hit,base_hit+3):
    req,group,slot=struct.unpack_from('<III',raw,requests+48*i)
    assert req==i and group==2
    at=struct.unpack_from('<Q',raw,groups+80*group+40)[0]
    kind,_,x,y,z,radius=struct.unpack_from('<II4f',raw,at+72)
    assert kind==1 and x==y==z==0
    shells.append(dict(id=i,group=group,slot=slot,radius=radius*100,hit=collisions[i]))
cost=(d/'playeruserdatawireskillsubtractgage.user.2').read_bytes()
items,_=parse_rsz(cost,cost.index(b'RSZ\0'))
costs=items[-1]['fields']['_SkillData']
(d/'wire_cost.json').write_text(json.dumps([items[costs[i]]['fields']['_SubtractGauge'] for i in (8,9)]))
(d/'shells.json').write_text(json.dumps(shells,default=str))
(d/'brave.json').write_text(json.dumps(initial))

# 4226 -> 329 uses the root UVAR tree. GUID byte order in UVAR differs
# from the RSZ spelling. Read both actual command objects in tree order.
from file_handlers.motfsm.validation import variable_snapshot
import uuid
expr,=[v['v3_Expression'] for _,_,k,v,_ in rows[4226][2] if k=='ConditionUserVariable']
tree,=[a for part in variable_snapshot(doc) for a in part[3] if a[0].bytes==uuid.UUID(str(expr)).bytes_le]
assert tree[1]=='toCounter' and tree[6][0]==('LogicNode',0,[(3248822590,7,1)])
assert [(v['src_node'],v['src_port'],v['dst_node']) for v in tree[7]]==[(0,0,1),(0,1,2)]
targets=[str(uuid.UUID(bytes_le=n[2][-1][-1].bytes)) for n in tree[6][1:] if n[0]=='CallbackNode']
where='expression_tree_conditions'
cmd={}
for ix in range(len(doc.rsz_blocks.get_block(where).object_table)):
    a=doc.references.object_instance(where,ix)
    if not a:continue
    key=next((str(f.value) for f in a.fields if f.name=='v1_GUID'),None)
    if key in targets:
        assert a.class_name.endswith('PlayerFsm2Command')
        cmd[key]=obj(a)[1]
counter=[cmd[k] for k in targets]
assert [(v['CmdType'],v['StartFrame'],v['EndFrame'],v['PreFrame']) for v in counter]==[(1,24,74,0),(2,24,74,0)]
(d/'counter.json').write_text(json.dumps(counter))

