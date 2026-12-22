/* World-space Courage follow-up, and Water Strike's incoming contact.
   Reuse the collision manager of GU. No effects or synthetic HP changes. */
enum { EXTRA=0xb8, SHELL_SPHERE=14 };
static Call native_damage;
#include "armor.inc"
static Word (*native_collision)(Word);
static bool countered;
/* Shell000 and Shell010 have separate clocks. Shell000 is armed by
   a particular Courage hit. Shell010 is created per qualifying target
   and waits even after the hunter lands, rolls, is hit or swaps scrolls. */
struct QueuedShell {
    unsigned index,primary,area;
    float pos[3],delay;
};
enum { BURST_QUEUE=32 };
static struct QueuedShell impact[BURST_QUEUE];
static unsigned impact_count;
static struct {
    bool spent,pending,live,placed,reported;
    unsigned index,id,last_primary,area;
    float pos[3];
    struct QueuedShell courage;
} extra;

/* A Hunter has exactly two embedded work records. If a second Shell010
   matures while the previous one is still live, preserve that previous
   work and its GU hit ID. The HTS pointer is borrowed, never retained
   or freed. These records are only linked during one collision pass. */
struct Outstanding {
    _Alignas(16) Word work[EXTRA/4];
    unsigned index;
    float pos[3];
    bool placed,reported;
};
enum { SPHERES=32, CAPACITY=64 };
static struct Outstanding overlaps[SPHERES];
static unsigned overlap_mask;
static bool preserve_sphere(Word a){
    Word h=a+0x3020+EXTRA;
    if(extra.index<3||U(h,0xc)!=a||!U(h,0x84)||U(h,0x84)!=U(a,0x319c)||
       U(h,0x88)!=SHELL_SPHERE||B(h,7)!=B(a,0x1054)||!(F(h,0x60)>0.f))return false;
    for(unsigned i=0;i<SPHERES;i++){
        if(overlap_mask&(1u<<i))continue;
        struct Outstanding *s=overlaps+i;
        for(unsigned k=0;k<EXTRA/4;k++)s->work[k]=U(h,k*4);
        s->work[0x2c/4]=0;
        s->index=extra.index;
        s->placed=extra.placed;
        s->reported=extra.reported;
        for(unsigned k=0;k<3;k++)s->pos[k]=extra.pos[k];
        overlap_mask|=1u<<i;
        return true;
    }
    return false;
}
static void retire_shell(Word a){
    if(extra.live&&H(a,0x3054+EXTRA)==extra.id)B(a,0x3025+EXTRA)=0;
    extra.live=false;
}
static void end_extra(Word a){
    if(extra.live&&extra.index<3)retire_shell(a);
    extra.spent=extra.pending=false;
    extra.last_primary=0;
}
static void capture_shell(Word a,struct QueuedShell *q,unsigned index,float frame){
    q->index=index;
    q->area=B(a,0x1054);
    q->primary=contact;
    for(unsigned j=0;j<3;j++)q->pos[j]=F(a,0x3040+4*j);
    q->delay=shells[index].start;
    forge_log(1,"[hammer] shell queue=%u node=%u primary=%u f100=%u wait=%u",index,node,contact,
              (unsigned)(frame*100+.5f),(unsigned)q->delay);
}
/* GU 16c938..16c960 calls the attack owner's +94 once for each
   real monster contact. The work's target and point are overwritten
   by the next monster, even if the attack ID does not change.
   Rise callbackAttackPlayer (54c91bc, 54c93d4) likewise copies a
   fresh point and requests Shell010 from that individual callback. */
enum { TARGETS=10 };
static struct {
    unsigned count,index;
    Word target[TARGETS];
} sweep;
static void begin_sweep(void){
    sweep.count=0;
    sweep.index=(wire_air(node)||node==4420||node==4419)?wire_level+3:burst_index[index_of[node]];
}
static Word struck(Word a,Word work,Word target,Word type){
    if(a&&a==owner&&type==1&&target&&work==a+0x3020&&own_hit&&
       sweep.index&&burst_left>0.f&&bound(a)&&drawn(a)&&
       H(work,0x34)==contact&&B(work,0xb4)==1&&U(work,0xac)&&
       U(work,0xb0)==target&&sweep.count<TARGETS&&impact_count<BURST_QUEUE){
        unsigned i=0;
        while(i<sweep.count&&sweep.target[i]!=target)i++;
        if(i==sweep.count){
            sweep.target[sweep.count++]=target;
            capture_shell(a,&impact[impact_count++],sweep.index,F(a,0x500));
        }
    }
    return call(0x1176570,a,work,target,type);
}
static void queue_extra(Word a,float frame){
    if(!native_collision||!own_hit||extra.last_primary==contact+1)return;
    /* Consume the actual primary notification only once. Expiry or a
       subsequent activation cannot retroactively change this contact. */
    extra.last_primary=contact+1;
    unsigned brave_id=0;
    if((node==4166||node==4169)&&next==1)brave_id=1;
    else if((node==4172||node==4175)&&next==1)brave_id=2;
    else if(node==4180&&next==2&&frame>=SHELL_ARM_FINISH)brave_id=3;
    if(brave_id&&!extra.spent){
        capture_shell(a,&extra.courage,brave_id-1,frame);
        extra.spent=extra.pending=true;
    }
}
static void report_extra(Word a){
    if(!extra.live)return;
    Word r=a+EXTRA;
    if(H(r,0x3054)!=extra.id){extra.live=false;return;}
    if(!extra.reported&&B(r,0x30d4)==1&&U(r,0x30cc)&&U(r,0x30d0)){
        forge_log(1,"[hammer] shell contact=%u id=%u mv=%u ko=%u exhaust=%u",
                  extra.index,extra.id,H(r,0x3058),B(r,0x3076),B(r,0x3079));
        extra.reported=true;
    }
    if(!B(r,0x3025))extra.live=false;
    else if(extra.area!=B(a,0x1054))retire_shell(a);
}
static bool launch_shell(Word a,const struct QueuedShell *q,float step){
    const struct ShellData *s=shells+q->index;
    float remaining=s->length+q->delay;
    if(remaining<=0.f||q->area!=B(a,0x1054))return true;
    Word r=a+EXTRA;
    if(B(r,0x3025)){
        if(!extra.live||H(r,0x3054)!=extra.id)return false;
        if(!preserve_sphere(a)&&!extra.placed)return false;
    }
    retire_shell(a);
    extra.index=q->index;
    extra.area=q->area;
    for(unsigned j=0;j<3;j++)extra.pos[j]=q->pos[j];
    call(0x2b7240,a,1,6,0);
    extra.id=H(r,0x3054);
    H(r,0x3058)=s->power;
    B(r,0x3076)=s->ko;
    B(r,0x3079)=s->exhaust;
    F(r,0x30b4)*=.01f*(U(r,0x3068)&0x2f0u?s->element:s->status);
    F(r,0x30b8)*=.01f*s->part;
    B(r,0x308c)=0;
    /* Shell lifetime uses simulation time, independent of the
       current weapon motion's 0x50c multiplier (GU 169220). */
    U(r,0x3050)&=~(8u|0x200u);
    F(r,0x307c)=0.f;
    F(r,0x3080)=remaining+step;
    U(r,0x30a8)=SHELL_SPHERE;
    B(r,0x3025)=1;
    extra.live=true;
    fx_at(a,q->index<3?11:17,extra.pos);
    fx_at(a,q->index<3?23:26,extra.pos);
    extra.placed=extra.reported=false;
    forge_log(1,"[hammer] shell=%u mv=%u ko=%u exhaust=%u id=%u len=%u radius=%u primary=%u",
              extra.index,s->power,s->ko,s->exhaust,extra.id,s->length,s->radius,q->primary);
    return true;
}
static void tick_extra(Word a,float step){
    report_extra(a);
    if(!(step>0.f)||!extra.pending)return;
    extra.courage.delay-=step;
    if(extra.courage.delay<=0.f&&launch_shell(a,&extra.courage,step))extra.pending=false;
}
/* 16.0.1 637ce70 loads BurstWaitTime. 637d0d4..637d238 counts it
   down independently, then registers hitIDList[0]+level at 637d198.
   A flying hit and both landing hits can all be waiting at once. */
static __attribute__((noinline)) void impact_step(Word a,float dt){
    report_extra(a);
    if(!(dt>0.f&&dt<=30.f))return;
    unsigned out=0;
    for(unsigned j=0;j<impact_count;j++){
        struct QueuedShell *q=impact+j;
        if(q->area!=B(a,0x1054))continue;
        q->delay-=dt;
        if(q->delay<=0.f&&launch_shell(a,q,dt))continue;
        if(out!=j){
            impact[out].index=q->index;impact[out].primary=q->primary;
            impact[out].area=q->area;impact[out].delay=q->delay;
            for(unsigned k=0;k<3;k++)impact[out].pos[k]=q->pos[k];
        }
        out++;
    }
    impact_count=out;
}
static bool set_sphere(Word mgr,Word h,unsigned index,const float pos[3],bool *placed){
    unsigned first=U(h,0x1c);
    if(first>=CAPACITY||first>=U(mgr,0x2830))return false;
    Word shape=mgr+0x2030+first*32;
    if(B(shape,0)!=1)return false;
    F(shape,4)=shells[index].radius;
    for(unsigned j=0;j<3;j++)F(shape,8+4*j)=pos[j];
    if(!*placed){
        *placed=true;
        forge_log(1,"[hammer] sphere=%u id=%u radius=%u cm=(%d,%d,%d)",
                  index,H(h,0x34),(unsigned)F(shape,4),(int)pos[0],(int)pos[1],(int)pos[2]);
    }
    return true;
}
static void position_embedded(Word manager,Word a){
    if(!extra.live||B(a,0x1054)!=extra.area)return;
    if(extra.index<3&&(!bound(a)||!drawn(a)))return;
    Word hit=a+0x3020+EXTRA;
    if(H(hit,0x34)!=extra.id||U(hit,0x88)!=SHELL_SPHERE||!B(hit,5))return;
    Word item=U(manager,0x2020);
    for(unsigned n=0;item&&item!=hit&&n<4096;n++)item=U(item,0x2c);
    if(item!=hit||!(B(hit,8)&1)||B(hit,7)!=B(a,0x1054))return;
    set_sphere(manager,hit,extra.index,extra.pos,&extra.placed);
}
/* GU 16b15c is the monster/player collision pass. The update before
   it has already built attack shapes at +2030. Use 16919c / 1696fc /
   16b8bc for the same timer, shape and list handling as embedded work.
   Never reserve a slot past the 64-entry attack shape bank. */
#ifdef HM_TRACE_CLOCKS
/* Local diagnostic build only. Observe the timer at collision dispatch,
   after the action update. No extra writes to player state. */
static void trace_collision(void){
    Word players=U(base,0x1885b58);
    Word a=players?call(0x2772c4,players,0,0,0):0;
    if(!a||a!=owner||U(a,0)!=base+VT)return;
    unsigned id=bound(a)?node:0;
    forge_log(1,"[hammer] clocks=%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u",
        id,H(a,0x2506),H(a,0x250a),H(a,0x4b4),(unsigned)(F(a,0x500)*1000+.5f),
        (unsigned)(F(a,0x1c)*10000+.5f),(unsigned)(F(a,0x2b40)*1000+.5f),
        (unsigned)(burst_left*100+.5f),(unsigned)(bug_left[0]*100+.5f),
        (unsigned)(bug_left[1]*100+.5f),(unsigned)(bug_left[2]*100+.5f),
        H(a,0x13d6),B(a,0x2505),!!(U(a,0x2514)&0x400),
        (unsigned)(F(a,0x50c)*10000+.5f),(unsigned)(F(a,0x14b0)*10000+.5f),fall_mask);
}
#endif
static Word resolve_spheres(Word manager){
    /* Wirefall starts in forge_onUpdate, after GU's collision pass.
       Its native timer has already aged by the time F1 is checked.
       Align once on the first collision, retaining any longer protection.
       Normal rolls, Sway and Swap Evade start inside GU's action handler. */
    if(wirefall_start&&owner&&manager&&manager==U(base,0x1857830)){
        wirefall_start=false;
        Word roster=U(base,0x1885b58);
        Word local=roster?call(0x2772c4,roster,0,0,0):0;
        if(local==owner&&U(local,0)==base+VT&&bound(local)&&(node==1118||node==1125)&&
           F(local,0x500)<=1.001f&&F(local,0x2b40)<move(node)->inv)
            F(local,0x2b40)=move(node)->inv;
    }
#ifdef HM_TRACE_CLOCKS
    if(owner&&manager&&manager==U(base,0x1857830))trace_collision();
#endif
    if(!owner||(!extra.live&&!overlap_mask)||!manager||manager!=U(base,0x1857830))
        return native_collision(manager);
    Word players=U(base,0x1885b58);
    Word a=players?call(0x2772c4,players,0,0,0):0;
    if(a!=owner||U(a,0)!=base+VT)return native_collision(manager);
    position_embedded(manager,a);
    if(!overlap_mask)return native_collision(manager);
    unsigned head=U(manager,0x2020),size=U(manager,0x2830);
    unsigned added=0;
    for(unsigned i=0;i<SPHERES;i++){
        unsigned bit=1u<<i;
        if(!(overlap_mask&bit))continue;
        struct Outstanding *s=overlaps+i;
        Word h=(Word)(uintptr_t)s->work;
        if(U(h,0xc)!=a||B(h,7)!=B(a,0x1054)||!U(h,0x84)||U(h,0x84)!=U(a,0x319c)){
            overlap_mask&=~bit;
            continue;
        }
        call(0x16919c,h,0,0,0);
        if(!B(h,5)){overlap_mask&=~bit;continue;}
        unsigned n=U(manager,0x2830);
        if(n>=CAPACITY)continue;
        call(0x1696fc,h,0,0,0);
        if(U(manager,0x2830)!=n+1||U(h,0x1c)!=n||
           !set_sphere(manager,h,s->index,s->pos,&s->placed))continue;
        call(0x16b8bc,manager,h,0,0);
        if(U(manager,0x2020)==h)added|=bit;
    }
    Word top=U(manager,0x2020),limit=U(manager,0x2830);
    Word result=native_collision(manager);
    if(U(manager,0x2020)==top)U(manager,0x2020)=head;
    else if(added){
        /* Another plugin may have prepended a record in the same pass.
           Unlink only our records, leaving its list in order. */
        Word p=manager+0x2020;
        for(unsigned j=0;U(p,0)&&j<4096;j++){
            Word h=U(p,0);
            unsigned i=(h-(Word)(uintptr_t)overlaps)/sizeof *overlaps;
            if(i<SPHERES&&(added&(1u<<i))&&h==(Word)(uintptr_t)overlaps[i].work)U(p,0)=U(h,0x2c);
            else p=h+0x2c;
        }
    }
    if(U(manager,0x2830)==limit&&limit<=CAPACITY){
        for(unsigned n=size;n<limit;n++)B(manager,0x2030+n*32)=0;
        U(manager,0x2830)=size;
    }
    for(unsigned i=0;i<SPHERES;i++){
        if(!(added&(1u<<i)))continue;
        struct Outstanding *s=overlaps+i;
        Word h=(Word)(uintptr_t)s->work;
        U(h,0x2c)=0;
        if(!s->reported&&B(h,0xb4)==1&&U(h,0xac)&&U(h,0xb0)){
            s->reported=true;
            forge_log(1,"[hammer] shell contact=%u id=%u mv=%u ko=%u exhaust=%u",
                      s->index,H(h,0x34),H(h,0x38),B(h,0x56),B(h,0x59));
        }
    }
    return result;
}
static Word water_damage(Word a,Word b,Word c,Word d){
    /* CounterAttack.update refreshes the active flag every legal frame.
       stockDamage checks this flag, not the success flag that the F28
       HammerCanCounterAttack branch reads. Keep accepting eligible hits
       until 173 exits, even if an earlier hit already armed the branch.
       GU retains per-attack de-duplication. Never add a global timer. */
    if(a&&a==owner&&water&&node==4225&&bound(a)&&drawn(a)&&
       B(a,0x31e0)&&(int16_t)H(a,0x321c)>=0&&(int16_t)H(a,0x13d6)>0){
        unsigned kind=B(a,0x3216);
        float f=F(a,0x500);
        bool eligible=!(kind>=25&&kind<=29)&&kind!=58&&kind!=67&&kind!=68&&kind!=70;
        bool accept=eligible&&f>=COUNTER_START&&f<COUNTER_END+1;
        if(accept){
            countered=true;
            B(a,0x31e0)=0;
        }
        forge_log(1,"[hammer] water result=%u f100=%u type=%u damage=%u hp=%u",
                  accept,(unsigned)(f*100+.5f),kind,H(a,0x321c),H(a,0x13d6));
    }
    return damage_dispatch(a,b,c,d);
}
static bool hookable(Word site,Word second){
    return (U(site,0)==0xe92d4ff0&&U(site,4)==second)||
           (U(site,0)==0xe51ff004&&U(site,4)&&!(U(site,4)&3));
}
static bool install_mechanics(void){
    Word damage=base+0x2ee508,collision=base+0x16b15c;
    if(!hookable(damage,0xe28db01c)||!hookable(collision,0xe24dd00c))return false;
    forge_hook_create((void*)damage,(void*)water_damage,(void**)&native_damage);
    if(!native_damage)return false;
    forge_hook_create((void*)collision,(void*)resolve_spheres,(void**)&native_collision);
    return native_collision&&install_silk_hooks();
}
