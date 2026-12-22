"""Terrain-only inputs on top of check.py's local ARM runtime."""
def terrain_checks():
    from math import sin,cos,radians,isclose
    import json
    poses=list(csv.reader((run/'ground.csv').open()))
    auth=json.loads((run/'fsm.json').read_text())
    aliases=0x16a000
    def fresh(i,mode=0):
        call('clear',a)
        var('bank',aliases)
        put(a+0x2505,0,'B')
        put(a+0x1054,1,'B')
        put(a+0x13d6,120,'H')
        put(a+0x2ed3,0,'B')
        put(a+0x2ed4,0,'B')
        put(a+0x1062,0,'B')
        put(a+0x44,100.,'f')
        put(a+0x10f0,0.,'f')
        put(a+0x1024,0.,'f')
        put(a+0x50c,1.,'f')
        put(a+0x14b0,1.,'f')
        put(a+0x1c,1.,'f')
        put(a+5,0,'B')
        var('selected',0)
        var('page',0)
        var('active',0)
        var('split_keys',0,'B')
        var('burst_left',0.,'f')
        put(0x1896f5c,0x140000)
        put(sym['snd']+4,0x150000)
        for j in range(3):put(sym['bug_left']+j*4,0.,'f')
        for j in set(ground.terrain_nodes)|set(ground.travel)|set(ground.air_nodes):
            if slot(j)>=256:put(aliases+8+4*slot(j),0x16c800+slot(j)*4)
        slope(0)
        enter(i,mode)
        sounds.clear()
    def slope(deg):
        put(a+0x1080,0.,'f')
        put(a+0x1084,cos(radians(deg)),'f')
        put(a+0x1088,sin(radians(deg)),'f')
    def force(phys=2):
        put(a+0x2505,phys,'B')
        var('air',1,'B')
        put(sym['air']+12,0.,'f')
    def land(t):
        put(a+0x44,0.,'f')
        put(a+0x1014,0.,'f')
        put(sym['air']+12,t-1.,'f')
    def rate(expected):
        for off in (0x50c,0x14b0):
            assert isclose(read(a+off,'f'),expected,abs_tol=1.e-5),(current(),hex(off),read(a+off,'f'),expected)
    # Guard the exact callback scope, including stale request and physics
    # flags. Do not absorb large drops or unexpected native parameters.
    for gap,kind,p,active,keep in ((30,557,0,1,0),(30.01,557,0,1,1),(81.97,557,0,1,1),
        (120,4146,0,1,1),(120.01,4146,0,1,0),(81.97,4293,0,1,0),
        (81.97,557,0,0,0),(81.97,557,1,1,0)):
        fresh(kind)
        put(a+0x2505,2,'B')
        put(a+0x44,gap,'f')
        var('ground_check',a if active else 0)
        put(sym['ground_check']+4,0)
        put(a+0x2500,0x801)
        call('allow',a,4,1,p)
        assert (read(a+0x2506,'H')==16)==bool(keep),(gap,kind)
        assert read(a+0x2505,'B')==(0 if keep else 2)
        assert read(a+0x2500)==(0x800 if keep else 0x801)
    var('ground_check',0)
    print('Step: scoped 4:1 rejection at (30,120], walk, wrong caller and larger drop pass through')
    for carrier,armed,id0 in ((14,True,598),(1,True,570),(14,False,511),(1,False,161),(0,False,507)):
        fresh(4027)
        put(a+0x2749,int(armed),'B')
        put(a+0x2505,0 if carrier==0 else 2,'B')
        put(pad+0x1d0,0)
        put(pad+0x1e0,0)
        call('allow',a,4,carrier,0)
        call('ledge_update',a)
        assert current()==id0,(id0,current())
        q=dict(auth[str(id0)][1])['PlayerFsm2AccelSet']
        for offset,value in ((0x1014,q['Accel'][1]),(0x1018,q['Accel'][2]),(0x1024,q['AccelResist'][1])):
            assert abs(read(a+offset,'f')-100*value)<1e-4,(id0,hex(offset),read(a+offset,'f'),100*value)
        frame(last(id0))
        assert current()=={598:600,570:569,161:160,507:512,511:513}[id0]
    # These eight aerial A branches go directly to 31. None require a
    # preceding pull or a paid wirebug. X+A+R wins over A on the draw.
    for source_id in (161,160,507,508,509,511,512,513):
        cmd,=[c for c in auth[str(source_id)][2] if c[0]==31 and c[1]=='state']
        assert cmd[3]['CmdType']==1 and cmd[4]==[0.,0.,10.]
        for press,held,goal in ((A,A,714),(A,0x400|A,1132),(R|X|A,R|X|A,4322),(X,X,4053)):
            fresh(source_id);force();put(a+0x2749,0,'B')
            put(sym['field']+8,1)
            if goal==714:
                for j in range(3):put(sym['bug_left']+j*4,500.,'f')
            frame(11,press,held)
            assert current()==goal,(source_id,held,current(),goal)
            if goal==714:
                assert read(sym['field']+10,'B')==1 and read(a+0x1014,'f')==read(a+0x1024,'f')==0.
                assert all(read(sym['bug_left']+j*4,'f')==500 for j in range(3))
                put(sym['field']+8,0)
    print('Sheathed ledges: 8 A hangs with no bugs, forward wire and both hammer draws')
    for start,big,small in ((598,(611,609),(606,604)),(600,(611,609),(606,604)),
                              (570,(572,578),(581,583)),(569,(572,578),(581,583))):
        for hold in (0,1):
            for age in (59,60):
                fresh(start);force()
                stick(hold);land(age);frame(3)
                assert current()==(small if age==59 else big)[hold],(start,age,hold,current())
                assert read(a+0x2505,'B')==get('air','B')==0
        fresh(start);force()
        frame(1,X,X)
        assert current()==4053 and get('air','B')
        fresh(start);force()
        if start==598:
            frame(14,0,R);assert current()==598
        frame(15 if start==598 else 1,0,R)
        assert current()==4322 and abs(read(a+0x1014,'f')-13.)<.001
    print('Ledges: 5 GU carriers, start to loop, F0/F15 charge and X, 16 landing timer and direction branches')
    # Charge continuation survives the 4:1 request and normal clearing of
    # the previous carrier. Release times are taken from actual FSM rows.
    for k in range(3):
        for high in (0,1):
            fresh(4293,1)
            var('courage',1,'B')
            var('chain',k);var('charge',120. if high else 24.,'f')
            var('level',2 if high else 0)
            put(a+0x2505,2,'B')
            call('allow',a,4,1,0)
            call('clear',a)
            call('ledge_update',a)
            assert current()==4322 and get('chain')==k
            assert get('charge','f')==(120. if high else 24.)
            frame(34)
            assert current()==4322
            frame(35)
            assert current()==((4208,4203,4197) if high else (4181,4186,4191))[k],(k,high,current())
    print('Courage: ledge charge through carrier cleanup, 3 chain selectors x 2 tiers at F35')
    # Input motion of a moving draw and the early/stale cases on flat
    # ground, steep cliff sides and uphill faces.
    for deg,expected in ((-15,4059),(0,4059),(4.9,4059),(5.1,4409),(35,4409),(62,4059)):
        fresh(843);stick(1);slope(deg);frame(10,0,R)
        assert current()==expected,(deg,current())
    for n in (4320,4331):
        for f in (10,11):
            fresh(n);slope(10);stick(1);frame(f,0,R)
            assert current()==(4414 if f==10 else n),(n,f,current())
    for n in (4409,4410,4411,4413):
        e,=[v for t,l,k,v,L in auth[str(n)][2] if t==4268]
        f=int(e['_StartFrame'])
        fresh(n);stick(1);slope(12)
        if f>1:
            frame(f-1);assert current()==n,(n,f,current())
        frame(f);assert current()==4418,(n,f,current())
    fresh(4414);stick(1)
    for i in range(47):
        put(a+0x40,read(a+0x40,'f')+2,'f')
        frame(i+1,0,R)
    assert current()==4414
    frame(48,0,R);assert current()==4416
    rate(1.)
    fresh(4414);stick(1)
    frame(4,0,R);rate(1.2-.8/60.)
    put(a+0x40,read(a+0x40,'f')+2,'f')
    frame(6,B,R|B)
    assert current()==4329
    rate(1.)
    frame(15);assert current()==4329
    frame(16);assert current()==4102
    for start,f,held,expected in ((4329,15,0,4331),(4329,16,0,4102),
            (4329,16,R,4331),(4330,2,0,4102),(4330,2,R,4331),
            (4322,35,0,4320),(4319,2,0,4320)):
        fresh(start);force();land(27)
        frame(f,0,held)
        assert current()==expected,(start,f,held,current())
    print('Slide release: 4329 F16 / 4330 before IsGround, 4322 / 4319 after it')
    fresh(4414);stick(1);slope(10)
    # Simulate the actual displacement sample for each virtual floor update.
    for i in range(185):
        put(a+0x40,read(a+0x40,'f')+2,'f')
        frame(i%148+2,0,R)
    rate(3.7)
    for tier,dest in enumerate((4468,4470,4469)):
        fresh(4414);stick(1);slope(11)
        var('level',tier);var('charge',float((21,80,120)[tier]),'f')
        frame(3);assert current()==4418 and get('wire_level')==tier
        rate(1.25)
        frame(last(4418));assert current()==4420
        rate(1.3)
        assert abs(read(a+0x1014,'f')-27)<.0001
        frame(8);assert (read(a+0x3058,'H'),read(a+0x3076,'B'),read(a+0x3079,'B'))==(23,5,3)
        old=read(a+0x3054,'H')
        for i in (4420,4419):
            frame(last(i));assert current()==4419
            assert read(a+0x3054,'H')!=old
            old=read(a+0x3054,'H')
            rate(1.)
        land(55)
        frame(3)
        assert current()==dest
        frame(6);assert (read(a+0x3058,'H'),read(a+0x3076,'B'),read(a+0x3079,'B'))==(100,25,30)
        assert read(a+0x30a8)==21+26+8+64+12
    print('Slide: entry surface, F10/11, four releases, variable speed, jump, independent turns and 3 landing tiers')
    call('clear',a)
    # Guarded GU waist ray. The query is available through an original
    # entry or a compatible Forge chain, with no extra hook by the hammer.
    wall=0x1831cc
    def probe_wall(uc,pc,size,d):
        sp=uc.reg_read(UC_ARM_REG_SP)
        p,q=uc.reg_read(UC_ARM_REG_R2),uc.reg_read(UC_ARM_REG_R3)
        assert uc.reg_read(UC_ARM_REG_R0)==0x1d0000 and uc.reg_read(UC_ARM_REG_R1)==a
        assert read(sp)==1 and read(sp+12)==0 and read(sp+16)==2
        assert abs(read(p+4,'f')-180)<.01 and abs(read(q+8,'f')-read(p+8,'f')-80)<.01
        for j,v in enumerate((0,0,8)):
            put(read(sp+4)+j*4,read(p+j*4,'f')+v,'f')
            put(read(sp+8)+j*4,normal[j],'f')
        uc.reg_write(UC_ARM_REG_R0,1)
        uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
    hook=u.hook_add(UC_HOOK_CODE,probe_wall,begin=wall,end=wall)
    put(0x21270e0,0x1d0000)
    for first,second in ((0xe92d4070,0xe24dd018),(0xe51ff004,0x130000)):
        put(wall,first);put(wall+4,second)
        for normal,blocked in (((0,1,0),False),((0,0,1),False),((0,0,-1),True)):
            fresh(843);stick(1);slope(11);frame(10,0,R)
            assert current()==(4059 if blocked else 4409),(normal,current())
            for i in (4413,4414):
                fresh(i);stick(1);slope(11);frame(4,0,R)
                assert current()==(4416 if blocked else i),(i,normal,current())
    put(wall,0);put(wall+4,0);put(0x21270e0,0);u.hook_del(hook)
    print('Slope wall: GU 80 cm ray, front, back and floor, entry, 4413 and 4414, native and chained')
    # Armed step-off, not a roll jump. The neutral state sets NowAngleToTarget,
    # directional input sets NowLeverToAngle. The stock stun wirefall gate
    # is separate and still requires the appropriate damage reaction.
    for src,t,moving,empty,want in (
        (570,19,0,0,570),(570,20,0,0,1118),(570,29,1,0,1118),(570,30,1,0,1118),
        (570,30,1,1,570),(569,2,0,0,1118),(598,30,1,0,598),(600,2,1,0,600)):
        fresh(src);force();stick(moving,0x4000)
        if empty:
            for j in range(3):put(sym['bug_left']+4*j,50.,'f')
        frame(t,B,1024|B)
        if t<30 and src==570:
            assert current()==570
            frame(30)
        assert current()==want,(src,t,current())
        if want==1118:
            assert read(a+0xfec,'H')==(0x4000 if moving else 0)
            assert sorted(read(sym['bug_left']+4*j,'f')for j in range(3))==[0.,0.,960.]
    print('Drop escape: F19/F20/F29/F30, neutral and directional, empty gauge, 569, 598, 600')
    # Stub only GU's collision query. The compiler's source table, selector,
    # motion, buffering and charge updates run in the actual ARM plugin.
    heights=[]
    def probe_floor(uc,pc,size,d):
        dst=uc.reg_read(UC_ARM_REG_R2)
        origin=read(a+0x44,'f')
        sp=uc.reg_read(UC_ARM_REG_SP)
        assert read(sp)==1 and uc.reg_read(UC_ARM_REG_R1)==a
        z=heights.pop(0)
        put(read(sp+4),int(z is not None),'B')
        value=origin+(z or 0)
        uc.reg_write(UC_ARM_REG_S0,struct.unpack('<I',struct.pack('<f',value))[0])
        uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
    hook=u.hook_add(UC_HOOK_CODE,probe_floor,begin=0x1813bc,end=0x1813bc)
    put(0x21270e0,0x1d0000)
    def probe(start,height,expected,near=None,end=None,lip=None):
        fresh(start);stick(1)
        put(a+0x2749,1,'B')
        heights[:]=[height if near is None else near,height,height if end is None else end]
        if lip is not None:heights.append(lip)
        call('try_climb',a)
        assert current()==(expected or start),(start,height,current(),expected)
    for src,base_targets in ((843,(566,567,816)),(4290,(4311,4313,4316))):
        lo,mid,large=base_targets
        for height,target in ((29.98,None),(30,lo),(180,lo),(180.01,mid),(279.9,mid),
                              (280,mid if src==843 else large),(282,large),(302,large),(302.1,None)):
            probe(src,height,target)
        probe(src,145,None,near=85,end=189)
        probe(src,50,None,near=34,end=70)
        probe(src,100,None,near=10)
        probe(src,232,large,near=80,end=297,lip=294)
        probe(src,232,None,near=80,end=297,lip=269)
        probe(src,232,None,near=80,end=297,lip=284)
    for i in (236,340,2982,1931,1934,1935,1936):probe(i,90,566)
    for i in (4092,4093,4094,4269,4291,4293,4416,4447,4448,4449):probe(i,90,4311)
    for i in (4027,4186,4311,4414,4420,2992,234,239,1928):probe(i,90,None)
    put(0x21270e0,0)
    u.hook_del(hook)
    for i,start,pre in ((566,26,18),(567,50,24),(817,50,30)):
        for moving,expected in ((True,4034),(False,4027)):
            fresh(i);stick(moving);frame(start-pre,X)
            assert current()==i
            stick(not moving);frame(start)
            assert current()==expected,(i,moving,current())
            fresh(i);stick(moving);frame(start-pre-1,X);frame(start)
            assert current()==i
        for water,dest in ((0,4029),(1,4225)):
            fresh(i);var('water',water,'B');stick(0);frame(start,A)
            assert current()==dest
        fresh(i);stick(0);frame(start,0,R);assert current()==4094
        fresh(i);stick(1);frame(int(float(end[i][2])))
        assert current()==843 and read(a+0x500,'f')==int(float(end[i][1]))
    for i in (816,4316):
        fresh(i);frame(last(i),0,R)
        assert current()==i+1 and read(a+0x500,'f')==18
    for i,opening in ((4311,20),(4313,50),(4317,50)):
        for movement,expected in ((0,4070),(1,4073)):
            fresh(i);stick(movement);var('charge',80.,'f');var('level',1)
            frame(opening-1);assert current()==i
            frame(opening);assert current()==expected
        fresh(i);stick(0);frame(opening,0,R);assert current()==4291
        fresh(i);stick(1);frame(int(float(end[i][2])),0,R)
        assert current()==4290 and read(a+0x500,'f')==int(float(end[i][1]))
    print('Climb: 19 starting leaves, inclusive band order, all three X and A buffers, charge, release and gait/hold cuts')
    # Check the shipped ARM attachment path against independent sampling of
    # the source tracks on both sides of the last integer before reparenting.
    from build import bm
    from math import dist,sqrt,acos,degrees
    body=bm.MotionList((run/'plw_hammer_100.motlist.528').read_bytes())
    model=0x176000
    old_model=read(a+0x23a0)
    old_hook=get('original_place')
    put(a+0x23a0,model)
    put(model,0x17a000);put(0x17a048,0xc0000);put(model+0x30,a)
    var('original_place',0xc0000)
    out=[]
    for mid,action,joint,at in ((2,1,12,53),(3,2,8,54),(9,3,8,36),(182,4410,12,28),(194,4484,12,36)):
        if action<4:
            fresh(4027)
            call('clear',a)
            put(a+0x2506,1,'H');put(a+0x250a,action,'H');put(a+0x4b4,1310+action,'H')
        else:fresh(action)
        side='L_Weapon_00' if joint==8 else 'R_Weapon_00'
        source=body.curves(mid,{side})
        for part in (.01,.1249,.25,.5,.75,.999):
            put(a+0x500,at-1+part,'f')
            t=read(a+0x500,'f')
            call('place',model,a,0,0)
            assert read(model+0x13cc)==joint,(mid,t,read(model+0x13cc))
            pos=tuple(read(model+0x40+4*k,'f')for k in range(3))
            rot=tuple(read(model+0x50+4*k,'f')for k in range(4))
            xyz=[v*100. for v in source[side,0].sample(t)[:3]]
            q=source[side,1].sample(t)
            dot=abs(sum(i*j for i,j in zip(rot,q)))/sqrt(sum(i*i for i in rot)*sum(j*j for j in q))
            out.append([mid,round(t,5),joint,round(dist(pos,xyz),5),round(2*degrees(acos(min(1,dot))),5)])
    put(a+0x23a0,old_model);var('original_place',old_hook);var('mount',0)
    with (run/'arm_grip.csv').open('w',newline='') as f:
        csv.writer(f).writerows([['mot','frame','joint','errorGU','angleDeg'],*out])
    print('Grip handoff: 5 outgoing wrist tracks x 6 fractional samples',max(q[-2]for q in out),max(q[-1]for q in out))
    assert max(q[-2]for q in out)<.05 and max(q[-1]for q in out)<.2

    call('clear',a)
    slope(0)
    var('bank',0)
    var('selected',3)
    put(0x1896f5c,0)
terrain_checks()
