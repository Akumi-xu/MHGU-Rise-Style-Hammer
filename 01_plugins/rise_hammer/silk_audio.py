"""Extract the shared wire and scroll events used by Hammer's actual MOTs."""
import struct
from pathlib import Path
import ground

def shared(run,source,fs,dump,pak,media):
    bank='pl_wire_action'
    names=['sound/asset/pl/pl_com/eventlist/pl_wire_action.wel.11']
    names+=['sound/wwise/'+s+'.bnk.2.nsw' for s in
            (bank,bank+'_media',bank+'_khk_media','buff','buff_khk_media')]
    missing=[v for v in names if not (source/Path(v).name).is_file()]
    if missing:
        for name,b in dump(pak.parent,missing).items():(source/Path(name).name).write_bytes(b)
    graphs={k:fs.graph(source,run,k) for k in (bank,'buff')}
    for k in (bank,bank+'_khk','buff_khk'):
        media.update(fs.bank_media((source/(k+'_media.bnk.2.nsw')).read_bytes()))
    buf=(source/'pl_wire_action.wel.11').read_bytes()
    wel=[struct.unpack_from('<II',buf,j) for j in range(516,len(buf),62)]
    by={t:i for i,(t,_) in enumerate(wel)}
    mids={m for m,v in ground.variants(ground.read(run))}
    cues=[]
    for offset,p in [(0,run/'plw_hammer_100.motlist.528'),(1000,source/'plc_wire_004.motlist.528')]:
        doc=fs.codec.parse(p.read_bytes(),label=p.name)
        for s in doc.slots:
            mid=offset+s.motion_id
            if not s.payload or mid not in mids:continue
            for seq in s.payload.value.sequences:
                for node in fs.nodes(seq.clip.root):
                    for prop in node.properties:
                        if prop.name not in ('_TriggerId','_StopTriggerId'):continue
                        for ki,k in enumerate(prop.keys):
                            if k.value not in by:continue
                            j=by[k.value]
                            if node.name.endswith('SoundLoopTriggerTracks'):
                                assert len(prop.keys)==2 and j in (30,31)
                                if (ki==0)!=(j==31):continue
                            assert j in (9,15,26,30,31,32) and int(k.frame)==k.frame
                            cues.append((mid,int(k.frame),200+j,*wel[j]))
    assert {(m,f,j) for m,f,j,*_ in cues if m<1000}=={
        (161,19,209),(170,24,209),(172,2,232),(177,12,209),(177,52,232),(194,14,209),(194,27,232)}
    # Keep the weapon's existing request ordinals. 224 is wire recovery,
    # 300 is the independent buff entry event used by CB on a scroll swap.
    assert wel[24][1]==1546253860
    events={200+j:wel[j][1] for j in (9,15,26,30,31,32,24)}
    events[300]=826545896
    return cues,events,{j:graphs['buff' if j==300 else bank] for j in events}
