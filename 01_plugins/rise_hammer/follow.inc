/* Keep the authored start/end frames. Reserve one intentional tap, like
   SA's pending gate. The low ten bits are alternative routes for that tap. */
enum { HM_GATES=1023u, HM_CHARGE=1u<<24, HM_NEXT_A=1u<<25, HM_NEXT_B=1u<<26, HM_NEXT_X=1u<<27, HM_STORE=1u<<28 };
static bool ground_button(unsigned cmd){
    return cmd==1||cmd==2||cmd==5||cmd==143||cmd==24||cmd==23;
}
static unsigned follow_pre(const struct Gate *g){
    if(node==236&&g->cmd==23)return 10;
    if(g->pre>=10||air.flying||!ground_button(g->cmd)||g->cmd==23||
       node<4000||node==4269||node==4080||node==4081||(node==4082&&g->cmd!=24))return g->pre;
    return 10;
}
static bool follow_allowed(const struct Gate *g){
    return !((g->when&1&&!brave())||(g->when&2&&brave())||
       (g->when&4&&!water)||(g->when&8&&water)||
       (g->when&16&&!courage)||(g->when&32&&courage));
}
static unsigned follow_mask(unsigned cmd){
    return cmd==2||cmd==143?X:cmd==24||cmd==152?ROLL:cmd==23?Y:A;
}
static void reserve_follow(Word a,const struct Move *m,float f,Word held,Word pressed,Word key){
    if(air.flying||node==4269)return;
    /* A new press in the final ten frames survives a short tap. Don't
       synthesize held frames, or convert a retained Courage roll release. */
    bool roll=node==236||node==234||node==235||node==239;
    /* A new command supersedes a pending roll exit. Never replay a
       queued sheathe over a subsequent attack or wire chord. */
    if((roll||roll_exit(node))&&((pressed&(X|A|ROLL|Y|key))||(held&(ZL|0x100))))buffer=0;
    if(held&(ZL|0x100)||pressed&(X|A|ROLL|Y))buffer&=~HM_CHARGE;
    else if((pressed&key)&&F(a,0x13e0)>0){
        for(unsigned j=0;j<10&&m->edges[j].to;j++){
            const struct Gate *g=&m->edges[j];
            if(g->cmd==174&&(roll||g->to==4309||g->to==4310)&&
               follow_allowed(g)&&f<g->start&&f+10>=g->start){
                buffer=HM_CHARGE;
                return;
            }
        }
    }
    if(node<4000)return;
    if(held&(ZL|0x100)){buffer=0;return;}
    if(!(buffer|pressed))return;
    for(unsigned j=0;j<10&&m->edges[j].to;j++){
        const struct Gate *g=&m->edges[j];
        if((g->end&&f>=g->end+1)||(g->cmd==5&&!(held&key))||
           (g->cmd==24&&F(a,0x13e0)<150)||!follow_allowed(g))buffer&=~(1u<<j);
    }
    if((pressed&key)&&!(pressed&(ROLL|X|A)))buffer=0;
    if(!(pressed&(X|A|ROLL|Y)))return;
    unsigned choices=0;
    for(unsigned j=0;j<10&&m->edges[j].to;j++){
        const struct Gate *g=&m->edges[j];
        if(!ground_button(g->cmd)||!(pressed&follow_mask(g->cmd))||
           f+follow_pre(g)<g->start||(g->end&&f>=g->end+1)||
           (g->cmd==143&&H(a,0x1410)>=50)||(g->cmd==5&&!(held&key))||!follow_allowed(g))continue;
        choices|=1u<<j;
    }
    if(choices){
        buffer=choices;
        if(pressed&ROLL){rollOrigin=H(a,0xfec);rollTarget=intent(a,true);}
        return;
    }
    /* Big Bang taps around contact may only pass through a successful
       work-8 transition. A whiff must never start the next swing. */
    if((node==4042||node==4045||node==4050)&&(pressed&A)&&
       f+10>=m->edges[0].start&&f<=m->edges[0].end)buffer=HM_NEXT_A;
    if(m->end==4286&&f+10>=lengths[m->clip]-1){
        if(pressed&ROLL){
            rollOrigin=H(a,0xfec);rollTarget=intent(a,true);buffer=HM_NEXT_B;
        }else if((pressed&A)&&(held&key))buffer=HM_NEXT_A;
    }
}
