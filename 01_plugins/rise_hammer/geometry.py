"""Check the native sphere and convert the Hammer capsules, including the moving weapon joint. Preserve all GU entries."""
import struct,zlib

SLOTS={0:0,4:16,5:17,2:18,3:19,6:20,1:21}
def samples(run,body,base):
    # Group 1 is local to L_Weapon_00, not L_Arm_03. Bake the animated
    # transform relative to the hand for each relevant contact frame.
    poses=[]
    with (run/'clips.h').open('a') as f:
        for mid,lo,hi in ((155,0,25),(163,28,35),(178,2,65),(190,8,19),(192,6,19)):
            curves=body.curves(mid,{'L_Weapon_00'})
            print('enum { SHAPE%d=%d };'%(mid,21+len(poses)),file=f)
            for t in range(lo,hi+1):
                x,y,z=curves['L_Weapon_00',0].sample(t)[:3]
                a,b,c,w=curves['L_Weapon_00',1].sample(t)
                def point(u,v,r):
                    i,j,k=2*(b*r-c*v),2*(c*u-a*r),2*(a*v-b*u)
                    return (100*x+u+w*i+b*k-c*j,100*y+v+w*j+c*i-a*k,100*z+r+w*k+a*j-b*i)
                poses.append((*point(*base[:3]),*point(*base[3:6]),base[6]))
    return poses
def read(run):
    b=(run/'hammer.rcol.20').read_bytes()
    groups,_,req=struct.unpack_from('<3Q',b,48)
    n,=struct.unpack_from('<I',b,16)
    if b[:4]!=b'RCOL' or n!=84:raise ValueError('Hammer collision request layout')
    def name(p):return b[p:p+128].decode('utf-16le',errors='ignore').split(chr(0))[0]
    requests=[struct.unpack_from('<4IQ',b,req+48*i) for i in range(n)]
    shapes={}
    for g,slot in SLOTS.items():
        count,_,at=struct.unpack_from('<IIQ',b,groups+80*g+32)
        joints=[name(q) for q in struct.unpack_from('<QQ',b,at+48)]
        if count!=1 or joints!=['L_Weapon_00' if g==1 else 'L_Arm_03']*2 or struct.unpack_from('<I',b,at+72)[0]!=4:
            raise ValueError(('Hammer capsule',g,count,joints))
        x,y,z,_,u,v,w,_,radius=struct.unpack_from('<9f',b,at+80)
        shapes[g]=tuple(round(q*100,4) for q in (x,y,z,u,v,w,radius))
    return [(i,g,pos,name(p)) for i,g,pos,_,p in requests],shapes

def append(run,out,arc,raw,entries,body):
    _,shapes=read(run)
    ent,=[e for e in entries if e['name'].replace(chr(92),'/')=='player/hit/pl_we02_hitsize']
    b=arc.unpack_one(raw,ent)[0]
    if b[:4]!=b'HTS\0' or len(b)!=960 or struct.unpack_from('<I',b,8)[0]!=16:
        raise ValueError('GU Hammer HTS')
    def record(g):
        x,y,z,u,v,w,radius=g
        return struct.pack('<4H10f',8,8,1,0,0,radius,x,y,z,0,u,v,w,0)
    if b[144:192]!=record(shapes[0]):raise ValueError('GU Hammer basic shape')
    if (struct.unpack_from('<2I',b,128)!=(1,864) or
            struct.unpack_from('<4H10f',b,864)!=(255,0,0,0,0,100,0,0,50,0,0,0,0,0)):
        raise ValueError('Unexpected native sphere in w02 HTS slot 14')
    ext=[shapes[g] for g in (4,5,2,3,6)]+samples(run,body,shapes[1])
    delta=len(ext)*8
    result=bytearray(b[:144]+bytes(delta)+b[144:])
    struct.pack_into('<I',result,8,16+len(ext))
    for i in range(16):
        p=20+8*i
        struct.pack_into('<I',result,p,delta+struct.unpack_from('<I',b,p)[0])
    for idx,g in enumerate(ext,16):
        struct.pack_into('<II',result,16+8*idx,1,len(result))
        result.extend(record(g))
    with (run/'clips.h').open('a') as f:
        print('enum { HTS_LEN=%d, HTS_COUNT=%d, HTS_SHIFT=%d };'%(len(result),16+len(ext),delta),file=f)
    blob=zlib.compress(result,9)
    out.extend(bytes(-len(out)%16))
    struct.pack_into('<III',out,12+80*ent['index']+68,len(blob),ent['flags']|len(result),len(out))
    out.extend(blob)

