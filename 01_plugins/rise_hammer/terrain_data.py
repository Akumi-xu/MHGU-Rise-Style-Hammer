"""Compile the Hammer terrain branches from the local FSM and common user data."""
from math import radians,sin
import csv,sys

def generate(run,data,raw,lines,nodes,angle):
    def acts(i):return dict(raw[str(i)][1])
    def edge(i,t):
        link,=[e for e in raw[str(i)][2] if e[0]==t and e[1]=='state']
        return link
    def row(v):return '{'+','.join(str(int(x)) for x in v)+'}'
    def floats(v):return '{'+','.join('%.8ff'%x for x in v)+'}'
    from pathlib import Path
    hm=Path(__file__).resolve().parent
    sys.path.insert(0,str(hm.parent/'hbg_mobile_repair/rise_audio_source_20261115'))
    # This version of the shared RSZ reader calls the inline Float4 a Vec4.
    from inspect_rise_fsm import parse_rsz,META
    schemas={k:dict(v,fields=[dict(q,type='Vec4') if q['type']=='Float4' else q for q in v['fields']])for k,v in META.items()}
    src=(run/'playeruserdataquestcommon.user.2').read_bytes()
    entries,_=parse_rsz(src,src.index(b'RSZ\0'),schemas=schemas)
    common,=[e['fields'] for e in entries if e['type']=='snow.player.PlayerUserDataQuestCommon']
    rows=[]
    for k,v in common.items():
        if k.startswith('_Sliding'):
            rows.append((k,v))
            lines.append('static const float slope%s=%.8ff;'%(k[8:],v))
    for k in ('Start','End'):
        lines.append('static const float slopeSin%s=%.9ff;'%(k,sin(radians(common['_Sliding'+k+'Angle']))))
    with (run/'terrain_user.csv').open('w',newline='') as f:csv.writer(f).writerows([('field','value'),*rows])
    # Dynamic lookup uses index_of. Slot 0 is a sentinel, never a node.
    rates=[0]+[acts(i)['PlayerPlayMotion2']['v5_Speed'] if i in nodes else 0 for i in data]
    lines.append('static const float terrain_rate[]='+floats(rates)+';')
    lines.append('static const unsigned char terrain_node[]='+row([0,*[i in nodes for i in data]])+';')
    for i in (161,507,508,511,570,598):
        a=acts(i)['CountJumpTimer']
        lines.append('enum { FALL%d_MID=%d, FALL%d_BIG=%d };'%(i,a['_MiddleStartTime'],i,a['_LargeStartTime']))
    assert acts(598)['CountJumpTimer']==acts(570)['CountJumpTimer']
    assert acts(511)['CountJumpTimer']==acts(508)['CountJumpTimer']==acts(507)['CountJumpTimer']
    for i in (161,160,507,508,509,511,512,513):
        link=edge(i,31)
        assert link[3]['CmdType']==1 and link[4]==[0.,0.,10.]
    for i in (4329,4330,4331):
        assert 'SlidingAddSpeed' in acts(i) and 'SlidingIgnoreChangeMotionSpeed' in acts(i)
        assert acts(i)['SlidingResetSpeed']['_Timing']==1
    for i,t,charge in ((570,574,575),(598,599,601)):
        assert edge(i,t)[2]=='IsGround'
        assert edge(i,charge)[3]['CmdType']==174 and edge(i,charge+1)[3]['CmdType']==2
    for i,m in ((574,[573,582]),(599,[610,605]),(163,[1967,1940,1938]),(522,[1967,1940,1938])):
        assert [p[0] for p in raw[str(i)][2] if p[1]=='state'][:len(m)]==m
    for i,m in ((575,4257),(576,343),(601,4257),(602,343),(162,343),(166,4257),(515,343),(517,4257),
                (343,275),(4257,4261),(320,277),(594,579),(595,843),(596,232),(591,232),(592,843),(593,580),
                (616,232),(617,607),(618,232),(619,608),(620,843),(621,843)):
        assert edge(i,m)
    for i in (4419,4420):
        q=4426 if i==4419 else 4422
        for t,l,k,v,L in raw[str(q)][2]:
            if l=='state':assert v.get('_ChargeLevel',2)==acts(t)['HammerSetImpactPullsShellInfo']['_ShellLv']
    assert [edge(4421,t)[3].get('_ChargeLevel',0) for t in (346,4470,4469)]==[0,1,2]
    for i in (4409,4410,4411,4412,4413,4414,4415,4416):
        assert raw[str(i)][0].startswith(raw['4267'][0]+'.')
    assert edge(4414,4329)[3]['CmdType']==152
    assert edge(4414,4417)[2]=='HammerIsExitSliding'
    for i in (4320,4331):
        a=edge(i,4414)[3]
        assert a['_StartFrame']==0 and a['_EndFrame']==10
    lines.append('enum {SLIDE_LAND_END=%d};'%a['_EndFrame'])
    for i in (4329,4420):
        a=acts(i)['PlayerFsm2AccelSetFrame' if i==4420 else 'PlayerFsm2AccelVariableSetSpeed']
        prefix='_' if i==4420 else ''
        lines.append('static const float jump%d[]='%i+floats([v*100 for v in
             (*a[prefix+'Accel'][1:],a[prefix+'AccelResist'][1])])+';')
    lines.append('static const struct StepTime {unsigned start,end,stand;} step_time[]={')
    for i in (566,567,568,4311,4313,4315):
        a=acts(i)['StepClimbMove']
        lines.append(row([a['mDansa'+s+'Frame']for s in ('Start','End','StandStart')])+',')
    lines.append('};')
    rows=[('node','mot','speed','to','condition','cmd','start','end','pre','cut','entry','blend','angle','path')]
    for i in (*nodes,243,244,574,575,576,573,582,599,605,610,601,602,4320,4267,4268,4421,4417,4326,163,522,344,4132,4097,4099,4452,4290):
        name,aa,ee=raw[str(i)]
        m=dict(aa).get('PlayerPlayMotion2',{})
        for t,l,k,v,L in ee:
            if l=='child':continue
            rows.append((i,m.get('v4_MotionID',''),m.get('v5_Speed',''),t,k or l,v.get('CmdType',''),
                v.get('StartFrame',v.get('_StartFrame',v.get('CkFrame',''))),v.get('EndFrame',v.get('_EndFrame',v.get('_CkEndFrame',''))),
                v.get('PreFrame',''),*(L or ('','','')),angle(i,t),name))
    with (run/'terrain.csv').open('w',newline='',encoding='utf-8-sig') as f:csv.writer(f).writerows(rows)

def climbs(run,raw,lines,clips,pairs,ids):
    # The same 16.0.1 Switch image as in switch_methods.py. 4224cb0
    # checks [world.y + minimum, world.y + minimum + span]. The tables
    # are populated by PlayerBase..cctor (4231b94) and 75f240.
    from pathlib import Path
    import struct
    import lz4.block
    sys.path.insert(0,str(Path(__file__).parent/'原作采集'))
    from switch_methods import MAIN
    image=MAIN.read_bytes()
    def segment(i):
        f,base,n=struct.unpack_from('<III',image,16+16*i)
        size=struct.unpack_from('<I',image,96+i*4)[0]
        block=image[f:f+size]
        return base,lz4.block.decompress(block,uncompressed_size=n) if image[12]&(1<<i) else block
    db,data=segment(2)
    if db!=0xc5b7000:raise ValueError('unverified StepClimbMove build')
    steps=struct.unpack_from('<18f',data,0xd9b39f9-db)
    heights=struct.unpack_from('<9f',data,0xd9ac610+0x48d4-db)
    assert [round(f*100) for f in steps[:6]]==[30,150,180,100,280,22] and heights[:3]==(1.,2.,3.)
    lines.append('static const float step_band[3][2]={'+','.join('{%d,%d}'%(round(100*lo),round(100*(lo+w)))for lo,w in zip(steps[:6:2],steps[1:6:2]))+'};')
    hand={233:[843],248:[1931,1934,1935,1936],236:[236],340:[340],2982:[2982]}
    charge={286:[4092,4093,4094],4279:[4447,4448,4449],4269:[4269],4290:[4290],4291:[4291],4293:[4293],4416:[4416]}
    def leaf(dest):
        while True:
            link=[j for j,t,*_ in raw[str(dest)][2] if t=='start']
            if not link:return dest
            dest,=link
    rows=[['source','active','order','stick','target','mot','start','end','stand','min_cm','max_cm','mot_cm']]
    lines.append('static const unsigned short step_from[sizeof moves/sizeof *moves][3]={')
    for src,acts in {**hand,**charge}.items():
        links=[(j,o,l)for j,t,c,o,l in raw[str(src)][2] if t=='state' and c=='Stick' and o.get('CmdType') in (28,29,30)]
        assert sorted(o['CmdType'] for j,o,l in links)==[28,29,30]
        order=[]
        for j,o,l in links:
            assert l==[0.,0.,10.] and o['CkFrame']==0 and o['_CkEndFrame']==999
            index=o['CmdType']-28
            choice=index+(3 if src in charge else 0)
            dest=leaf(j)
            assert dest==(566,567,816,4311,4313,4316)[choice]
            root=568 if dest==816 else 4315 if dest==4316 else dest
            cond=dict(raw[str(root)][1])['StepClimbMove']
            assert cond['_climpType']==index
            order.append(choice+1)
            lo,sz=steps[2*index:2*index+2]
            rows.append([src,' '.join(map(str,acts)),len(order),o['CmdType'],dest,(71,72,73,121,122,73)[choice],
                  *(int(cond['mDansa'+s+'Frame'])for s in ('Start','End','StandStart')),
                  round(lo*100),round((lo+sz)*100),int(100*heights[index])])
        for i in acts:
            lines.append('[%d]={%s},'%(ids.index(i)+1,','.join(map(str,order))))
    lines.append('};')
    lines.append('static const unsigned short step_pose[6][76]={')
    for i,mid in enumerate((71,72,73,121,122,73)):
        clip=clips[pairs.index((mid,0))]
        q=clip['step_height']
        assert len(q)<=75 and abs(q[-1]-100*heights[i%3])<.1 and min(q)>-.01
        # A compact, normalized sample at each original 60 Hz frame.
        lines.append('{'+','.join(map(str,[len(q)-1]+[round(z/q[-1]*10000)for z in q]))+'},')
    lines.append('};')
    with (run/'step_windows.csv').open('w',newline='') as f:csv.writer(f).writerows(rows)
