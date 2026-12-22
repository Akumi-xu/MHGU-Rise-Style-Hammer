"""Check occupied wrists against the original Hammer joints in Windows trials."""
import csv,math,sys
from ast import literal_eval
from pathlib import Path
from collections import defaultdict
import numpy as np
from scipy.spatial.transform import Rotation
from build import bm
from evidence import write

def verify(run,out,labels):
    labels=[lab for lab in labels if (run/lab/'wrists.csv').is_file()]
    if not labels:return
    holds=defaultdict(list)
    for x in csv.DictReader((run/'holds.csv').open(encoding='utf-8-sig')):
        key=int(x['MOT'])
        item=int(x['frame']),int(x['GU joint'])
        if item not in holds[key]:holds[key].append(item)
    motion={1310:1,1311:2,1312:3,1313:9}
    for row in csv.reader((run/'ground.csv').open()):
        if row[2]=='end' and int(row[1])<1000:
            slot=1280+int(row[11])
            assert motion.setdefault(slot,int(row[1]))==int(row[1])
    src=bm.MotionList((run/'plw_hammer_100.motlist.528').read_bytes())
    curves={}
    def pose(mid,t):
        # Sample Switch track at the observed fractional frame, independent
        # of the NRO's generated pose table and its interpolation.
        last=src.motions[mid]['frames']
        frame=min(max(t,0.),last)
        joint=next(j for start,j in reversed(holds[mid]) if start<=frame)
        if joint==2:return joint,None
        side='L_Weapon_00' if joint==8 else 'R_Weapon_00'
        if mid not in curves:curves[mid]=src.curves(mid,{'L_Weapon_00','R_Weapon_00'})
        c=curves[mid]
        return joint,(np.array(c[side,0].sample(frame)[:3])*100.,np.asarray(c[side,1].sample(frame)))
    def coords(x):return tuple(np.round(x,3).tolist())
    def axes(w):
        return w[:3,:3]/np.linalg.norm(w[:3,:3],axis=1)[:,None]
    def turn(r,s):
        return float(np.degrees(Rotation.from_matrix(r@s.T).magnitude()))
    def matrix(q,key):return np.asarray(literal_eval(q[key])).reshape((4,4))
    short=[['test','s','slot','MOT','frame','expected','actual','modelScale','actor','hip','left','right','weapon',
            'projectedGrip','errorGU','angleDeg','deltaGU','deltaDeg','gapSeconds']]
    stats=[['test','MOT','samples','handSamples','wrongJoint','maxErrorGU','errorAt','maxAngleDeg','angleAt']]
    for label in labels:
        samples=[]
        changes=set()
        detail=defaultdict(list)
        last=None
        with (run/label/'wrists.csv').open() as f:
            for q in csv.DictReader(f):
                slot=int(q['slot'])
                resolved=int(q.get('tableSlot',slot))
                mid=motion.get(resolved)
                if mid not in holds or q['group'] not in ('1','2','16'):
                    last=None
                    continue
                t,s=float(q['frame']),float(q['s'])
                parent=int(q['joint'])
                expect,track=pose(mid,t)
                w=matrix(q,'model')
                rw=axes(w)
                xyz=w[3,:3]
                left,right=matrix(q,'left'),matrix(q,'right')
                projected=error=angle=''
                if track:
                    wrist=left if expect==8 else right
                    p,quat=track
                    target=p@wrist[:3,:3]+wrist[3,:3]
                    projected=coords(target)
                    error=round(float(np.linalg.norm(xyz-target)),4)
                    angle=round(turn(Rotation.from_quat(quat).as_matrix().T@axes(wrist),rw),4)
                j=len(samples)
                travel=rotation=gap=''
                if 'tableSlot' in q and ((mid==1 and t<1.) or expect!=parent or (error!='' and error>.1)):
                    changes.update(range(j-1,j+3))
                if last:
                    old,prev,origin,orient,start=last
                    gap=round(s-start,4)
                    travel=round(math.dist(xyz,origin),3)
                    rotation=round(turn(rw,orient),3)
                    if parent!=prev or old!=slot and (slot in (1285,1288,1290) or mid in (155,163,164,170,172,178,180,193,194) or old in (1473,1474,1479,1480)):
                        changes.update(range(j-5,j+6))
                last=slot,parent,xyz,rw,s
                samples.append([label,s,slot,mid,t,expect,parent,coords(literal_eval(q['local'])[8:11]),
                                coords(literal_eval(q['actor'])),coords(matrix(q,'hip')[3,:3]),coords(left[3,:3]),
                                coords(right[3,:3]),coords(xyz),projected,error,angle,travel,rotation,gap])
                detail[mid].append((t,expect!=parent,error,angle))
        short.extend(samples[j] for j in sorted(changes) if 0<=j<len(samples))
        for mid,rows in sorted(detail.items()):
            pairs=[r for r in rows if r[2]!='']
            dist=max(((r[2],r[0]) for r in pairs),default=('',''))
            ang=max(((r[3],r[0]) for r in pairs),default=('',''))
            stats.append([label,mid,len(rows),len(pairs),sum(r[1] for r in rows),*dist,*ang])
        print(label,'wrists',len(samples),'mismatches',sum(x[5]!=x[6] for x in samples),
              'peak errors',sorted([(x[14],x[3],x[4]) for x in samples if x[14]!=''],reverse=True)[:3])
    write(out/'gu_grip.csv',short)
    write(out/'gu_grip_errors.csv',stats)

if __name__=='__main__':
    run=Path(sys.argv[1]).resolve()
    assert run.parent==Path(__file__).resolve().parents[2]/'02_build/latest/runs' and (run/'.mhgu-task').is_file()
    assert all(x.isalnum() for x in sys.argv[2:])
    verify(run,run/'silk_proof',sys.argv[2:])
