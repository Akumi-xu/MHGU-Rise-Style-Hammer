"""Run inside check.py. Execute the actual ARM input parser and transitions."""
def silk_checks():
    import json
    ZL,ZR=0x400,0x800
    put(0x1896f5c,0x140000)
    put(sym['snd']+4,0x150000)
    var('selected',0)
    put(a+0x31e0,0,'B')
    put(a+0x2505,0,'B')
    put(a+0x44,100.,'f')
    put(a+0x10f0,0.,'f')
    def bugs(*debt):
        for j in range(3):
            put(sym['bug_left']+4*j,float(debt[j] if j<len(debt) else 0),'f')
    def read_bugs():
        return [read(sym['bug_left']+4*j,'f') for j in range(3)]
    def fresh(i=4286,mode=0):
        call('clear',a)
        put(a+0x2505,0,'B')
        var('wire_buffer',0)
        var('burst_left',0.,'f')
        var('continued_charge',0,'B')
        var('page',0)
        bugs()
        enter(i,mode)
        sounds.clear()
    def req(src,f,buttons):
        # AAPCS base: the fifth parameter is on entry SP.
        put(0xf0000,buttons)
        call('wire_input',a,src,struct.unpack('<I',struct.pack('<f',f))[0],ZL|buttons)
        return u.reg_read(UC_ARM_REG_R0)
    rows=list(csv.DictReader((run/'wire_windows.csv').open()))
    auth=json.loads((run/'fsm.json').read_text())
    # Compare independently of the generated CSV. A missing row would
    # otherwise never reach the checks below.
    expected={(i,t) for i in (338,340) for t,l,k,v,L in auth[str(i)][2]
              if l=='state' and v.get('CmdType') in (196,37,38)}
    assert len(expected)==10 and expected<={(int(x['node']),int(x['link'])) for x in rows}
    stats=[0,0,0]
    for rec in rows:
        i,parent,link,cmd,t,stop,pre,entry,blend,angle=map(int,rec.values())
        src=0 if i==232 else i
        # Compare the compiled dispatch against the original motion FSM.
        (v,L),=[(v,L) for dst,l,k,v,L in auth[str(parent)][2] if dst==link and l=='state' and k in ('PlayerFsm2Command','PlayerFsm2CommandHammer')]
        start=max(v['StartFrame'],{234:35,235:35,239:50}.get(i,0))
        assert (cmd,t,stop,pre,entry,blend)==(v['CmdType'],start,v['EndFrame'],v['PreFrame'],*L[1:])
        button={196:X|A,37:X,38:A}[cmd]
        for skill in ({117:[-1],4486:[2],4264:[0,1],4477:[4],326:[3]}[link]):
            # The window test calls the compiler's unmodified parser, holding
            # the source still so unrelated earlier releases do not mask a gate.
            fresh()
            # Supply a live tier-one seed for charge loops. A transition
            # itself (e.g. 4299) is not executed by this parser fixture.
            if src and int(end[i][4])&3:var('charge',18.,'f')
            var('silk_x',skill if 0<=skill<3 else 0)
            var('silk_a',int(skill==4))
            if t>pre:
                assert not req(src,t-pre-.25,button) and get('wire_buffer')==0,(i,link,'early')
                stats[0]+=1
            if pre and t:
                assert not req(src,max(0,t-pre),button) and get('wire_buffer')!=0,(i,link,'buffer')
                assert not req(src,t-.125,0)
                stats[1]+=1
            assert req(src,t,0 if pre and t else button),(i,link,t,pre,skill)
            goal={-1:2992,2:4485 if src and int(end[i][4])&3 else 4484,0:4336,1:4333,4:4476,3:4229}[skill]
            assert current()==goal and get('wire_buffer')==0,(i,link,goal,current())
            assert read_bugs()=={-1:[0,0,0],0:[600,0,0],1:[480,0,0],2:[600,0,0],3:[600,1200,0],4:[1350,0,0]}[skill]
            stats[2]+=1
    print('Silk windows:',len(rows),'FSM rows,',stats[2],'routes,',stats[0],'before,',stats[1],'buffered')
    # The parser alone cannot catch an ordinary roll branch eating a
    # chord before the silk gate. Exercise the bound handler as well.
    for src in (338,340):
        for button in (X,A,X|A):
            fresh(src)
            var('silk_x',2);var('silk_a',1)
            frame(6,button,ZL|button)
            assert current()==src and get('wire_buffer')
            frame(15);assert current()==src
            frame(16)
            assert current()=={X:4484,A:4476,X|A:2992}[button],(src,button,current())
    for delay in (1,3,4,5):
        fresh(236);var('silk_x',2)
        frame(35,X,X)
        for f in range(36,35+delay):frame(f,0,X)
        frame(35+delay,ZL,X|ZL)
        assert bool(get('wire_buffer'))==(delay<=4)
        if delay<=4:
            frame(44);assert current()==236
            frame(45);assert current()==4484 and read_bugs()==[600,0,0]
    # A normal second swing may already have started when ZL arrives.
    # Never reopen a closed window, roll back contact or reuse a stale key.
    for button,ordinary,skill in ((X,4038,4484),(A,4225,4476)):
        for at,delay,busy in ((65,3,0),(65,5,0),(65,2,1),(64,3,0)):
            if at==64 and button==A:continue
            fresh(4027);var('water',1,'B');var('silk_x',2);var('silk_a',1)
            frame(at,button,button)
            assert current()==ordinary,(at,current())
            for j in range(1,delay):frame(j+1,0,button)
            put(a+0x3025,busy,'B')
            frame(delay+1,ZL,ZL|button)
            want=skill if at>=65 and delay<=4 and not busy else ordinary
            assert current()==want,(button,at,delay,busy,current())
            put(a+0x3025,0,'B')
    for src,t in ((234,44),(235,44),(239,83),(236,50)):
        for split,button in ((0,Y),(1,R),(1,Y)):
            fresh(src);var('split_keys',split,'B')
            frame(t-11,button,button);frame(t)
            assert read(a+0x250a,'H') not in (2,3),(src,t,split,button,current())
            fresh(src);frame(t-10,button,button);frame(t-1)
            assert current()==src
            frame(t)
            assert not current() and read(a+0x250a,'H')==2,(src,t,split,button,current())
        fresh(src);var('split_keys',1,'B')
        frame(t-8,R,R);frame(t-4,ZR,ZR)
        assert current() in (4059,4094,4100)
        fresh(src);frame(t-8,Y,Y);frame(t-4,B);frame(t)
        assert current()==236 and read(a+0x250a,'H')==6
        var('split_keys',0,'B')
    print('Roll exits: both wire subclasses, reversed ZL chord 1/3/4/5 ticks, sheath -11/-10, ZR and B supersede')
    # The roll leaves at F35 on either held or released R. Even though
    # X has a ten-frame buffer for F45, it cannot fire here or leak
    # into the next state's own (different) command window.
    for attack in (X,A,X|A):
        for hold in (R,0):
            fresh(4269,1)
            var('chain',1)
            var('charge',97.,'f')
            frame(34,0,hold)
            assert current()==4269
            frame(35,attack,ZL|attack|hold)
            assert current()==(4449 if hold else 4159),(attack,hold,current())
            assert not get('wire_buffer') and read_bugs()==[0,0,0] and get('page')==0
            frame(15 if hold else 60,0,hold)
            assert not get('wire_buffer') and read_bugs()==[0,0,0] and get('page')==0
    for src,new in ((4092,4093),(4447,4448)):
        fresh(src)
        frame(30,X,ZL|R|X)
        assert current()==new and not get('wire_buffer') and read_bugs()==[0,0,0]
    print('Early exits: 303 -> 302 F17, retained roll F35 hold and release clear reservations')
    # Real input during the charge loop. Skills requiring two bugs must
    # not consume one bug, change the stage, or leak a normal A input.
    fresh()
    var('silk_a',0)
    var('level',1)
    var('charge',95.,'f')
    bugs(75,30)
    frame(22,A,R|ZL|A)
    assert read_bugs()==[75,30,0] and get('level')==1 and current()==4286
    frame(23,0,R)
    assert current()==4286
    for k in (0,1,2):
        fresh()
        var('silk_a',0)
        var('level',k)
        var('charge',(0.,75.,120.)[k],'f')
        frame(24,A,ZL|A|R)
        assert current()==(4229,4238,4245)[k] and cues()==[22 if k==2 else 21],(k,current(),cues())
        assert not get('level') and not get('charge','f')
        assert read_bugs()==[600,1200,0]
    # Renewals are distinct attack IDs, with no duplicate during hit-stop.
    for i,points,mv,ko in ((4232,[0],80,40),(4239,[0,6],100,40),(4242,[0,6],150,40),(4476,[70,75,80,85,90,95],10,10)):
        fresh(i)
        serial=read(a+0x3054,'H')
        for t in range(1,115):
            frame(t)
            frame(t)
            assert read(a+0x3054,'H')==serial+sum(p<=t for p in points),(i,t)
            if t>=points[0]:
                assert (read(a+0x3058,'H'),read(a+0x3076,'B'))==(mv,ko)
            if i==4476:
                assert sounds.count(26)==int(t>=66),(t,sounds)
                assert get('burst_left','f')==(3600 if t>=75 else 0),(t,get('burst_left','f'))
                if t==75:
                    var('burst_left',3100.,'f')
                    frame(t)
                    assert get('burst_left','f')==3100.
                    var('burst_left',3600.,'f')
    print('Crater three levels and payment, Burst F66/F75, six and two renewals, hit-stop')
    for hold in (False,True):
        fresh()
        var('silk_x',2)
        var('charge',101.,'f')
        var('level',1)
        frame(35,X,ZL|X|R)
        assert current()==4485 and read(a+0x2b40,'f')==26
        retained=get('charge','f')
        for t in range(2,68):
            frame(t,0,R if hold else 0)
            assert current()==4485 and get('charge','f')==retained
        frame(68,0,R if hold else 0)
        assert current()==(4286 if hold else 4070) and cues()==([] if hold else [21]),(current(),cues())
        if hold:
            assert get('level')==1 and get('charge','f')==retained
            frame(2,0,R)
            assert retained<get('charge','f')<retained+1.01
    fresh()
    var('silk_x',2)
    assert req(0,0,X) and current()==4484
    frame(68,0,R)
    assert current()==4286 and cues()==[18]
    fresh(4286,1)
    var('silk_x',2)
    var('courage',1,'B')
    var('chain',1)
    var('level',2)
    var('charge',120.,'f')
    frame(4,X,R|X|ZL)
    assert current()==4485
    frame(68)
    assert current()==4172 and cues()==[22],(current(),cues())
    # The Boolean condition reads charge *time*, independently of the
    # flags for gaining charge and deducting stamina on this motion.
    for seed in (0.,97.,120.):
        for i,t in ((4448,10),(4449,15),(4478,70),(4481,65)):
            fresh(i,1)
            var('silk_x',2)
            var('charge',seed,'f')
            var('level',2 if seed==120. else 0)
            var('chain',1 if i!=4481 else 0)
            assert req(i,t,X) and current()==(4485 if seed else 4484)
            assert get('charge','f')==seed
            if seed and i!=4481:assert get('chain')==1
            fresh(i,1)
            var('silk_a',0)
            var('charge',seed,'f')
            var('level',2 if seed==120. else 0)
            assert req(i,t,A) and current()==(4245 if seed==120. else 4229)
    print('Keeping Sway: 26 invincible frames, 68 return, countdown frozen, no duplicate, Courage chain and retained rolls')
    for skill,first,loop in ((0,4336,4338),(1,4333,4334)):
        for k in (-1,0,1,2):
            fresh()
            var('silk_x',skill)
            if k<0:
                assert req(0,0,X)
            else:
                var('level',k)
                var('charge',(34.,99.,120.)[k],'f')
                frame(19,X,X|R|ZL)
            assert current()==first
            frame(last(first))
            assert current()==loop and get('charge','f')==(0.,70.,120.)[max(k,0)],(current(),get('charge','f'))
            assert cues()==([18] if k<0 else []),cues()
            frame(1)
            assert get('level')==max(k,0)
            assert cues()[-1]==(22 if k==2 else 21)
            if not skill:
                assert current()==4339 and abs(read(a+0x500,'f')-1.3)<.0001
                speed=(.95,1.13,1.3)[max(k,0)]
                for off in (0x50c,0x14b0):assert abs(read(a+off,'f')-1.3*speed)<.0001
                put(a+0x3050,0x200)
                put(a+0x500,28.-speed*1.3+.01,'f')
                call('tick',a,0,0,0)
                assert abs(read(a+0x3080,'f')-(7.99+speed*1.3))<.001,read(a+0x3080,'f')
                put(a+0x500,50.7,'f')
                call('tick',a,0,0,0)
                assert current()==4337 and abs(read(a+0x500,'f')-(50.7+speed*1.3-51)/1.3)<.0001
                for off in (0x50c,0x14b0):assert abs(read(a+off,'f')-speed)<.0001
                if k<0:put(a+0x50c,.7,'f')
                call('clear',a)
                assert read(a+0x14b0,'f')==1.
                assert abs(read(a+0x50c,'f')-(.7 if k<0 else 1.))<.0001
                put(a+0x50c,1.,'f')
                put(a+0x3050,0)
            else:
                assert current()==(4461,4465,4464)[max(k,0)]
                frame(90,X,ZL|X|A)
                assert current() in (4461,4464,4465)
                frame(110)
                assert current()==2992 and get('page')==1
        fresh(first)
        frame(last(first),0,R)
        assert current()==loop
        for t in range(1,121):
            frame((t-1)%100+1,0,R)
            assert get('level')==(0 if t<70 else 1 if t<120 else 2)
        frame(21)
        assert cues()==[18,19,20,22],cues()
    print('Spinning Bludgeon and Dash: charge seed and cues, 70/120, both live MOT rates, independent work timers, interruption and inherited swap')
    for i in (2982,2983,2984,2985):
        fresh(i)
        assert read(a+0x2b40,'f')==28
    # The two recovery entries live above slot 255. Test the same proxy
    # table policy that the live, expanded LMT must pass.
    aliases=0x16a000
    var('bank',aliases)
    put(aliases+6,int(re.search(r'BANK_COUNT=(\d+)',(run/'clips.h').read_text())[1]),'H')
    for j,i in enumerate((1118,1125)):
        put(aliases+8+4*slot(i),0x16b000+j*0x100)
        fresh(i)
        assert read(a+0x2b40,'f')==24 and get('active') in (8,10,5)
        assert read(aliases+8+4*get('active'))==0x16b000+j*0x100
    var('bank',0)
    for i in (4342,4322):
        fresh(i)
        frame(34)
        assert current()==i
        frame(35)
        assert current()==(4109 if i==4342 else 4102) and cues()==[21]
    # Shell010's move timer runs separately from its RCOL. Simulate
    # contacts only; never force a second work to become free by a cast.
    var('native_collision',0xc0000)
    second=a+0xb8
    def wait(t):
        call('impact_step',a,struct.unpack('<I',struct.pack('<f',t))[0])
    def contact_at(x,target=0x31002):
        touch()
        put(a+0x30d0,target)
        put(a+0x3040,float(x),'f')
        call('struck',a,a+0x3020,target,1)
    for i,t,brave_power,shell_power in ((4166,21,16,12),(4172,16,24,14),(4180,50,40,15)):
        put(second+0x3025,0,'B')
        fresh(i,1)
        var('burst_left',1.,'f')
        if i==4180:frame(16)
        frame(t)
        contact_at(72)
        frame(t+1)
        assert get('impact_count')==1 and not read(second+0x3025,'B'),i
        wait(0)
        wait(1)
        frame(t+2)
        assert read(second+0x3058,'H')==brave_power and read(second+0x3025,'B')
        call('clear',a)
        var('burst_left',0.,'f')
        put(a+0x3040,-96.,'f')
        wait(10.5)
        assert get('impact_count')==1 and not read(second+0x3025,'B')
        wait(.5)
        assert get('impact_count')==0 and read(second+0x3025,'B')
        assert read(second+0x3058,'H')==shell_power and read(second+0x3076,'B')==0
        assert read(sym['extra']+24,'f')==72.
    # Same ID, same tick, two monsters and repeated notifications.
    put(second+0x3025,0,'B')
    fresh(4078)
    var('burst_left',3600.,'f')
    frame(20)
    contact_at(-125)
    other=0x51002
    for args in ((a,a+0x3020,other,1),(a,a+0x3020,0x31002,0),
                 (a,second+0x3020,0x31002,1),(second,a+0x3020,0x31002,1)):
        call('struck',*args)
    assert get('impact_count')==1
    contact_at(84,other)
    contact_at(49)
    assert get('impact_count')==2
    wait(12)
    assert read(sym['extra']+24,'f')==-125. and get('impact_count')==1
    put(second+0x3025,0,'B')
    wait(1)
    assert read(sym['extra']+24,'f')==84. and get('impact_count')==0
    # Two targets struck on the same tick. The embedded lane can
    # be reused only after its earlier, independently numbered sphere
    # is safe. The calls confined to GU are replaced by observable stubs.
    mgr=0x174000
    work=second+0x3020
    resource=0x179000
    saved={p:read(p) for p in (0x1857830,0x1885b58,a+0x319c,work+0xc,work+0x84)}
    put(0x1857830,mgr)
    put(0x1885b58,0x173000)
    put(a+0x319c,resource)
    put(work+0xc,a)
    put(work+0x84,resource)
    put(work+7,read(a+0x1054,'B'),'B')
    put(work+8,1,'B')
    put(work+0x1c,0)
    put(work+5,0,'B')
    put(mgr+0x2020,work)
    put(work+0x2c,0)
    put(mgr+0x2830,1)
    put(mgr+0x2030,1,'B')
    fresh(4078)
    var('burst_left',3600.,'f')
    frame(20)
    contact_at(-141)
    contact_at(155,other)
    wait(12)
    assert get('overlap_mask')==1 and get('impact_count')==0
    seen_work=[]
    top=0x179400
    def collide(u,pc,size,mode):
        def reg(i):return u.reg_read(UC_ARM_REG_R0+i)
        h=reg(0)
        retval=0
        if pc==0x2772c4:retval=a
        if pc==0x16919c:
            put(h+0x60,read(h+0x60,'f')-1.,'f')
        if pc==0x1696fc:
            n=read(mgr+0x2830)
            assert n<64
            put(mgr+0x2830,n+1)
            put(h+0x1c,n)
            put(mgr+0x2030+32*n,1,'B')
        if pc==0x16b8bc:
            assert h==mgr
            put(reg(1)+0x2c,read(mgr+0x2020))
            put(mgr+0x2020,reg(1))
        if pc==0xc4000:
            h=read(mgr+0x2020)
            while h:
                j=read(h+0x1c)
                assert read(mgr+0x2030+32*j,'B')==1
                seen_work.append((read(h+0x34,'H'),read(mgr+0x2038+32*j,'f')))
                h=read(h+0x2c)
            if len(seen_work)==2:
                put(top+0x2c,read(mgr+0x2020))
                put(mgr+0x2020,top)
            retval=77
        u.reg_write(UC_ARM_REG_R0,retval)
        u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
    handles=[u.hook_add(UC_HOOK_CODE,collide,begin=p,end=p)
             for p in (0x2772c4,0x16919c,0x1696fc,0x16b8bc,0xc4000)]
    var('native_collision',0xc4000)
    vt=read(a)
    put(a,0x174ac20)
    call('resolve_spheres',mgr)
    assert u.reg_read(UC_ARM_REG_R0)==77
    assert len(seen_work)==2 and {v[1] for v in seen_work}=={155.,-141.},seen_work
    assert seen_work[0][0]!=seen_work[1][0]
    assert read(mgr+0x2020)==top and read(top+0x2c)==work and read(mgr+0x2830)==1
    put(mgr+0x2020,work)
    for count,hts in ((64,resource),(1,resource+4)):
        put(mgr+0x2830,count)
        put(a+0x319c,hts)
        seen_work.clear()
        call('resolve_spheres',mgr)
        assert len(seen_work)==1 and read(mgr+0x2830)==count and read(mgr+0x2020)==work
    assert get('overlap_mask')==0
    # Wirefall starts after the collision pass. Check the one-time
    # alignment at F1, including a stronger pre-existing timer.
    var('bank',aliases)
    var('native_collision',0xc0000)
    for i in (1118,1125):
        for at,left,expected in ((1.,23.,24.),(1.,31.,31.),(3.,21.,21.)):
            put(a,vt)
            fresh(i)
            put(a,0x174ac20)
            put(a+0x500,at,'f')
            put(a+0x2b40,left,'f')
            call('resolve_spheres',mgr)
            assert read(a+0x2b40,'f')==expected,(i,at,left,read(a+0x2b40,'f'))
            put(a+0x2b40,12.,'f')
            call('resolve_spheres',mgr)
            assert read(a+0x2b40,'f')==12.
    var('bank',0)
    print('Wirefall first collision: 24, a longer existing timer, no late or duplicate re-arm')
    put(a,vt)
    for handle in handles:u.hook_del(handle)
    for p,v in saved.items():put(p,v)
    put(work+5,0,'B')
    var('native_collision',0xc0000)
    print('Overlapping shells: separate positions and IDs in one collision pass, list restoration, capacity and HTS guard')
    # Both Crater hits keep separate points through a state change.
    for switch_area in (True,False):
        put(second+0x3025,0,'B')
        fresh(4242)
        var('burst_left',3600.,'f')
        frame(1)
        contact_at(42)
        frame(2)
        wait(5)
        frame(6)
        contact_at(99)
        frame(7)
        assert get('impact_count')==2
        if switch_area:
            zone=read(a+0x1054,'B')
            put(a+0x1054,zone^1,'B')
            wait(1)
            assert get('impact_count')==0
            put(a+0x1054,zone,'B')
            continue
        wait(6)
        assert get('impact_count')==2
        wait(1)
        assert get('impact_count')==1 and read(sym['extra']+24,'f')==42.
        token=read(second+0x3054,'H')
        # A live record from an unrelated owner cannot be replaced.
        put(second+0x3054,token+1,'H')
        wait(5)
        assert get('impact_count')==1 and read(second+0x3054,'H')==token+1
        put(second+0x3025,0,'B')
        wait(1)
        assert get('impact_count')==0 and read(sym['extra']+24,'f')==99.
    put(second+0x3025,0,'B')
    var('native_collision',0)
    print('Shell010: separate 12-step delay, Courage first, target de-duplication, consecutive Crater positions, area/owner and foreign work guards')
    # Observe armor only while GU handles the packet (non-owner remains stock).
    seen=[]
    def watch(u,pc,size,d):
        seen.append((get('armor_actor'),get('debit_actor')))
        u.reg_write(UC_ARM_REG_R0,0)
        u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
    handle=u.hook_add(UC_HOOK_CODE,watch,begin=0xc3000,end=0xc3000)
    var('native_damage',0xc3000)
    for i,t,armor,debit in ((4333,39,0,0),(4333,40,a,0),(4333,60,a,0),(4461,1,a,a),(4464,100,a,a),(4465,101,0,0)):
        fresh(i)
        damage(t)
        assert seen[-1]==(armor,debit),(i,t,seen[-1])
        assert not get('armor_actor') and not get('debit_actor')
        damage(t,26)
        assert seen[-1]==(0,0)
    u.hook_del(handle)
    put(a+0x31e0,0,'B')
    var('native_damage',0xc0000)
    print('Switch evade, wirefall, jumping attack, Dash armor and damage-reduction boundaries')
    # Exercise the compiled field gate against the original common bank.
    # Ordinary and aerial states can share an input but not a timer.
    field_rows=list(csv.DictReader((run/'field_windows.csv').open()))
    def field_gate(q,f,edge):
        call('field_open',q,struct.unpack('<I',struct.pack('<f',f))[0],int(edge))
        return bool(u.reg_read(UC_ARM_REG_R0))
    for row in field_rows:
        i,dst,cmd,t,pre=map(int,row.values())
        q=(37,38,39,21,22,24,1,196).index(cmd)
        v,=[v for j,l,k,v,L in auth[str(i)][2] if j==dst and l=='state' and k=='PlayerFsm2Command']
        assert (v['CmdType'],v['StartFrame'],v['PreFrame'],v['EndFrame'])==(2 if dst in (1142,162,515) else cmd,t,pre,0)
        var('node',i)
        put(sym['field']+4,0)
        if t>pre:assert not field_gate(q,t-pre-.5,True) and not read(sym['field']+4)
        if pre and t:
            assert not field_gate(q,max(0,t-pre),True) and read(sym['field']+4)==1<<q
            assert not field_gate(q,t-.25,False)
            assert field_gate(q,t,False) and not field_gate(q,t,False)
        assert field_gate(q,t,True) and not read(sym['field']+4)
    print('Field gates: %d FSM command rows, first frame, early reject, consume buffered input once'%len(field_rows))
    # Collect sheathed landing chords separately from both plain casts.
    # Test the first buffered tick plus a too-early X+A arriving intact.
    var('bank',aliases)
    for i in (1937,1939,1941,1942,1945,1966,1968,2980,2986,2987,2988):
        if slot(i)>=256:put(aliases+8+4*slot(i),0x16c800+slot(i)*4)
    for row in csv.DictReader((run/'field_windows.csv').open()):
        i,target,cmd,t,pre=map(int,row.values())
        if cmd!=196:continue
        for book in (0,1):
            fresh(i)
            var('page',book)
            put(a+0x2749,0,'B')
            put(sym['field']+4,0)
            frame(t-pre-1,X|A,ZL|X|A)
            assert current()==i and get('page')==book and not read(sym['field']+4)
            frame(t-pre,X|A,ZL|X|A)
            assert current()==i and read(sym['field']+4)==128,(i,t,pre)
            frame(t-1)
            assert current()==i
            frame(t)
            dest=((2988,2980) if target==2989 else (2987,2986))[book]
            assert current()==dest and get('page')==1-book and not any(read_bugs()),(i,current(),dest)
            assert not read(a+0x2749,'B')&1
    print('Sheathed swap: 7 landing windows x 2 scrolls, early reject, buffer, stationary/run, no wire spend')
    # A run with the weapon put away takes a different native action path
    # from a drawn attack. Exercise allow() before the field update.
    for n in range(17):
        for flags,mode in ((0,0),(1,0),(0,2)):
            call('clear',a)
            put(a+0x2506,2,'H');put(a+0x250a,n,'H')
            put(a+0x2749,flags,'B');put(a+0x2505,mode,'B')
            expected=not flags and not mode and n in (0,1,2,3,4,5,9,11,12,13,15)
            for button in (X,A,ZR,X|A):
                put(pad+0x1d0,R|ZL|button);put(pad+0x1e0,button)
                call('allow',a,16,14,0)
                assert read(a+0x2506,'H')==(2 if expected else 16),(n,flags,mode,button)
                put(a+0x2506,2,'H');put(a+0x250a,n,'H')
            put(pad+0x1d0,R|X);put(pad+0x1e0,X)
            call('allow',a,16,14,0)
            assert read(a+0x2506,'H')==16
    for i,t in ((1937,8),(1939,8),(1941,20),(1942,10),(1945,30),(1966,50),(1968,80)):
        for direction in (0,16384,32768,None):
            fresh(i);put(a+0x2749,0,'B')
            put(sym['field']+4,0)
            stick(direction!=None,direction or 0)
            frame(t-1,0,R)
            assert current()==i
            frame(t,0,R)
            if direction is None and i not in (1939,1942,1966):
                assert current()==i
            else:
                assert not current() and read(a+0x2506,'H')==1 and not read(a+0x250a,'H'),(i,direction,current())
                assert read(a+0xfec,'H')==(direction or 0)
    print('Sheathed dash: native draw arbitration, 17 gait IDs, landing run/stop/redirect on 7 clips')
    # Preserve the hold through both MOTs. 480 is a failed-flight limit
    # and must not cut a normal hang 120 frames short.
    var('bank',aliases)
    put(aliases+8+4*slot(723),0x16c000)
    fresh(714)
    put(a+0x2749,0,'B')
    put(a+0x2505,2,'B')
    put(sym['field']+10,1,'B')
    put(sym['field']+24,0.,'f')
    var('air',1,'B')
    put(sym['air']+12,0.,'f')
    put(a+0x44,400.,'f')
    for elapsed in range(1,601):
        frame(elapsed+1 if elapsed<404 else elapsed-403)
        assert current()==(714 if elapsed<403 else 715 if elapsed<600 else 723),(elapsed,current())
    assert sounds.count(31)==sounds.count(STOP+1)==sounds.count(30)==2,sounds
    assert not read(sym['field']+10,'B') and not read(sym['air']+12,'f')
    print('Hang: two private loop starts, two stops and tails, 714 -> 715 -> 723 after 600 updates')
    fresh()
    var('bank',0)
    var('selected',3)
    call('clear',a)
    put(a+0x2505,0,'B')
    put(0x1896f5c,0)
silk_checks()
