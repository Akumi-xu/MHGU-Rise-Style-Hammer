/* Use the leaf that is currently evaluating input. A buffered gesture
   belongs only to this motion, and never degrades into an X/A attack. */
static bool switch_page(Word a,unsigned id,unsigned blend){
    play(a,id,0,blend);
    if(!bound(a)||node!=id)return false;
    apply_page(page^1);
    /* Keep acceptance separate from the later recovery cue. Same sources
       and 39-frame offset as CB. The latter survives a motion cut. */
    emit(a,HM_ACCEPT);
    snd.swap_area=B(a,0x1054);snd.swap_wait=39.f;
    chain=0;set_level(0);
    forge_log(1,"[hammer] swap page=%u x=%u a=%u courage=%u water=%u spin=%u",page,silk_x,silk_a,courage,water,alt_spin);
    return true;
}
static bool advance(Word a,uint16_t heading,unsigned blend){
    if(F(a,0x13e0)<150.f)return false;
    int diff=(int16_t)(heading-H(a,0xfec));
    unsigned id=back(diff)?2984:diff>=8192?2985:diff<=-8192?2983:2982;
    if(!(B(a,0x2749)&1))call(0x2a2560,a,1,0,0);
    play(a,id,0,blend);
    if(!bound(a)||node!=id)return false;
    ((void (__attribute__((pcs("aapcs-vfp"))) *)(Word,float))(uintptr_t)(base+0x2a5ce4))(a,-150.f);
    return true;
}
static bool wire_input(Word a,unsigned source,float f,Word held,Word pressed){
    if(B(a,0x2505)||(held&0x100)||menu_open()||forge_graphics_isMenuOpen()){
        wire_buffer=0;
        return false;
    }
    unsigned mask=(held|pressed)&(X|A);
    unsigned request=0;
    if((held&ZL)&&(pressed&(X|A))){
        request=mask==(X|A)?1:mask==X?(silk_x==SWAY?2:3):silk_a?4:5;
        const struct WireGate *window=&wires[index_of[source]][request-1];
        if(window->valid&&f+window->pre>=window->start&&(!window->end||f<window->end+1))
            wire_buffer=request;
    }
    if(!wire_buffer)return false;
    unsigned slot=wire_buffer-1;
    const struct WireGate *g=&wires[index_of[source]][slot];
    if(!g->valid||(g->end&&f>=g->end+1)){wire_buffer=0;return false;}
    if(f<g->start)return false;
    wire_buffer=0;
    if(!slot){
        if(!switch_page(a,page?2991:2992,g->blend))return false;
        forge_log(1,"[hammer] command=%u skill=9 f100=%u to=%u book=%u",source?source:232,(unsigned)(f*100+.5f),node,page^1);
        return true;
    }
    unsigned skill=slot<3?silk_x:silk_a?BURST:CRATER;
    if(!enough(skill)){
        forge_log(1,"[hammer] silk=%u insufficient",skill);
        return false;
    }
    /* 16.0.1: 37ba834 and 29deb8c both test [Hammer+0xa14] > 0.
       The timer survives 197 and a retained 10 -> 301/302, even
       though these motions have no HammerAddCharge action. */
    bool charging=source&&charge>0.f;
    continued_charge=charging;
    wire_level=charging?level:0;
    /* ExChargeType 3/4 stores the tier, not the fractional timer.
       Only 194 preserves the complete timer and Courage stage. */
    if(charging&&(skill==SPIN||skill==DASH))set_level(wire_level);
    if(!charging||skill==BURST||skill==CRATER)init_charge(a);
    unsigned id=skill==SWAY?(charging?4485:4484):skill==SPIN?4336:skill==DASH?4333:
                skill==BURST?4476:wire_level==2?4245:wire_level==1?4238:4229;
    if(H(a,0x1410)>=50)face(a,intent(a,false));
    play(a,id,g->entry,g->blend);
    if(!bound(a)||node!=id)return false;
    if(skill==CRATER)stage_sound(a,strength,wire_level,true);
    spend(skill);
    forge_log(1,"[hammer] command=%u skill=%u f100=%u to=%u book=%u",source?source:232,skill,(unsigned)(f*100+.5f),id,page);
    return true;
}
static void release_wire(Word a,unsigned blend){
    wire_level=level;
    unsigned id=node==4338?4339:level==2?4464:level==1?4465:4461;
    play(a,id,0,blend);
    if(node==id&&bound(a))stage_sound(a,strength,wire_level,true);
    chain=0;
}
static void air_release(Word a,unsigned raw,unsigned blend){
    unsigned id;
    if(brave())id=raw==4344?(level==2?4347:4348):level==2?brave_air_312[chain]:brave_air_311[chain];
    else if(raw==4344)id=level==2?4129:level==1?4119:4109;
    else id=level==2?4122:level==1?4111:4102;
    unsigned saved=level;
    play(a,id,0,blend);
    if(bound(a)&&node==id)stage_sound(a,strength,saved,true);
    chain=0;set_level(0);
}
static bool silk_step(Word a,float f,Word held,unsigned key,float dt){
    const struct Landing *landing=&touchdown[index_of[node]];
    if(landing->clear&&f>=landing->clear&&carry_hit&&H(a,0x3054)==contact){
        B(a,0x3025)=0;own_hit=carry_hit=false;
    }
    if(node==4476&&f>=move(node)->hits[1].start&&!buff_armed){
        buff_armed=true;
        burst_left=BURST_TIME;
        forge_log(1,"[hammer] burst on f=%u duration=%u",(unsigned)f,BURST_TIME);
    }
    if(node==4333&&f>=DASH_WINDUP_START&&f<DASH_WINDUP_START+DASH_WINDUP_TIME)
        launch_guard=DASH_WINDUP_START+DASH_WINDUP_TIME-f;
    if((node==4484||node==4485)&&f>=SWAY_RETURN&&(held&key)&&F(a,0x13e0)>0.f){
        if(node==4484)init_charge(a);
        play(a,H(a,0x1410)>=50?4293:4286,0,10);
        return true;
    }
    if(node==4339&&!air.flying&&f>=spin_jump[0])
        impulse(a,H(a,0xfec),spin_jump[1],spin_jump[2],spin_jump[3]);
    if(!air.flying)return false;
    air.age+=dt;
    /* In the two sliding jumps, 4326 precedes IsGround. In 4322 and
       4319 the landing comes first. Let gate() consume a same-tick
       release before touching down only in the former pair. */
    if((node==4329||node==4330)&&air.age<420.f&&f>=move(node)->edges[0].start&&
       (!(held&key)||F(a,0x13e0)<=0))return false;
    if((air.age>1&&ground_contact(a)&&landing->target)||air.age>=420.f){
        unsigned land=landing->target+(node==4337?wire_level:node==4419?(wire_level==2?1:wire_level==1?2:0):0);
        forge_log(1,"[hammer] touchdown node=%u f=%u age=%u y=%d floor=%d",node,(unsigned)f,(unsigned)air.age,(int)F(a,0x44),(int)F(a,0x10f0));
        if(air.age>=420.f){ground_reset(a,false);finish(a,1,0);return true;}
        ground_reset(a,true);
        if(land!=4320&&land!=4331)init_charge(a);
        float first=landing->entry+(node==4337?spin_rate[wire_level]:1.f);
        transition(a,land,first,landing->blend,false);
        if(bound(a)&&node==land)hit(a,move(land),first);
        return true;
    }
    return false;
}
