"""Compile Hammer's own local MOT sound keys into a private GU request bank."""
from pathlib import Path
import csv,json,struct,sys
import ground
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent/'rise_switch_axe'))
import feedback_source as fs
from build_weapon_audio import RISE_PAK,read_dump
from stage_cb_source_audio import loop_bounds
from stage_cb_audio_balance import WAVE_TYPE,native_loop_wave,samples,linear,short_rms,peak
RESOURCE=r'sound\se\forge\rise_hammer\snd_hm'
NAME='pl_wp_ham_'
PREFIX='sound/asset/pl/pl_wp/ham/eventlist/'+NAME
MEDIA=['com','com_khk','epv','epv_khk','oneoff_110']
def load_audio(run):
    dest=run/'assets'
    dest.mkdir(exist_ok=True)
    paths=[PREFIX+kind+'.wel.11' for kind in ('com','epvsp')]
    paths+=['sound/wwise/'+bank+'.bnk.2.nsw' for bank in ['init',NAME+'com']+[NAME+m+'_media' for m in MEDIA]]
    missing=[p for p in paths if not (dest/Path(p).name).exists()]
    if missing:
        for p,b in read_dump(RISE_PAK.parent,missing).items():(dest/Path(p).name).write_bytes(b)
    media={w:b for m in MEDIA for w,b in fs.bank_media((dest/(NAME+m+'_media.bnk.2.nsw')).read_bytes()).items()}
    return dest,media,fs.graph(dest,run,NAME+'com'),fs.graph(dest,run,'init')
def wel(src,kind):
    data=(src/(NAME+kind+'.wel.11')).read_bytes()
    if (len(data)-516)%62:raise ValueError(kind)
    return [struct.unpack_from('<II',data,i) for i in range(516,len(data),62)]
def write(run,name,rows):
    with (run/name).open('w',newline='',encoding='utf-8-sig') as out:csv.writer(out).writerows(rows)
def schedule(run,common):
    mids={m for m,i in ground.variants(ground.read(run))}
    keys={trigger:i for i,(trigger,event) in enumerate(common)}
    p=run/'plw_hammer_100.motlist.528'
    doc=fs.codec.parse(p.read_bytes(),label=p.name)
    cues=[]
    for s in doc.slots:
        mid=s.motion_id
        if not s.payload or mid not in mids:continue
        for seq in s.payload.value.sequences:
            for n in fs.nodes(seq.clip.root):
                for prop in n.properties:
                    if prop.name not in ('_TriggerId','_StopTriggerId'):continue
                    for ki,k in enumerate(prop.keys):
                        if k.value not in keys:continue
                        idx=keys[k.value]
                        if n.name.endswith('SoundLoopTriggerTracks'):
                            assert len(prop.keys)==2 and idx in (4,24)
                            if (ki==0)!=(idx==24):continue
                        assert int(k.frame)==k.frame and idx in (0,3,4,6,7,9,10,13,14,15,16,20,21,22,23,24),(mid,idx)
                        cues.append((mid,int(k.frame),idx,k.value,common[idx][1]))
    return sorted(cues)
# Reserve headroom for GU's hit result and the independent simultaneous layers.
LEVELS={3:(-20,-8),6:(-17,-7),7:(-26,-12),9:(-21,-9),13:(-16,-6),14:(-18,-7),
        15:(-25,-11),16:(-24,-10),20:(-25,-11),21:(-21,-9),22:(-20,-9),23:(-18,-7),24:(-27,-13),
        103:(-20,-9),108:(-20,-8),104:(-19,-8),109:(-23,-10),102:(-22,-10),110:(-18,-7),114:(-19,-8),
        209:(-23,-9),215:(-24,-10),226:(-23,-9),230:(-23,-9),231:(-32,-14),232:(-24,-10),
        224:(-24,-10),300:(-22,-9)}
# Live trace via.wwise.WwiseContainer.trigger(UInt32,GameObject).
# Rows are (normal, Strength), then the three charge / release stages.
# WEL trigger IDs remain distinct even when the event and sample coincide.
EPV=((3,8,4),(19,11,5),(9,15,2),(18,12,17))
def build(run):
    src,media,db,init=load_audio(run)
    common=wel(src,'com')
    extra=wel(src,'epvsp')
    cues=schedule(run,common)
    selected=sorted({j for m,f,j,t,e in cues}-{4})
    paths={j:common[j][1] for j in selected if j not in (0,10)}
    labels={};epv=[]
    for row in EPV:
        for idx in row:
            t,e=extra[idx]
            labels.setdefault(e,100+idx)
            paths[labels[e]]=e
    if len(labels)!=5:raise ValueError('unexpected Hammer EPV aliases')
    # 16 successful counters in the hm4w1 trace. The request is sent
    # between MOT 174 frames 1 and 2. It is absent on every missed 173.
    counter_trigger,counter_event=extra[10]
    assert (counter_trigger,counter_event)==(3145147786,2418153027)
    paths[110]=counter_event
    # Append new weapon layers after v0.4 to keep old voice and EPV requests stable.
    for j in (0,10):paths[j]=common[j][1]
    burst_trigger,burst_event=extra[14]
    assert (burst_trigger,burst_event)==(3801887693,2612557863)
    paths[114]=burst_event
    import silk_audio
    shared,tags,foreign=silk_audio.shared(run,src,fs,read_dump,RISE_PAK,media)
    paths.update(tags)
    cues=sorted(cues+shared)
    write(run,'keys.csv',[('MOT','frame','WEL','trigger','event'),*cues])
    ids={};layout={};pitch={};voices=[]
    for idx,e in paths.items():
        start=len(layout)
        graph=foreign.get(idx,db)
        for leaf in fs.leaves(graph,e):
            wem,=fs.fields(graph[leaf],'sourceID')
            mix=fs.hierarchy(graph,init,leaf)
            gain=min(0.,mix['actor_db']+mix['bus_db'])-2
            cents=mix['pitch_cents']
            assert wem in media and (wem not in pitch or pitch[wem]==cents)
            pitch[wem]=cents
            i=len(layout)
            layout[i]=[(wem,gain)]
            voices.append([i,idx,e,wem,gain,cents])
        ids[idx]=(start,len(layout)-start)
        if idx>=100 and len(layout)-start!=1:raise ValueError(('EPV topology',idx))
    requests=[]
    for j,row in enumerate(EPV):
        line=[]
        for k,idx in enumerate(row):
            t,e=extra[idx]
            request=ids[labels[e]][0]
            line.append(request)
            epv.append(['charge' if j<2 else 'release',j%2,k+1,idx,t,e,request])
        requests.append(line)
    epv.append(['water',-1,0,10,counter_trigger,counter_event,ids[110][0]])
    epv.append(['burst',-1,0,14,burst_trigger,burst_event,ids[114][0]])
    write(run,'epv.csv',[('use','strength','level','WEL','trigger','event','request'),*epv])
    raw=run/'hammer_requests.arc'
    fs.write_audio(raw,media,fs.GU,run,events=layout,resource=RESOURCE,pitch_by_wem=pitch,first_key=36,downmix_channels=1)
    blob=raw.read_bytes()
    members=fs.entries(blob)
    key=RESOURCE.replace('\\','/'),fs.REQUEST_TYPE
    flags,req=members[key]
    req=bytearray(req)
    levels=[];loops={}
    for i,idx,e,wem,gain,cents in voices:
        wavekey='sound/se/forge/rise_hammer/wav/w'+str(wem),WAVE_TYPE
        wf,wave=members[wavekey]
        if idx in (24,231):
            bounds=loops[idx]=loop_bounds(media[wem])
            wave,_=native_loop_wave(wave,run/(str(wem)+'.wav'),bounds)
            members[wavekey]=(wf&0xc0000000|len(wave),wave)
        pcm=samples(wave)
        target,ceiling=LEVELS.get(idx,(-19.,-8.))
        before=short_rms(pcm*linear(gain))
        adjust=min(target-short_rms(pcm),ceiling-peak(pcm))
        struct.pack_into('<2f',req,52+132*i+36,adjust,adjust)
        levels.append([i,idx,e,wem,cents,gain,round(before,2),round(adjust,2),round(short_rms(pcm)+adjust,2),round(peak(pcm)+adjust,2)])
    # The same waves also play on attacks. Clone just the request rows
    # for handling sounds, keeping the original WEM, pitch and random set.
    tuned={}
    for idx,motions,boosts in (
        (9,(2,),(2,)),
        (15,(10,11,12,13,141,157,303,314,615,616,617,618),(2,2)),
        (16,(141,142,158,159,160,314,323),(1,1)),
        (20,(142,157,158,159,160,300,314),(2,1)),
    ):
        first,size=ids[idx]
        assert size==len(boosts)
        for mot in motions:tuned[mot,idx]=(len(levels),size)
        for source,boost in enumerate(boosts,first):
            n=len(levels)
            row=levels[source].copy()
            row[0]=n
            for col in (7,8,9):row[col]=round(row[col]+boost,2)
            assert row[9]<=-8
            pos=52+132*source
            clone=req[pos:pos+132]
            struct.pack_into('<H',clone,0,n)
            gain=struct.unpack_from('<f',clone,36)[0]+boost
            struct.pack_into('<2f',clone,36,gain,gain)
            tail=52+132*n
            req[tail:tail]=clone
            levels.append(row)
    write(run,'voices.csv',[('request','WEL','event','WEM','cents','initial_db','initial_80ms','gain_db','80ms_dbfs','peak_dbfs'),*levels])
    # A type 2 row terminates only this actor's own looping charge key.
    count=len(levels)
    directory=52+132*count
    for n,idx in enumerate((24,231)):
        begin=52+132*ids[idx][0]
        stop=req[begin:begin+132]
        struct.pack_into('<H',stop,0,count+n)
        stop[8]=2
        req[directory:directory]=stop
        directory+=132
    struct.pack_into('<I',req,8,count+2)
    struct.pack_into('<I',req,directory,directory+4)
    end=(directory+len(RESOURCE)+5+15)&~15
    struct.pack_into('<5I',req,32,directory,end,end,end,end)
    members[key]=((flags&0xc0000000)|end,bytes(req[:end]).ljust(end,b'\0'))
    dest=run/'RiseHammer/romfs/nativeNX/arc/forge/rise_hammer_audio.arc'
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_bytes(fs.repack(blob,members))
    ids[4]=(count,1)
    with (run/'sound.h').open('w') as out:
        print('enum { HM_STOP=%u, HM_LOOP=%u, HM_WATER=%u, HM_BURST=%u };'%(count,ids[24][0],ids[110][0],ids[114][0]),file=out)
        print('enum { HM_HANG=%u, HM_HANG_TAIL=%u, HM_ACCEPT=%u, HM_RETURN=%u, HM_HANG_STOP=%u };'%(
            ids[231][0],ids[230][0],ids[300][0],ids[224][0],count+1),file=out)
        print('static const unsigned char epv[4][3]={'+','.join(ground.vals(rec) for rec in requests)+'};',file=out)
        print('static const struct SoundKey sound_keys[]={',file=out)
        for mid,f,j,t,e in cues:print('{%s,%s,%s,%s},'%(mid,f,*tuned.get((mid,j),ids[j])),file=out)
        print('};',file=out)
    print(len(cues),'keys',count,'voices, charge and wire loops',loops)
if __name__=='__main__':
    run=Path(sys.argv[1]).resolve()
    if run.parent!=ROOT/'02_build/latest/runs' or not (run/'.mhgu-task').exists():raise ValueError(run)
    build(run)
