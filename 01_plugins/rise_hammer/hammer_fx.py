"""Private GU Hammer lights. Build from the user's GU dump with CB tools."""
import sys,struct,math
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'rise_charge_blade'))
from rebuild_gu_vfx import NATIVE_ARC,entries,EFX,PEL,EAN,TEX,pel_groups,load_mask,sprite
from build_wire_fx import glow_effect
from gu_capacitor import _taper
from polish_fx import put,finish,tex,rgba,stationary_card
from rebuild_gu_vfx import dependency_closure

def build(out):
    hm=entries((NATIVE_ARC/'shell/pl/w02.arc').read_bytes())
    common=entries((NATIVE_ARC/'shell/pl/com.arc').read_bytes())
    pel=hm['effect/pel/pl/w02_000',PEL][1]
    # CB world-position template. W02 row 500 instead expects a GU contact.
    source=entries((NATIVE_ARC/'shell/pl/w07.arc').read_bytes())
    row=next(r for r in pel_groups(source['effect/pel/pl/w07_800',PEL][1])[2] if r['uid']==800)
    payload=bytearray(row['raw'][row['payload']:])
    struct.pack_into('<3f',payload,32,1,1,1)
    # w02_000 charge halo, cm001_500 impact glow and streak.
    halo=load_mask(hm,'cm120_000_GSM')
    core=load_mask(hm,'cm100_000_GSM')
    ray=_taper(load_mask(hm,'cm153_000',(0,0,.24,1)))
    def spokes(count,length,angle):
        return [(ray,(4+i%3*2,length-i%4*23),(128,128),angle+i*180/count+7*(i%2),1.08) for i in range(count)]
    def arc(radius,lo,hi,width):
        parts=[]
        for a in range(lo,hi,5):
            t=math.radians(a)
            parts.append((core,(width,32),(round(128+radius*math.cos(t)),round(128+radius*math.sin(t))),-a,.24+.9*math.sin(math.pi*(a-lo)/(hi-lo))))
        return parts
    layers={
      'ember':sprite((halo,(238,238),(128,128),0,.8),(core,(92,92),(128,128),0,1.2)),
      'star':sprite((halo,(188,188),(128,128),0,.9),(core,(86,86),(128,128),0,1.3),*spokes(4,236,19)),
      'crack':sprite((core,(132,108),(128,128),0,1.2),*spokes(6,222,6)),
      'wake':sprite(*arc(88,18,158,17),*arc(79,198,339,9),*arc(100,44,116,5)),
      'ripple':sprite(*arc(98,0,360,8),*arc(68,5,168,5),*arc(62,185,328,6)),
      'thread':sprite((halo,(154,154),(128,128),0,.88),*spokes(2,214,32),*arc(65,110,250,7)),
    }
    # Two sparse, staggered shells of flecks made from the W02 core and streak.
    for j in range(2):
        parts=[]
        for i in range(15):
            t=math.radians(i*137.508+j*21)
            radius=31+((i*17)%44)+j*30
            pos=(round(128+radius*math.cos(t)),round(128+radius*math.sin(t)))
            parts.extend([(core,(15,15),pos,0,.7),(ray,(6,11+i%4*5),pos,90-math.degrees(t),1.7)])
        layers['dust'+str(j)]=sprite(*parts)
    members={}
    for name,mask in layers.items():
        path='effect/rise_hm/tex_'+name
        pixels=np.ones((256,256,4))
        alpha=np.asarray(mask)/255.
        if name in ('star','crack','thread'):
            from PIL import ImageFilter
            bloom=np.asarray(mask.filter(ImageFilter.GaussianBlur(5)))/255.
            alpha=np.minimum(1.,alpha*.83+bloom*.72)
        pixels[:,:,3]=alpha
        put(members,path,TEX,tex(pixels))
        members[path,EAN]=common['effect/base/cm300_101',EAN]
    # UID sequence shared with hammer_fx.inc, RGB then opacity.
    rows=[]
    for tint in ('ffae45','67baff','bf89ff'):
        rows.extend([('ember',tint+'89',1.35,6),('star',tint+'ed',2.55,10),
                     ('wake',tint+'dc',2.9,10),('crack',tint+'ef',3.65,9)])
    rows.extend([('ripple','69deffcd',3.5,12),('star','dbfcffff',3.7,9),
                 ('thread','76ffdeb9',1.65,9),('wake','76ffdedb',3.45,11),
                 ('crack','fff4baff',4.2,10),('ripple','ffc67dac',4.9,12),
                 ('ember','ffe6a067',.85,5),('star','ff686dde',2.75,11)])
    bank=bytearray(pel[:8]+struct.pack('<3I',0,0,len(rows)+1))
    for i,(name,color,size,fade) in enumerate(rows):
        path='effect/rise_hm/light_%02d'%i
        effect=stationary_card(glow_effect(common['effect/cm/cm139_000',EFX][1],3,fade,rgba(color),1.,'effect/rise_hm/tex_'+name),size*(52. if name in ('star','crack') else 62.))
        put(members,path,EFX,effect)
        struct.pack_into('<H',payload,48,0x4700+i)
        bank.extend(bytes([len(path)])+path.encode()+b'\x01\0'+payload)
    # Retain the native four-layer W02 swing, including its mesh and EAN.
    key=('effect/pl/w02/w02_000',EFX)
    deps,_,missing=dependency_closure(hm,[key],pel_groups)
    assert not missing and len(deps)==6
    for k,t in sorted(deps,key=lambda p:p[1]==EFX):
        data=hm[k,t][1].replace(b'effect\\base',b'effect\\hm80')
        path='effect/rise_hm/swing' if t==EFX else k.replace('effect/base','effect/hm80')
        put(members,path,t,data)
    struct.pack_into('<3f',payload,32,1.08,1.08,1.08)
    struct.pack_into('<H',payload,48,0x4714)
    path='effect/rise_hm/swing'
    bank.extend(bytes([len(path)])+path.encode()+b'\x01\0'+payload)
    from build_wire_line import line_atlas,line_effect
    atlas='effect/rise_hm/filament'
    for kind,data in zip((TEX,EAN),line_atlas((128,255,255,255,128))):
        put(members,atlas,kind,data)
    flash=common['effect/cm/cm139_000',EFX][1]
    struct.pack_into('<3f',payload,32,1,1,1)
    for i in range(7):
        path='effect/rise_hm/'+('silk' if i==6 else 'mote%d'%i)
        if i==6:
            data=line_effect(flash,source['effect/cm/cm120_070',EFX][1],96,atlas,13,3.1,3,0xffe6ff9d)
        else:
            color=('ffcb72ff','92dbffff','e9adffff','73ffdcff','bcf5ffff','fff2caff')[i]
            data=stationary_card(glow_effect(flash,2,7,rgba(color),1.,'effect/rise_hm/tex_dust%d'%(i>=4)),154 if i<4 else 216)
        put(members,path,EFX,data)
        struct.pack_into('<H',payload,48,0x4715+i)
        bank.extend(bytes([len(path)])+path.encode()+b'\x01\0'+payload)
    struct.pack_into('<I',bank,16,28)
    name='effect/pel/pl/rise_hm'
    put(members,name,PEL,bytes(bank))
    out.parent.mkdir(parents=True,exist_ok=True)
    finish(members,name,out)

if __name__=='__main__':
    build(Path(sys.argv[1])/'RiseHammer/romfs/nativeNX/arc/forge/rise_hammer_fx.arc')
