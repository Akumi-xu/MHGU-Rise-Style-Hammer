"""Resolve the Hammer method entries on the local 16.0.1 Switch main.

TDB71 names and declaring types come from the unmodified metadata table.
The NSO's type registration array gives a separate list of methods *per
type*. A single linear method-ID delta would also walk vtables and aliases.
Only numeric offsets and the requested names are emitted.
"""
from pathlib import Path
import csv,struct,sys
import lz4.block
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'.tools/mhrise-recomp/v1.0.137/tools'))
from query_tdb import TDB71
MAIN=ROOT/'04_assets/MHRS_dump/0100B04011742000/exefs/main'
# Only 0100B04011742000 / 16.0.1. No pointers to the Steam runtime.
FIRST,END=0xd3c5610,0xd83f510
# PlayerBase and three types from its secondary registration block.
# Unlike the primary array the secondary records are 56 bytes apart.
SECONDARY={153593:0xd8d21f0,70719:0xd8d2228,196815:0xd8d2b90,229533:0xd8d2ca8}
CASES=(
    366644,366648,366663,366665,366667,366669,366671,366672,382666,531089,778818,
    855706,855716,855720,857578,857580,857582,857584,857586,857588,
    193485,193504,855098,855099,856954,856955,856957,856958,857351,857590,857592,857594,857988,
    854694,854695,854763,854765,856960,856961,856968,856969,856970,856972,857570,
    391027,580986,580987,580988,580990,581082,581191,580288,580289,580290,
    857049,857050,857051,857052,857053)
def resolve(indices=CASES,literals=None):
    raw=MAIN.read_bytes()
    if raw[:4]!=b'NSO0':raise ValueError('Switch main')
    flags=struct.unpack_from('<I',raw,12)[0]
    def segment(i):
        f,base,size=struct.unpack_from('<III',raw,16+i*16)
        n=struct.unpack_from('<I',raw,96+i*4)[0]
        block=raw[f:f+n]
        data=lz4.block.decompress(block,uncompressed_size=size) if flags&(1<<i) else block
        if len(data)!=size:raise ValueError('truncated NSO')
        return base,data
    rb,ro=segment(1)
    db,data=segment(2)
    if (rb,db)!=(0x7d3b000,0xc5b7000):raise ValueError('different NSO layout')
    tab=memoryview(data)[data.index(TDB71):]
    ntypes,nmethods=struct.unpack_from('<II',tab,12)
    if (ntypes,nmethods)!=(244484,1504046):raise ValueError('different Switch TDB71')
    types,impls,methods,method_impls=struct.unpack_from('<4Q',tab,0x60)
    pool=struct.unpack_from('<Q',tab,0xd0)[0]
    def name(offset):
        start=pool+offset
        return bytes(tab[start:start+400]).split(b'\0',1)[0].decode('utf8')
    offset=(0x8aeaca8-rb-16)%24
    rel=np.frombuffer(ro,dtype='<u8',offset=offset,count=(len(ro)-offset)//24*3).reshape((-1,3))
    rel=rel[(rel[:,1]==0x403)&(rel[:,0]>=0xc7c4148)&(rel[:,0]<max(SECONDARY.values())+56)]
    slots=rel[:,0].copy()
    if not np.all(slots[1:]>slots[:-1]):raise ValueError('unexpected RELA order')
    def pointer(slot):
        k=np.searchsorted(slots,slot)
        if k>=len(slots) or slots[k]!=slot:raise ValueError('missing method relocation')
        return int(rel[k,2])
    if literals is not None:
        fields,field_impls=struct.unpack_from('<2Q',tab,0x80)
        defaults=struct.unpack_from('<Q',tab,0xb8)[0]
        values=struct.unpack_from('<Q',tab,0xd8)[0]
        for t,enum,expected in (
            (109605,'CommandFsm',{41:'WireEscape',143:'AtkNeutralX',152:'SlidingJump',174:'AtkR1On',196:'WireUtsusemi'}),
            (122807,'CommandConditionCommon',{2:'CmnHunterWireNotEmpty'}),
            (104154,'AngleSetType',{3:'NowLeverToAngle',16:'NowAngleToTarget'})):
            start=struct.unpack_from('<Q',tab,types+t*72+32)[0]>>44
            for ordinal,field in expected.items():
                word=struct.unpack_from('<Q',tab,fields+8*(start+1+ordinal))[0]
                index=(word>>19)&0x3ffff
                flags,bits,label=struct.unpack_from('<3I',tab,field_impls+12*index)
                default=(bits>>26)|((label>>28)<<6)
                value=struct.unpack_from('<i',tab,values+struct.unpack_from('<I',tab,defaults+4*default)[0])[0]
                if (word&0x7ffff,flags,name(label&0xffffff),value)!=(t,0xac0000,field,ordinal):
                    raise ValueError(('unexpected enum',t,field))
                literals.append((t,enum,index,field,value))
    records=np.frombuffer(data,dtype='<u4',offset=FIRST-db,count=(END-FIRST)//4).reshape((-1,10))
    by_type={int(row[2]):i for i,row in enumerate(records)}
    if len(records)!=len(by_type):raise ValueError('ambiguous type record')
    for m in indices:
        if not 0<m<nmethods:raise ValueError(m)
        owner,method=struct.unpack_from('<II',tab,methods+12*m)
        t=owner&0x7ffff
        type_row=types+72*t
        ids,links=struct.unpack_from('<2Q',tab,type_row)
        parent=(ids>>38)&0x7ffff
        if (ids&0x7ffff)!=t or parent!=(153593 if t==174655 else 0):raise ValueError('unexpected owner')
        desc=impls+((links>>38)&0x3ffff)*48
        typename,ns=map(name,struct.unpack_from('<II',tab,desc))
        if t==174655:
            if typename!='StepClimbData':raise ValueError('step data mismatch')
            typename='PlayerBase.'+typename
            ns='snow.player'
        func=name(struct.unpack_from('<I',tab,method_impls+12*(method&0x7ffff)+8)[0])
        first=(struct.unpack_from('<Q',tab,type_row+32)[0]>>22)&0x3fffff
        count=struct.unpack_from('<H',tab,desc+24)[0]
        record=SECONDARY[t] if t in SECONDARY else FIRST+40*by_type[t]
        regtype,_,_,registered=struct.unpack_from('<4I',data,record-db+8)
        if t!=regtype or count!=registered or not first<=m<first+count:raise ValueError('method range')
        address=pointer(pointer(record+32)+8*(m-first))
        if address<0x400 or address>=rb or address%4:raise ValueError('missing native code')
        yield (t,ns+'.'+typename,first,count,m,func,hex(address))

if __name__=='__main__':
    run=Path(sys.argv[1]).resolve()
    if run.parent!=ROOT/'02_build/latest/runs' or not (run/'.mhgu-task').is_file():raise ValueError(run)
    enums=[('typeIndex','enum','impl','name','value')]
    rows=list(resolve(literals=enums))
    with (run/'switch_enums.csv').open('w',encoding='utf-8-sig',newline='') as f:csv.writer(f).writerows(enums)
    if rows[0][-1]!='0x54c94ec':raise ValueError('unexpected addChargeTime location')
    with (run/'switch_methods.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow('typeIndex type first count methodIndex method NSO'.split())
        w.writerows(rows)
    print('Switch method entries',len(rows))
