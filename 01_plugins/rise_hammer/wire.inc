/* Hammer owns the resources only for the validated Guild actor. */
#include "../rise_shared_wire/wire_rules.h"
enum { SPIN, DASH, SWAY, CRATER, BURST, FALL, HIGH, LOW, AIM };
static unsigned fall_mask,wire_buffer,wire_level;
static bool buff_armed,continued_charge,wirefall_start;
static float launch_guard;
static struct RiseWireRequest recovery;
static unsigned charge_key(void){
    Word opts=U(base,0x1897f78);
    return split_keys||(opts&&B(opts,0x446e))?ZR:R;
}
static void reset_wires(void){
    wire_buffer=fall_mask=wire_level=0;
    buff_armed=continued_charge=wirefall_start=false;
    burst_left=launch_guard=recovery.remaining=0.f;
    for(unsigned i=0;i<3;i++)bug_left[i]=bug_max[i]=0.f;
}
static float countdown(float left,float dt){return left>dt?left-dt:0.f;}
static void resource_step(Word a,float dt){
    if(!(dt>0.f&&dt<=30.f))return;
    bool ground=!B(a,0x2505)&&!(U(a,0x2514)&0x400);
    for(unsigned i=0;i<3;i++){
        if(bug_left[i]<=0.f)continue;
        bug_left[i]=countdown(bug_left[i],dt*rise_wire_speed(ground,fall_mask&(1u<<i)));
        if(!bug_left[i])forge_log(1,"[hammer] bug ready=%u ground=%u",i,ground);
    }
    if(burst_left>0.f){
        burst_left=countdown(burst_left,dt);
        if(!burst_left)forge_log(1,"[hammer] burst expired");
    }
    launch_guard=countdown(launch_guard,dt);
}
static bool enough(unsigned skill){
    unsigned ready=0;
    for(unsigned i=0;i<3;i++)ready+=bug_left[i]<=0.f;
    return ready>=wire_cost[skill].count;
}
static void spend(unsigned skill){
    const struct WireCost *cost=wire_cost+skill;
    unsigned paid=0;
    for(unsigned i=0;i<3&&paid<cost->count;i++){
        if(bug_left[i]>0.f)continue;
        fall_mask=(fall_mask&~(1u<<i))|((skill==FALL)<<i);
        bug_max[i]=cost->frames;
        bug_left[i]=bug_max[i]*++paid;
        forge_log(1,"[hammer] silk=%u bug=%u recast=%u left=%u",skill,i,cost->frames,(unsigned)bug_left[i]);
    }
}
static bool dash_hit(unsigned id){return id==4461||id==4464||id==4465;}
static bool crater_air(unsigned id){return id==4231||id==4236||id==4243;}
static bool wire_air(unsigned id){return id==4337||id==4339;}
static bool travelling(unsigned id){return is_travel[index_of[id]]!=0;}
static struct {
    bool flying;
    uint8_t jump;
    float gravity,applied,age;
} air;
static Call native_floor;
static bool ground_contact(Word a){return F(a,0x44)<=F(a,0x10f0)+1.f&&F(a,0x1014)<=0.f;}
static void ground_reset(Word a,bool land){
    if(!air.flying)return;
    air.flying=false;
    if(F(a,0x1024)==air.applied)F(a,0x1024)=air.gravity;
    if(land||B(a,0x2505)==2){
        B(a,0x2ed3)=air.jump;
        if(land){
            B(a,0x2505)=0;
            F(a,0x1010)=F(a,0x1014)=F(a,0x1018)=0.f;
        }
    }
}
static void impulse(Word a,uint16_t heading,float up,float forward,float gravity){
    if(!air.flying){
        air.gravity=F(a,0x1024);
        air.jump=B(a,0x2505)?0:B(a,0x2ed3);
    }
    air.flying=true;air.age=0;
    B(a,0x2505)=2;B(a,0x2ed3)=1;
    F(a,0x1010)=hm_hud_sine(heading)*forward;
    F(a,0x1014)=up;
    F(a,0x1018)=hm_hud_sine(heading+16384u)*forward;
    air.applied=F(a,0x1024)=gravity;
    forge_log(1,"[hammer] impulse=%u frame=%u y=%d vy100=%d forward100=%d",node,(unsigned)F(a,0x500),(int)F(a,0x44),(int)(up*100),(int)(forward*100));
}
static struct {
    Word actor;
    uint8_t had_request,had_fall,kept;
} ground_check;
static struct {
    Word actor;
    unsigned area,index;
    float origin,height,offset,last;
} climb;
static void climb_restore(Word a){
    if(a&&climb.actor==a&&climb.offset>0.f&&B(a,0x1054)==climb.area&&
       !B(a,0x2505)&&F(a,0x44)==climb.last)F(a,0x44)-=climb.offset;
    climb.offset=0.f;
}
/* XZ and the real floor always come from GU. Shape the visible ascent
   from the authored root height, scaled by StepClimbMove and settled
   back onto the GU floor by StandStart. Do not carry height onto a hit,
   a blocked move, a new floor request or the next attack. */
static void climb_pose(Word a){
    if(climb.actor!=a||!bound(a)||B(a,0x1054)!=climb.area||B(a,0x2505))return;
    unsigned i=climb.index;
    const struct StepTime *st=&step_time[i];
    float f=F(a,0x500);
    const unsigned short *q=step_pose[i];
    if(node==817||node==4317)f+=q[0]-18.f;
    if(f>=st->stand){climb.actor=0;return;}
    if(!(f>st->start)||F(a,0x10f0)<climb.origin-8.f)return;
    unsigned j=f<q[0]?(unsigned)f:q[0];
    float ratio=q[1+j];
    if(j<q[0])ratio+=(f-j)*(q[2+j]-ratio);
    float h=climb.height+10.f;
    if(f>st->end)h=climb.height+10.f*(st->stand-f)/(st->stand-st->end);
    float dy=climb.origin+h*.0001f*ratio-F(a,0x44);
    if(!(dy>0.f&&dy<=climb.height+11.f))return;
    climb.offset=dy;
    climb.last=F(a,0x44)+dy;
    F(a,0x44)=climb.last;
}
static Word hammer_floor(Word a,Word b,Word c,Word d){
    if(!a||a!=owner||!bound(a))return native_floor(a,b,c,d);
    /* 0x2e846c queries the new face, then requests 4:1 through +0x2f8.
       Keep the scope even if a second style chains 0x2831e0. */
    bool jump=air.flying&&B(a,0x2505)==2;
    uint8_t old=B(a,0x2ed3);
    if(jump)B(a,0x2ed3)=0;
    if(climb.actor==a)climb_restore(a);
    ground_check.actor=a;ground_check.had_request=U(a,0x2500)&1;
    ground_check.had_fall=(U(a,0x2510)>>27)&1;ground_check.kept=0;
    Word result=native_floor(a,b,c,d);
    ground_check.actor=0;
    if(climb.actor==a)climb_pose(a);
    /* 0x2e88d4 sets the drop notification after +0x2f8 returns. */
    if(ground_check.kept&&!ground_check.had_fall)U(a,0x2510)&=~0x08000000u;
    if(jump&&bound(a)&&B(a,0x2505)==2)B(a,0x2ed3)=old;
    return result;
}
static bool owned_mode(Word a){
    return (!B(a,0x2505)||(air.flying&&B(a,0x2505)==2))&&
           ((B(a,0x2749)&1)||(bound(a)&&travelling(node)));
}
static struct {float speed,outside,stuck,x,z,dx;} slide;
static float rate_for(unsigned id){
    if(id==4339)return spin_start_rate*spin_rate[wire_level];
    if(id==4337)return spin_rate[wire_level];
    /* 37b84b0 applies the minimum on entry only. The decaying
       motion multiplier can fall below it before a jump or exit. */
    if(id==4414)return slide.speed>=1.f?slide.speed:slopeStartSpeed;
    unsigned index=index_of[id];
    return terrain_node[index]?terrain_rate[index]:1.f;
}
static bool adjusted_rate(unsigned id){
    return wire_air(id)||id==4414||id==4409||id==4418||id==4420;
}
