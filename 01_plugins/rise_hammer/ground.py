"""Compile bank 100 ground nodes, with separate A and charge-mode selectors."""
import json,csv,geometry
# RCOL list offsets after filtering; declaration IDs do not index that list.
hits={4027:[1],4029:[2],4031:[2],4033:[83],4034:[4],4038:[3],4040:[0],
      4042:[18],4045:[19],4050:[20],4048:[21,54,22],4058:[6],4060:[5],
      4066:[8],4070:[7],4078:[11,12],4080:[9,10,13],4081:[14,27],4082:[55],
      4084:[57,58],4085:[15],4088:[16],4090:[17],4139:[31],4146:[36,37,38],
      4147:[30],4151:[5],4157:[39,40],4475:[79,80,81]}
hits.update({4063:[5],4073:[7],4142:[31],4154:[5]})
walk={843:233,1928:249,1931:248,1934:248,1935:248,1936:248}
nodes=sorted(set(hits)|set(walk)|{4030,4032,4035,4041,4043,4044,4046,4047,4049,4051,4052,
    4059,4061,4067,4071,4072,4075,4079,4086,4087,4089,4091,4092,4093,4094,4100,4140,4141,4148,
    4152,4288,4289,4286,4290,4291,4293,4294,4298,4299,4300,4306,4307,4308,4481,4483,234,235,236,239,338,340})
alias={267:4027,268:4029,269:4038,270:4040,271:4042,272:4045,273:4048,274:4050,
    276:4058,277:4059,279:4066,283:4085,284:4088,285:4090,301:4147,327:4029,
    4028:4031,4039:4031,4036:4035,4064:4061,4068:4067,4076:4071,4144:4140,
    4149:4148,4155:4152,4282:4481,4251:99,236:1,237:1,4248:4286,232:0,318:4027,319:4029,286:4094,287:4100,344:4059,1930:1928,1932:1931,245:4,246:4,335:0,336:0,337:0}

# Append new clip pairs without moving the v0.3 slots. A different node can
# share a clip when the stick acceleration and the root samples also match.
base_nodes=tuple(nodes)
brave_hits={4133:[73],4136:[73],4159:[74],4162:[74],4166:[73],4169:[73],
            4172:[74],4175:[74],4179:[41,42],4180:[41,42]}
hits.update(brave_hits)
hits.update({4225:[56],4227:[62]})
nodes+=sorted((set(hits)-set(base_nodes))|{4134,4160,4161,4167,4173,4174,4226,4228,
    4269,4303,4304,4305,4309,4310,4447,4448,4449,4478,4480})
alias.update({329:4227,4255:4309,4256:4310,4279:4449})
ground_nodes=tuple(nodes)
travel=(542,544,557,561,870,871,879,1115,1118,1119,1161,1162,1210,1211,1212,1213,2980,2986,2987,2988,714,715,723)
wire_nodes=(2982,2983,2984,2985,2991,2992,4213,4214,4215,4229,4230,4231,4232,4233,4235,4236,4237,4238,4239,
            4241,4242,4243,4244,4245,4333,4334,4336,4337,4338,4339,4461,4462,4463,4464,4465,4476,4484,4485,4489)
v5travel=travel
travel=travel+(1941,1942,1945,1966,1968,497,716,717,718,719,1094,1110,1111,1124,1125,1126,1132,1145,1166,1167,1174,1175)
air_hits={4053:[23],4055:[63],4102:[24],4109:[64],4111:[25],4119:[65],4122:[26],4129:[66],
          4181:[75],4186:[76],4191:[77],4197:[77],4203:[76],4208:[75],4347:[78],4348:[78]}
air_nodes=(4053,4054,4055,4102,4103,4104,4105,4106,4108,4109,4111,4112,4113,4114,4115,4119,4120,4122,4123,4124,4125,4126,4128,4129,
           4181,4182,4183,4184,4186,4187,4188,4189,4191,4192,4193,4194,4195,4197,4198,4199,4200,4201,4203,4204,4205,4206,4208,4209,4210,4211,
           4319,4320,4322,4324,4341,4342,4347,4348)
nodes+=list(wire_nodes)+list(travel)+list(air_nodes)
assert len(set(nodes))==len(nodes)<65536
hits.update(air_hits)
alias.update({4107:4105,4116:4120,4127:4125,4117:4070,4118:4073,297:4146,4321:4290,4323:4286})
hits.update({4213:[33],4214:[43],4215:[44],4339:[28],4337:[29,35,34,32],
             4231:[51,53],4236:[51,53],4243:[51,53],4232:[48],4239:[49],4242:[50],
             4461:[45],4464:[47],4465:[46],4476:[82]})
alias.update({2981:1,2995:1,2996:4,4098:4094,248:1931,4488:4286})
# Preserve the complete v0.5 motion numbering even with new bank 100
# nodes following common bank 0. Keep the two empty blend predecessors.
pre_terrain=tuple(nodes)
falls=(570,569,598,600)
landings=(572,578,579,580,581,583,604,606,607,608,609,611)
unarmed=(161,160,507,508,509,511,512,513,1937,1939)
climb=(566,567,816,817,4311,4313,4316,4317)
slope=(4409,4410,4411,4412,4413,4414,4415,4416,4329,4330,4331,4418,4420,4419,4468,4469,4470)
terrain_nodes=falls+landings+unarmed+climb+slope+(4131,)
nodes.extend(terrain_nodes)
travel+=unarmed
assert len(set(nodes))==len(nodes)
hits.update({4420:[70],4419:[71],4468:[72],4469:[72],4470:[72]})
alias.update({575:4322,576:4053,601:4322,602:4053,320:4059,594:579,595:843,596:0,591:0,592:843,593:580,
    616:0,617:607,618:0,619:608,620:843,621:843})

def variant_of(i):
    return {4169:4136,4172:4159,4175:4162}.get(i,i if i in (4063,4070,4073,4139,4142,4154,4136,4159,4162) else 0)
def selectors(f):
    choices={}
    for key,(_,_,edges) in f.items():
        alts=[(alias.get(t,4225 if t==328 else t),4 if v['v2_Condition'] else 8)
            for t,kind,k,v,_ in edges if kind=='state' and k=='IsReplaceAttackTypeA']
        if alts:choices[int(key)]=alts
    choices[319]=choices[327]
    assert choices[4028]==[(4031,8),(4225,4)] and choices[327]==[(4029,8),(4225,4)]
    assert choices[4165]==[(4225,4)] and choices[4178]==[(4225,4)]
    spin=[(4478 if v['v2_Condition'] else 4481,16 if v['v2_Condition'] else 32)
            for t,kind,k,v,_ in f['4282'][2] if k=='IsReplaceAttackTypeC']
    assert sorted(spin)==[(4478,16),(4481,32)],spin
    choices[4282]=spin
    return choices

def extra_tables(run,data,raw,lines):
    initial=json.loads((run/'brave.json').read_text())
    maxlv,reserved=json.loads((run/'charge.json').read_text())[2]
    assert maxlv==initial[-1] and not reserved
    for i in (4309,4310):
        v={k:v for k,v in data[i][1]}
        assert v['HammerSetBraveChargeCount']['_BraveChargeCount']==v['HammerSetBraveChargeTime']['type']==i-4308
    counter,=[v for k,v in data[4225][1] if k=='CounterAttack']
    lines.append('enum { COURAGE_MAX=%d, COUNTER_START=%d, COUNTER_END=%d };'%(maxlv,counter['_StartFrame'],counter['_EndFrame']))
    lines.append('static const unsigned brave_start[]='+vals(initial)+';')
    def branch(i,kind):return [(t,v) for t,l,k,v,_ in raw[str(i)][2] if l=='state' and k==kind]
    def child(n):return next(t for t,l,*_ in raw[str(n)][2] if l=='start')
    routes=[]
    for lv in (293,298):
        root,=[t for t,v in branch(lv,'HammerCheckChargeType') if v['_Type']==2]
        chain=branch(root,'HammerCheckBraveChargeCount')
        assert [v['_ChargeCount'] for _,v in chain]==[0,1,2]
        level=[]
        for n,v in chain:
            q=child(n)
            opts=branch(q,'Stick')
            if opts:
                assert [v['CmdType'] for t,v in opts]==[4,4] and [v['v2_Condition'] for _,v in opts]==[False,True]
                pair=[opts[1][0],opts[0][0]]
            else:pair=[q,q]
            assert all(j in brave_hits for j in pair)
            level.append(vals(pair))
        routes.append('{'+','.join(level)+'}')
    lines.append('static const unsigned brave_route[2][3][2]={'+','.join(routes)+'};')
    shells=json.loads((run/'shells.json').read_text())
    assert [s['radius'] for s in shells]==[50,50,150,100,100,100]
    assert [s['id'] for s in shells]==list(range(6))
    arm=next(tim[0] for t,kind,k,v,tim in raw[str(child(4180))][2] if t==4350 and k=='Fsm2ConditionMotionEnd')
    assert arm==40
    for n,index in ((4166,0),(4169,0),(4172,1),(4175,1),(4350,2)):
        actions=dict(raw[str(n)][1])
        assert 'HammerReadyHitCheck'in actions and actions['HammerCreateShell000']['_shellId']==index
    lines.append('enum { SHELL_ARM_FINISH=%d };'%arm)
    impact=json.loads((run/'impact.json').read_text())
    lines.append('enum { BURST_WAIT=%d, BURST_END=%d };'%(impact['_BurstWaitTime'],impact['_DestroyWaitTime']))
    lines.append('static const struct ShellData shells[]={')
    rows=[['shell','group','start','length','mv','ko','exhaust','element','status','part','radius_cm']]
    for s in shells:
        hit=s['hit']
        assert hit['_HitStopTime']==0
        values=[hit[k] for k in ('_HitStartDelay','_HitEndDelay','_BaseDamage','_BasePiyoValue','_BaseStaminaDamage')]
        if s['id']>=impact['first']:
            assert values[:2]==[0,impact['_DestroyWaitTime']] and not hit['_HitIDUpdateDelaies']
            values[0]+=int(impact['_BurstWaitTime'])
        values.extend(round(hit[k]*100) for k in ('_SubRate','_DebuffRate','_PartsBreakRate'))
        values.append(int(s['radius']))
        lines.append(vals(values)+',')
        rows.append([s['id'],s['group'],*values])
    lines.append('};')
    with (run/'shells.csv').open('w',newline='') as f:csv.writer(f).writerows(rows)

def read(run):
    f=json.loads((run/'fsm.json').read_text())
    idle=[(t,v['CmdType'],v['StartFrame'],v['PreFrame']) for t,_,k,v,tim in f['232'][2] if t in (327,267,277)]
    assert idle==[(327,1,0,0),(267,2,0,0),(277,174,0,0)],idle
    front=[(v['CmdType'],v['StartFrame'],v['PreFrame']) for t,_,k,v,tim in f['236'][2] if t in (286,318,319)]
    assert front==[(174,35,0),(2,44,10),(1,44,10)],front
    data={i:f[str(i)] for i in nodes}
    # 4464..6 select a single hit for the shared 4461 MOT.
    for i in (4464,4465):
        data[i]=[data[i][0],[a for a in data[4461][1] if a[0]!='PlayerHitAction2']+data[i][1],data[4461][2]]
    return data
def motion(row):
    m,=[v for k,v in row[1] if k=='PlayerPlayMotion2']
    if m['v3_BankID']==0:return 2000+m['v4_MotionID']
    if m['v3_BankID']==4:return 1000+m['v4_MotionID']
    assert m['v3_BankID']==100 and (m['v5_Speed']==1 or m['v4_MotionID'] in (163,181,189,190))
    return m['v4_MotionID']
def vals(a):return '{'+','.join(str(int(x)) for x in a)+'}'
# Separate root displacement curves for the same MOT reached with and without the stick.
def variants(data):
    pairs={(motion(data[i]),variant_of(i)) for i in base_nodes}
    all_pairs={(motion(row),variant_of(i)) for i,row in data.items()}
    gait={(motion(data[i]),0) for i in walk}
    base=sorted((pairs-gait)|{(i,0) for i in (1,2,3,9)})+sorted(gait)
    v4=sorted({(motion(data[i]),variant_of(i)) for i in ground_nodes}-set(base))
    v5=sorted({(motion(data[i]),variant_of(i)) for i in pre_terrain}-set(base)-set(v4))
    return base+v4+v5+sorted(all_pairs-set(base)-set(v4)-set(v5))
def root_delta(root,acts):
    for k,v in acts:
        if k!='PlayerFsm2AccelSetFrame':continue
        assert v['_type']==1 and not any(v['_AccelResist']) and v['_Accel'][:2]==[0.,0.]
        lo,hi=v['_StartFrame'],v['_EndFrame']
        return [(x,y,z+100*v['_Accel'][2]*min(max(t-lo,0),hi-lo),w) for t,(x,y,z,w) in enumerate(root)]
    return root
def generate(run,clips,slots):
    data=read(run)
    h=json.loads((run/'hits.json').read_text())
    pairs=variants(data)
    lines=['static const unsigned lengths[]='+vals(c['frames'] for c in clips)+';',
           'static const unsigned slots[]='+vals(slots)+';','static const unsigned short index_of[4490]={'+','.join('[%d]=%d'%(i,q) for q,i in enumerate(nodes,1))+'};',
           'static const unsigned short motid[]='+vals(m for m,i in pairs)+';',
           'static const struct Move moves[]={']
    audit=[]
    requests,shapes=geometry.read(run)
    capsules=[["node","motion","RCOL row","hit ID","group","slot","GU shape","joint","x1","y1","z1","x2","y2","z2","radius","name"]]
    import struct
    timers=struct.unpack_from('<12f',(run/'playeruserdataquestcommon.user.2').read_bytes(),1088)
    read_raw=json.loads((run/"fsm.json").read_text())
    choices=selectors(read_raw)
    counters=json.loads((run/"counter.json").read_text())
    links=json.loads((run/'links.json').read_text())
    def angle(i,to):
        settings=[v for name,(t,_,events,_) in links.items() if name.startswith(str(i)+'/') and t==to
            for k,v in events if k.endswith('StateInitOption') and v['v1_Enabled']]
        if not settings:return 0
        v=settings[0]
        return 180 if v['_AngleSetType'] in (1,3) else int(v['_LimitAngle'])
    live={(i,v['_workId']) for i,(_,acts,_) in data.items() for k,v in acts
          if k=='PlayerHitAction2' and not v['_isDelete']}
    assert live=={(4080,2),(4081,1)}|{(i,0) for i in air_hits},live
    for n,expected in ((4085,{2}),(4088,{1,2}),(4090,{1})):
        assert {v['_WorkId'] for k,v in data[n][1] if k=='PlayerHitDeleteAction2' and v['_Frame']==0}==expected
    for i,(_,acts,edges) in data.items():
        mid=motion(data[i])
        idx=pairs.index((mid,variant_of(i)))
        turn=flags=0
        inv=0
        if i in unarmed and i not in (1937,1939):
            edges=[e for e in edges if e[2]=='Fsm2ConditionMotionEnd']
            acts=[]
        elif i in travel:
            acts=[(k,v) for k,v in acts if k=='PlayerFsm2EscapeMutekiTimer']
            edges=[]
        if i in (4316,4317) or 4409<=i<=4416:
            parent=4315 if i<4409 else 4267
            acts=acts+[a for a in read_raw[str(parent)][1] if a[0] in ('HammerAddCharge','SubStaminaHammer')]
        if i in (4484,4485):inv=dict(read_raw['4285'][1])['PlayerFsm2MutekiTimer']['_AddTime']
        for k,v in acts:
            if k=='AngleSpeed':turn=v['_Type']
            if k=='PlayerFsm2EscapeMutekiTimer':inv=timers[v['Type']]
            if k=='HammerAddCharge':
                assert v['frame']==0
                flags|=1
            if k=='SubStaminaHammer':flags|=2
        actions=[v for k,v in acts if k=='PlayerHitAction2']
        assert len(actions)==len(hits.get(i,[])),i
        attack=[]
        for source,j in zip(actions,hits.get(i,[]),strict=True):
            hit_id=source['_hitIndex']
            req,grp,pos,name=requests[j]
            assert req==hit_id,(i,req,hit_id)
            shape=geometry.SLOTS[grp]
            capsules.append([i,mid,j,req,grp,pos,shape,8,*shapes[grp],name])
            a=[h[j][x] for x in ('_HitStartDelay','_HitEndDelay','_BaseDamage','_BasePiyoValue','_BaseStaminaDamage')]
            x=h[j]
            a.extend([x['_HitStopTime'],round(100*x['_SubRate']),round(100*x['_DebuffRate']),round(100*x['_PartsBreakRate']),x['_HitStopType'],x['_PlayerAttackAttr'],shape,source['_workId'],int(not source['_isDelete'])])
            # HitID renewals are delays from the preceding activation. Steam
            # 193 contacts at 70,75,...,95. EndDelay runs after the last ID.
            delays=x['_HitIDUpdateDelaies']
            assert not x['_HitIdUpdateLoopNum']
            if delays:assert (j,delays) in ((49,[6]),(50,[6]),(82,[5]*5))
            start=a[0]
            for duration in [*delays,a[1]]:
                assert duration>0
                segment=[start,duration,*a[2:]]
                attack.append(vals(segment))
                audit.append([i,mid,'hit',j,*segment])
                start+=duration
        assert len(attack)<=6,(i,attack)
        gates=[]
        end=entry=stop=blend=0
        if i in walk:
            parent=read_raw[str(walk[i])][2]
            edges=[e for e in parent if e[3].get('CmdType') in (174,1,2,24,23)]+edges
        for t,kind,k,v,tim in edges:
            if kind!='state':continue
            if t in (4488,4248) and i in (4484,4485): continue
            dest=alias.get(t,t)
            start=tim[1] if tim else 0
            if k=='Fsm2ConditionMotionEnd':
                end,entry,stop,blend=dest,start,tim[0],tim[2]
                opts=[f for key,(target,f,_,_) in links.items() if key.startswith(str(i)+'/') and target==t]
                if len(opts)==1 and opts[0]&15==1:stop=0
                if i==508:
                    # Common 81 -> 80 uses an entry of 104, exactly two
                    # source cycles. GU cannot accept a frame past the clip.
                    target=pairs.index((motion(data[dest]),variant_of(dest)))
                    period=clips[target]['frames']-1
                    assert dest==509 and period==52 and entry==2*period
                    entry%=period
                if len(opts)==1 and opts[0]&15==3:
                    # Frame from the end. 71/72 would exit before every
                    # command window if '20' were an absolute cut.
                    assert i in (566,567) and stop==20
                    stop=clips[idx]['frames']-1-stop
                assert end in nodes or end==0,(i,end)
            elif k=='PlayerFsm2Command' and t==76 and i in (569,570):
                assert v['CmdType']==41 and v['_ConditionCommonEnum']==2
                assert [p[:2] for p in read_raw['76'][2] if p[1]=='state']==[[78,'state'],[49,'state']]
                assert next(p[0] for p in read_raw['49'][2] if p[1]=='start')==1118
                gates.append(vals([1118,41,v['StartFrame'],v['EndFrame'],v['PreFrame'],0,
                    next(p[4][2] for p in read_raw['76'][2] if p[0]==49),t]))
            elif k=='HammerCanCounterAttack':
                assert (i,t)==(4225,4226)
                gates.append(vals([dest,11,v['_StartFrame'],v['_EndFrame'],0,start,tim[2],t]))
            elif k=='ConditionUserVariable' and i==4226:
                assert t==329
                for c in counters:
                    gates.append(vals([dest,c['CmdType'],c['StartFrame'],c['EndFrame'],c['PreFrame'],start,tim[2],t]))
            elif k=='HammerIsHitAttack':
                gates.append(vals([dest,8,v['_StartFrame'],v['_EndFrame'],0,start,tim[2],0]))
            elif k=='HammerReleaseCharge':
                gates.append(vals([5,9,v['_StartFrame'],v['_EndFrame'],0,start,tim[2],t]))
            elif k=='Stick' and i==567 and t==232:
                gates.append(vals([2,10,v['CkFrame'],v['_CkEndFrame'],0,0,tim[2],4]))
            elif k=='Stick' and i==607 and t==843:
                gates.append(vals([843,10,v['CkFrame'],v['_CkEndFrame'],0,start,tim[2],3]))
            elif k=='Stick' and v['CmdType'] in (3,4,6,15,49):
                link={4249:4293,339:340}.get(t,dest)
                assert link in nodes,(i,t)
                gates.append(vals([link,10,v['CkFrame'],v['_CkEndFrame'],0,start,tim[2],v['CmdType']]))
            elif k=='HammerIsExitSliding' and t==4417:
                gates.append(vals([4415,12,0,0,0,start,tim[2],t]))
            elif v.get('CmdType') in (1,2,5,23,24,143,152,174) and (v['CmdType'] not in (143,152) or i in terrain_nodes):
                condition=v.get('_ConditionWpEnum',0)
                assert condition in (0,1,2)
                for target,when in choices.get(t,[(1 if t==4269 else dest,0)]):
                    assert target in nodes+[1,4,99],(i,t,target)
                    gates.append(vals([target,v['CmdType'],v['StartFrame'],v['EndFrame'],v['PreFrame'],start,tim[2],t,condition|when]))

        if i in (234,235,239): # Same clip continues on the unnamed late leaf.
            link={234:335,235:336,239:337}[i]
            roll,=[v for _,_,_,v,_ in read_raw[str(link)][2] if v.get('CmdType')==174]
            # The continuation evaluates its conditions against the same MOT.
            # Steam samples left/right F34 -> 116 F1 and back F49 -> 304 F1.
            assert (stop,entry)==((49,50) if i==239 else (34,35)) and entry>=roll['StartFrame']
            gates.append(vals([4100 if i==239 else 4059,174,entry,0,0,0,10,link]))
            # The late 11/12 and 13 motions terminate at F44 and F83
            # respectively in the local Steam capture, not the file tail.
            entry=0
            stop=83 if i==239 else 44
        for j,x in enumerate(gates):
            fields=list(map(int,x[1:-1].split(',')))
            when=fields.pop() if len(fields)==9 else 0
            dest,cmd,*_,raw=fields
            yaw=angle(i,raw) if cmd!=10 else 0
            if i in walk and not yaw and cmd!=10:yaw=angle(walk[i],raw)
            if raw in (318,319):yaw=angle(raw,267 if raw==318 else 327)
            if when&4 and raw!=319:yaw=yaw or angle(raw,328)
            gates[j]=vals([*fields,yaw,when])
            audit.append([i,mid,'edge',*fields,yaw,when])
        assert len(gates)<=10,(i,gates)
        late=angle(i,{234:335,235:336,239:337}.get(i,-1))
        audit.append([i,mid,'end',end,entry,stop,blend,flags,inv,turn,idx,slots[idx],late])
        lines.append('[%d]={%d,%d,%d,%d,%d,%d,%d,%d,%.5ff, {%s}, {%s}},'%(nodes.index(i)+1,idx,end,entry,stop,blend,flags,turn,late,inv,','.join(attack or ['{0}']),','.join(gates or ['{0}'])))
    lines.append('};')
    lines.append('enum { BANK_COUNT=%d };'%max(256,max(slots)+1))
    extra_tables(run,data,read_raw,lines)
    import silk_data
    silk_data.generate(run,data,read_raw,lines,angle,travel,walk)
    import terrain_data
    terrain_data.generate(run,data,read_raw,lines,terrain_nodes,angle)
    terrain_data.climbs(run,read_raw,lines,clips,pairs,nodes)
    (run/'clips.h').write_text('\n'.join(lines))
    with (run/'geometry.csv').open('w',newline='',encoding='utf-8-sig') as out:csv.writer(out).writerows(capsules)
    with (run/'ground.csv').open('w',newline='') as out:
        csv.writer(out).writerows(audit)

def grips(run,body,mids):
    from build_draw_mounts import MHR_MOTION_FORMAT_CODEC,weapon_hold_properties
    from math import isfinite
    p=run/'plw_hammer_100.motlist.528'
    doc=MHR_MOTION_FORMAT_CODEC.parse(p.read_bytes(),label=p.name)
    def walk_track(root):
        yield root
        for child in root.children:yield from walk_track(child)
    sizes={s.motion_id:(int(k.frame),k.value) for s in doc.slots if s.payload and s.motion_id in mids
           for seq in s.payload.value.sequences for node in walk_track(seq.clip.root)
           if node.name.endswith('PlayerWeaponScaleChangeTrack')
           for prop in node.properties if prop.name=='_WeaponScaleType' for k in prop.keys}
    assert sizes=={2:(52,'Normal'),3:(53,'Small'),9:(36,'Small'),104:(0,'Normal'),116:(0,'Normal'),124:(0,'Normal'),128:(0,'Normal')},sizes
    holds={s.motion_id:weapon_hold_properties(s.payload.value) for s in doc.slots if s.payload and s.motion_id in mids}
    hands=('L_Weapon_00','R_Weapon_00')
    for name in hands:
        bone,=(b for b in body.bones if b['name']==name)
        assert body.bones[bone['parent']]['name']==name[0]+'_Arm_03'
    poses={}
    indices=[]
    offsets=[]
    outgoing=[]
    def sample(curves,name,t):
        xyz=tuple(v*100. for v in curves[name,0].sample(t)[:3])
        q=tuple(curves[name,1].sample(t))
        values=xyz+q
        assert len(values)==7 and all(map(isfinite,values)) and abs(sum(x*x for x in q)-1)<.002
        return values
    def pose_id(joint,values):
        k=(joint,','.join('%.8ff'%v for v in values))
        return poses.setdefault(k,len(poses))
    keys=[['clip','MOT','frame','left','right','GU joint','socket']]
    for n,mid in enumerate(mids):
        if mid>=1000:
            offsets.append(0)
            continue
        info=body.motions[mid]
        assert info['fps']==60 and int(info['frames'])==info['frames']
        curves=body.curves(mid,set(hands))
        offsets.append(len(indices))
        prev=None
        for t in range(int(info['frames'])+1):
            states=tuple(next(int(k.value) for k in reversed(holds[mid][side].keys) if k.frame<=t)
                         for side in ('left','right'))
            if states==(1,1):
                joint=2
                name='GU back'
                values=(0,0,0,0,0,0,1)
            else:
                assert states in ((1,2),(2,1)),(mid,t,states)
                side=states.index(2)
                joint=(8,12)[side]
                name=hands[side]
                values=sample(curves,name,t)
            if prev!=joint and prev in (8,12):
                old=hands[0 if prev==8 else 1]
                outgoing.append((len(indices)-1,pose_id(prev,sample(curves,old,t))))
            indices.append(pose_id(joint,values))
            if joint!=prev:
                keys.append([n,mid,t,*states,joint,name])
                prev=joint
    assert len(poses)<65536
    assert [(row[1],row[2],row[5]) for row in keys[1:] if row[2] and row[1] in (2,3,9)]==[(2,10,12),(2,53,8),(3,54,2),(9,36,2)]
    with (run/'holds.csv').open('w',newline='',encoding='utf-8-sig') as out:
        csv.writer(out).writerows(keys)
    with (run/'clips.h').open('a') as out:
        out.write('\nenum { SCALE_DRAW=%u, SCALE_SHEATHE=%u, SCALE_RUN_SHEATHE=%u };\n'%tuple(sizes[i][0] for i in (2,3,9)))
        out.write('\nstatic const unsigned gripBase[]='+vals(offsets)+';\n')
        out.write('static const unsigned short grip_id[]='+vals(indices)+';\n')
        assert len(outgoing)==5
        out.write('static const struct {unsigned frame,pose;} grip_tail[]={'+','.join(vals(pair) for pair in outgoing)+'};\n')
        out.write('static const struct {unsigned joint;float v[7];} grip[]={\n')
        for joint,pose in poses:out.write('{%d,{%s}},\n'%(joint,pose))
        out.write('};\n')
        a,b=json.loads((run/'charge.json').read_text())[0]
        out.write('enum { LEVEL2=%d, LEVEL3=%d };\n'%(a,b))
    print('Grip',len(mids),'clips,',len(poses),'poses,',len(keys)-1,'hold keys')
