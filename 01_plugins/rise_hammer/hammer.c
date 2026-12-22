#include <stdint.h>
#include <stdbool.h>
typedef uint32_t Word;
typedef struct { uint16_t major,minor,patch; char name[64]; } PluginInitParam;
#include "forge.h"
struct Hit {unsigned start,length,power,ko,exhaust,stop,element,status,part,stopType,attr,shape,work,carry;};
struct Gate {unsigned to,cmd,start,end,pre,entry,blend,raw,angle,when;};
struct Move {unsigned clip,end,entry,stop,blend,flags,turn,late;float inv;struct Hit hits[6];struct Gate edges[10];};
struct ShellData {unsigned start,length,power,ko,exhaust,element,status,part,radius;};
#include "clips.h"
#define U(a,o) FIELD(Word,a,o)
#define H(a,o) FIELD(uint16_t,a,o)
#define B(a,o) FIELD(uint8_t,a,o)
#define F(a,o) FIELD(float,a,o)
enum { VT=0x174ac20, R=0x200,ZL=0x400,X=0x1000,ZR=0x800,A=0x2000,ROLL=0x4000,Y=0x8000 };
static Word base,owner,bank;
static bool strength,connected,spinInput,own_hit,carry_hit;
static unsigned active,next,buffer,node,level,turn,contact,group,action,chain;
static int roundStart,roundCount;
static float charge,focus,previousSpin;
static uint16_t rollTarget,rollOrigin;
static bool aimed;
static struct { bool active; uint16_t target; } follow_turn;
static Word call(Word off,Word a,Word b,Word c,Word d){
    return ((Call)(uintptr_t)(base+off))(a,b,c,d);
}
static Word pad(void){
    Word p=U(base,0x2126888);
    return p&&U(p,0x6b60)<9?p+U(p,0x6b60)*0xb50:0;
}
static bool matches(Word p){
    if(!p||H(p,6)!=BANK_COUNT)return false;
    for(unsigned i=0;i<sizeof lengths/sizeof *lengths;i++){
        Word ptr=U(p,8+slots[i]*4);
        if(!ptr||U(ptr,8)!=lengths[i])return false;
    }
    return true;
}
static const struct Move *move(unsigned id){return &moves[index_of[id]];}
static bool has_shapes(Word a){
    Word res=U(a,0x319c),d=res?U(res,0x64):0;
    return d&&U(res,0x54)==HTS_LEN&&U(d,0)==0x535448&&U(d,8)==HTS_COUNT&&
           /* The unchanged native sphere in slot 14 backs only the
              secondary collision. Refuse a foreign shape. */
           U(d,128)==1&&U(d,132)==864+HTS_SHIFT&&U(d,864+HTS_SHIFT)==255&&!U(d,868+HTS_SHIFT)&&
           F(d,876+HTS_SHIFT)==100.f&&F(d,888+HTS_SHIFT)==50.f&&
           U(d,144)==1&&U(d,148)==960+HTS_SHIFT&&U(d,152)==1&&U(d,156)==1008+HTS_SHIFT&&
           U(d,16+(HTS_COUNT-1)*8)==1&&U(d,20+(HTS_COUNT-1)*8)==HTS_LEN-48;
}
/* The native motion identifier stores just eight bits. As on CB,
   recycle only empty slots and retain two preceding poses for blends. */
static Word proxy_bank,proxy_links[3];
static const unsigned aliases[3]={8,10,5};
static unsigned alias_cursor;
static unsigned bind_slot(unsigned slot){
    if(slot<256)return slot;
    if(!bank||H(bank,6)!=BANK_COUNT)return 0;
    if(proxy_bank!=bank){
        proxy_bank=bank;
        alias_cursor=0;
        for(unsigned n=0;n<3;n++)proxy_links[n]=0;
    }
    Word p=U(bank,8+slot*4);
    if(!p)return 0;
    for(unsigned tries=0;tries<3;tries++){
        unsigned idx=alias_cursor;
        alias_cursor=(idx+1)%3;
        unsigned alias=aliases[idx];
        Word prev=U(bank,8+alias*4);
        if(prev&&prev!=proxy_links[idx])continue;
        U(bank,8+alias*4)=proxy_links[idx]=p;
        return alias;
    }
    return 0;
}
static bool bound(Word a){
    return active&&H(a,0x2506)==group&&H(a,0x250a)==action&&H(a,0x4b4)==0x500+active;
}

static unsigned resting(Word a){
    if(B(a,0x2505)||H(a,0x2506)!=1)return 0;
    unsigned id=H(a,0x250a);
    if(id>3)return 0;
    for(unsigned i=0;i<4;i++)if(H(a,0x4b4)==0x500+slots[i])return i+1;
    return 0;
}
static bool drawn(Word a);
#include "options.inc"
#include "style.inc"
static float bug_left[3],bug_max[3],burst_left;
static bool hud_visible,quest_ended;
#include "hammer_hud.inc"
#include "wire.inc"
static bool drawn(Word a){return (B(a,0x2749)&1)&&owned_mode(a);}
static bool native_drawn_idle(Word a){
    return H(a,0x2506)==1&&!H(a,0x250a)&&H(a,0x4b4)==0x501&&drawn(a);
}
#include "grip.inc"
#include "sound.inc"
#include "hammer_fx.inc"
#include "mechanics.inc"
static bool skill(Word a,Word id){return call(0x2864c4,a,id,0,0)==1;}
static void init_charge(Word a){
    charge=0;level=0;chain=0;
    focus=(skill(a,0x98)||skill(a,0x10a)||skill(a,0x11c)||skill(a,0x125))?1.f/.85f:1.f;
}
static void set_level(unsigned lv){
    level=lv;
    charge=lv==2?(brave()?COURAGE_MAX:LEVEL3):lv==1?LEVEL2:0;
}
static void add_charge(Word a,float step,bool releasing){
    if(level==2)return;
    charge+=step*focus;
    /* Switch addChargeTime at 54c9758 changes 0 straight to 2 for
       charge type 2. A seed of exactly 120 still needs one update. */
    unsigned lv=brave()&&node!=4334&&node!=4338?(charge>COURAGE_MAX?2:0):charge>LEVEL3?2:charge>LEVEL2?1:0;
    if(lv>level){
        level=lv;
        fx_light(a,fx_tint()+1,false);
        /* Steam at 32800, 117 at 119.038 -> 108 full. There is only
           the release trigger e17 when both events share this tick. */
        if(!brave()||!releasing)charge_sound(a,level);
        forge_log(1,"[hammer] charge level=%u count100=%u focus1000=%u",lv+1,(unsigned)(charge*100+.5f),(unsigned)(focus*1000+.5f));
    }
}
static uint16_t intent(Word a,bool relative){
    uint16_t yaw=H(a,0xfec);
    if(H(a,0x1410)<50)return yaw;
    if(relative&&U(a,0x2540)==1)return yaw+H(a,0x140c)-0x4000;
    Word before=U(a,0x14a0);
    call(0x27f678,a,0,0,0);
    uint16_t dst=H(a,0x14a0);
    U(a,0x14a0)=before;
    return dst;
}
static bool back(int angle){return angle>=24576||angle<=-24576;}
static void face(Word a,uint16_t yaw){H(a,0xfec)=H(a,0x14a0)=yaw;}
static void steer(Word a,uint16_t dst,int limit){
    int diff=(int16_t)(dst-H(a,0xfec));
    face(a,H(a,0xfec)+(diff>limit?limit:diff< -limit?-limit:diff));
}
static bool gait(unsigned id){return id==843||id==1928||id==1931||id==1934||id==1935||id==1936;}
static unsigned first_step(Word a){
    int d=(int16_t)(intent(a,false)-H(a,0xfec));
    /* Stick 18 is the wrapped 320..40 degree sector. Stick 17 is 40..180. */
    if(d>=-7281&&d<=7281)return 1931;
    return d>0||d==-32768?1935:1934;
}
/* Free walking uses current camera-relative input, including during the
   split-root starts and U-turn. Never replay their absolute yaw over it. */
/* The active gait follows live input. Once a swing starts, finish only
   the angle selected by its command, even if the stick returns to centre. */
static int yaw_step(float dt,unsigned id){
    /* Spin makes contact at F9. Other moving swings start at F12 or later. */
    float speed=id==4080?3641.f:2731.f;
    return dt>0?(int)(speed*(dt>1.f?1.f:dt)+.5f):0;
}
static void walk_heading(Word a,float dt){
    if(dt>0&&H(a,0x1410)>=50)steer(a,intent(a,false),yaw_step(dt,0));
}
/* Split-root charge and roll exits must follow live input as well.
   Keep the attack turns, slide rates and actual roll direction separate. */
static bool mobile_charge(unsigned id){
    return id==4293||id==4290||id==4294||id==4300||id==4305||id==4308||
           id==4092||id==4093||id==4094||id==4447||id==4448||id==4449;
}
static bool roll_exit(unsigned id){return id==338||id==340;}
/* The GU root solver suppresses the first samples of evasion and gait.
   Release its hold only for a clip bound to the current Guild hammer.
   GU solves each stride in the heading chosen by the action handler. */
struct RootCursor {Word row;float time;Word key,reserved;};
struct RootValue {float v[4];};
typedef struct RootValue (__attribute__((pcs("aapcs-vfp"))) *SampleRoot)(struct RootCursor*,float);
static SampleRoot sample_root;
static Call native_root;
static struct {bool pending;float frame;const float *tail;} stride;
static void restore_stride(Word a){
    stride.pending=false;
    Word row=U(a,0x590);
    if(!sample_root||!row||B(row,0)!=3||B(row,1)!=4||!U(row,0xc))return;
    float f=F(a,0x514);
    if(!(f>=stride.frame-.01f&&f<=stride.frame+.01f))return;
    struct RootCursor cursor={row,0.f,U(row,0xc),0};
    struct RootValue p=sample_root(&cursor,stride.tail?f:f-1.f);
    F(a,0x560)=p.v[0]-(stride.tail?stride.tail[0]:0.f);
    F(a,0x564)=p.v[1];
    F(a,0x568)=p.v[2]-(stride.tail?stride.tail[1]:0.f);
}
static Word root_step(Word a,Word b,Word c,Word d){
    if(!a||a!=owner||!bound(a)||!owned_mode(a))return native_root(a,b,c,d);
    bool unlock=(stride.pending||F(a,0x500)<3.f)&&(U(a,0x4bc)&1);
    if(stride.pending)restore_stride(a);
    if(unlock)U(a,0x4bc)&=~1u;
    Word result=native_root(a,b,c,d);
    if(unlock)U(a,0x4bc)|=1u;
    return result;
}
static void install_root(void){
    Word site=base+0x954a68;
    if(U(base,0x951a24)==0xeb000c0f&&
       ((U(site,0)==0xe92d4ff0&&U(site,4)==0xe24dd004)||
        (U(site,0)==0xe51ff004&&U(site,4)&&!(U(site,4)&3))))
        forge_hook_create((void*)site,(void*)root_step,(void**)&native_root);
    if(native_root&&U(base,0xafe6d4)==0xe92d47f0&&U(base,0xafe6d8)==0xed2d8b02)
        sample_root=(SampleRoot)(uintptr_t)(base+0xafe6d4);
    if(!sample_root)forge_log(2,"[hammer] stock stride on clip changes");
}
struct FaceLead {unsigned key,source;float age;bool open;};
static struct FaceLead face_lead;
static void end_attack(Word a){
    face_lead.key=0;
    if(own_hit&&H(a,0x3054)==contact)B(a,0x3025)=0;
    own_hit=carry_hit=false;
    wire_buffer=0;
    end_extra(a);
    countered=false;
    next=0;buffer=0;connected=false;
}
/* PlayMotion's last argument alone is reset by the GU attack carrier.
   CB's Morphing Advance also sets the player's persistent multiplier.
   Release only the rate still owned by this spin, even on interruption. */
static void release_spin_rate(Word a){
    if(!active||!adjusted_rate(node))return;
    float rate=rate_for(node);
    if(F(a,0x50c)==rate)F(a,0x50c)=1.f;
    if(F(a,0x14b0)==rate)F(a,0x14b0)=1.f;
}
static void clear(Word a){
    wirefall_start=false;
    if(climb.actor==a){climb_restore(a);climb.actor=0;}
    release_spin_rate(a);
    end_attack(a);
    ground_reset(a,false);
    stop_sound(a);
    stride.pending=false;
    follow_turn.active=false;
    active=0;charge=0;level=0;chain=0;
}
static void finish(Word a,unsigned g,unsigned n){
    clear(a);
    call(0x11765e0,a,g,n,0);
    /* Bind idle or sheathe on this tick. Waiting a tick keeps the old
       pose while GU has already moved the weapon onto the back. */
    if(g==1&&(n==0||n==2||n==3)&&!B(a,5)&&H(a,0x2506)==1&&H(a,0x250a)==n)
        call(0x2cbfcc,a,0,0,0);
}
static unsigned rollId,rollBlend;
static uint16_t rollYaw;
static Word evade(Word,Word,Word,Word);
/* A command entering on this tick shows start+1. MotionEnd inherits the
   remainder of the old motion and shows start first (116 -> 117, 141 -> 142). */
static bool start_slope(Word a);
static void slide_entry(Word a,unsigned prev,unsigned id);
static void transition(Word a,unsigned id,float start,unsigned blend,bool command){
    float first=start+(command?(id==4339?spin_start_rate:terrain_node[index_of[id]]?rate_for(id):1.f):0.f);
    unsigned prev=node;
    if(climb.actor==a&&!(prev==816&&id==817)&&!(prev==4316&&id==4317)){
        climb_restore(a);
        climb.actor=0;
    }
    bool prebound=rollId==id;
    bool airborne=air.flying&&B(a,0x2505)==2;
    float vx=F(a,0x1010),vy=F(a,0x1014),vz=F(a,0x1018);
    const struct Move *m=move(id);
    unsigned slot=bind_slot(slots[m->clip]);
    if(!slot){clear(a);return;}
    release_spin_rate(a);
    /* 110 work 2 and 111 work 1 survive a motion cut. Rebinding the
       111 loop is not a state exit. Never re-arm or reset target history. */
    unsigned old_mid=motid[move(prev)->clip],mid=motid[m->clip];
    bool through=own_hit&&H(a,0x3054)==contact&&B(a,0x3025)&&
        ((carry_hit&&((prev==4080&&id==4081)||(prev==4081&&id==4082)))||
         (prev==4081&&id==4081)||
         (carry_hit&&((old_mid==128&&id==4054)||((old_mid==129||old_mid==130)&&(mid==130||mid==131)))));
    if(through){
        wire_buffer=0;
        U(a,0x3050)&=~0x100u;
        buffer=0;connected=false;
    }else{
        end_attack(a);
        B(a,0x3025)=0;
    }
    /* Always use a hammer carrier when leaving a roll. Prevent GU from
       consuming the next follow-up as a second independent B or X. */
    if(gait(id)&&(H(a,0x2506)==1||H(a,0x2506)==16)){
        uint16_t yaw=H(a,0xfec);
        active=0;
        call(0x11765e0,a,2,0,0);
        if(H(a,0x2506)!=2||H(a,0x250a)){clear(a);return;}
        if(!B(a,5))call(0x2e5810,a,0,0,0);
        if(H(a,0x2506)!=2||H(a,0x250a)){clear(a);return;}
        face(a,yaw);
    }
    if(((id>4000&&id!=4269)||(id>=2982&&id<=2992)||travelling(id)||terrain_node[index_of[id]])&&H(a,0x2506)!=16){
        active=0;
        call(0x11765e0,a,16,id==4027?1:id==4029?0:7,0);
        if(H(a,0x2506)!=16){clear(a);return;}
    }
    if(H(a,0x2506)==16){
        unsigned n=H(a,0x250a);
        bool needs_charge=id==4059||id==4131||(m->flags&2)||id==4094||id==4093||id==4092||id==4100;
        if(needs_charge&&n!=7&&n!=17){
            call(0x11765e0,a,16,7,0);
        }
        if(needs_charge&&!(B(a,0x2749)&2))call(0x2a25a8,a,1,0,0);
        if(m->hits[0].power&&(n==7||n==17))call(0x11765e0,a,16,9,0);
        if(H(a,0x2506)!=16){clear(a);return;}
    }
    if(!prebound){
        if(H(a,0x1410)>=50&&(id==4157||id==4142||id==4073||id==4154||id==4063))
            steer(a,intent(a,false),8192);
        if(H(a,0x1410)>=50&&(id==4136||id==4162||id==4175||id==4179||id==4180))
            face(a,intent(a,false));
        PlayMotion fn=(PlayMotion)(uintptr_t)U(U(a,0),0xc4);
        fn(a,0,5000+slot,blend?0x81:0,blend>2?blend-2.f:0.f,first,rate_for(id));
    }
    group=H(a,0x2506);action=H(a,0x250a);
    face_lead.key=0;
    active=slot;node=id;aimed=false;follow_turn.active=false;
    if(!bound(a)){clear(a);return;}
    if(adjusted_rate(id))F(a,0x50c)=F(a,0x14b0)=rate_for(id);
    /* Starting 16:9 from a sheathed wire is a GU attack change. Preserve
       the aerial impulse through that change, as AccelPreviousSet requires. */
    if(airborne){
        if(B(a,0x2505)!=2||F(a,0x1014)!=vy||F(a,0x1024)!=air.applied)
            forge_log(1,"[hammer] retain flight node=%u mode=%u vy100=%d->%d g100=%d->%d",id,B(a,0x2505),
                (int)(F(a,0x1014)*100),(int)(vy*100),(int)(F(a,0x1024)*100),(int)(air.applied*100));
        B(a,0x2505)=2;B(a,0x2ed3)=1;
        F(a,0x1010)=vx;F(a,0x1014)=vy;F(a,0x1018)=vz;F(a,0x1024)=air.applied;
    }
    slide_entry(a,prev,id);
    if(id==4420)impulse(a,H(a,0xfec),jump4420[0],jump4420[1],jump4420[2]);
    wirefall_start=id==1118||id==1125;
    stride.frame=first;
    /* A command shows entry+1. For a timed blend before MotionEnd the
       next clip starts at its own first sample, with no tail to carry. */
    stride.tail=command?0:tail_stride[move(prev)->clip];
    stride.pending=sample_root&&(command||F(a,0x1c)>0.f)&&
        (command||!move(prev)->stop||move(prev)->stop==lengths[move(prev)->clip]-1);
    next=id==4081?turn:0;
    buff_armed=false;
    if(id==4333)launch_guard=0.f;
    if(crater_air(id))impulse(a,H(a,0xfec),crater_jump[1],crater_jump[2],crater_jump[3]);
    if(id==4307||id==4304){strength=true;chain=0;set_level(0);}
    if(id==4299){strength=false;chain=0;set_level(2);}
    if(id==4309||id==4310){
        chain=id-4308;
        charge=brave_start[chain];
        level=0;
    }
    if(id==4080){turn=0;spinInput=false;}
    if(id==4081||id==4082)previousSpin=-1;
    if(id==4475){roundStart=-1;roundCount=0;}
    if(m->inv>0){
        float native=F(a,0x2b40);
        if(prebound)F(a,0x2b40)=native>=12.f?m->inv+(native-12.f):native;
        else if(native<m->inv)F(a,0x2b40)=m->inv;
    }
    /* A landing starts at entry + speed. Play any sound keys at entry,
       even when the rendered first sample has advanced past frame 0. */
    float sound_start=touchdown[index_of[prev]].target&&
        (touchdown[index_of[prev]].target==id||(prev==4337&&id>=4213&&id<=4215)||(prev==4419&&id>=4468&&id<=4470))
        ?touchdown[index_of[prev]].entry:start;
    hfx.last=start-1.f;hfx.pending=0;
    begin_sound(a,motid[m->clip],sound_start);
    motion_sound(a,motid[m->clip],first);
    on_entry_sound(a,prev,id);
    forge_log(1,"[hammer] node=%u slot=%u start=%u charge_milli=%u strength=%u level=%u inv100=%u courage=%u chain=%u",id,slot,(unsigned)start,(unsigned)(charge*1000.f+.5f),strength,level+1,(unsigned)(100*F(a,0x2b40)+.5f),brave(),chain);
}
static __attribute__((noinline,used)) void play(Word a,unsigned id,float start,unsigned blend){
    transition(a,id,start,blend,true);
}
static void release(Word a,bool alt,unsigned raw,unsigned blend){
    bool moving=H(a,0x1410)>=50;
    bool early=raw==4301;
    unsigned lv=raw==293?0:level;
    /* Resolve the release sample before the locomotion cut. In particular
       a reversal on 4290 skips the pivot, so there is no later yaw update. */
    if(moving&&(mobile_charge(node)||node==4286||node==4291||node==4309||node==4310))
        face(a,intent(a,false));
    unsigned id=brave()?brave_route[lv==2][chain][moving]:lv==0?(strength?(moving?4154:4151):(moving?4063:4060)):
        lv==1?(strength?(moving?4142:4139):(moving?4073:4070)):
        strength?(moving?4157:4146):
        moving?(alt?4475:early?4084:4080):early?4079:4078;
    play(a,id,0,blend);
    /* Steam emits the slam cue for 325 and normal 110. Neither 326
       nor spinning charge 195 issued that gameplay event. */
    if(bound(a)&&node==id&&id!=4475&&id!=4084)stage_sound(a,strength,lv,true);
    set_level(0);chain=0;
}
static void hit(Word a,const struct Move *m,float f){
    if((next||carry_hit)&&own_hit&&H(a,0x3054)==contact&&B(a,0x30d4)==1&&U(a,0x30cc)&&U(a,0x30d0)){
        connected=true;
        queue_extra(a,f);
    }
    float timeline=f+(node==4081?32*turn:0);
    while(next<sizeof m->hits/sizeof *m->hits){
        const struct Hit *h=&m->hits[next];
        if(!h->power||timeline<h->start)break;
        next++;
        float left=h->start+h->length-timeline;
        if(left<=0)continue;
        call(0x2b7240,a,0,h->power>=100?9:6,0);
        contact=H(a,0x3054);
        own_hit=true;
        begin_sweep();
        fx_strike(a,h->power,f,left);
        carry_hit=h->carry;
        U(a,0x30a8)=h->shape;
        H(a,0x3058)=h->power;
        B(a,0x3076)=h->ko;
        B(a,0x3079)=h->exhaust;
        F(a,0x30b4)*=.01f*(U(a,0x3068)&0x2f0u?h->element:h->status);
        F(a,0x30b8)*=.01f*h->part;
        B(a,0x308c)=h->stop>1?h->stop:0;
        F(a,0x307c)=0;
        /* The GU work timer consumes one update at registration before
           the displayed sample. Keep the full RCOL duration, including
           Big Bang's last legal sample (70,71,72). */
        float tick=F(a,0x1c);
        /* GU 169220: a work with bit 0x200 ages in motion frames.
           Its registration update must use that same unit. */
        if(adjusted_rate(node)){
            float rate=rate_for(node);
            if(U(a,0x3050)&0x200)tick*=rate;
            else left/=rate;
        }
        F(a,0x3080)=left+(tick>0.f&&tick<=6.f?tick:0.f);
        B(a,0x3025)=1;
        forge_log(1,"[hammer] hit=%u mv=%u ko=%u id=%u frame100=%u left100=%u",next,h->power,h->ko,contact,(unsigned)(timeline*100+.5f),(unsigned)(left*100+.5f));
    }
    /* Moving L_Weapon_00 capsules projected onto GU's hand skeleton. */
    if(own_hit&&next&&H(a,0x3054)==contact&&m->hits[next-1].shape==SHAPE155){
        unsigned frame=f>0.f?(unsigned)f:0;
        if(node==4339&&frame>=28&&frame<=35)U(a,0x30a8)=SHAPE163+frame-28;
        else if(crater_air(node)&&frame>=2&&frame<=65)U(a,0x30a8)=SHAPE178+frame-2;
        else if(node==4420&&frame>=8&&frame<=19)U(a,0x30a8)=SHAPE190+frame-8;
        else if(node>=4468&&node<=4470&&frame>=6&&frame<=19)U(a,0x30a8)=SHAPE192+frame-6;
        else if(node>=4213&&node<=4215&&frame<=25)U(a,0x30a8)=SHAPE155+frame;
    }
}
#include "silk.inc"
/* SA's four-tick reverse chord. Record the face edge only at a valid
   source window. Ordinary inputs never wait for a possible modifier. */
static void remember_face(Word a,unsigned source,float f,Word held,Word pressed){
    unsigned face=pressed&(X|A);
    if(!face||face==(X|A)||(held&(X|A))!=face||B(a,0x2505)||
       (held&(0x100|ZL|R|ZR|Y|ROLL))||!drawn(a))return;
    unsigned slot=face==X?(silk_x==SWAY?1:2):(silk_a?3:4);
    const struct WireGate *g=&wires[index_of[source]][slot];
    unsigned skill=face==X?silk_x:(silk_a?BURST:CRATER);
    if(g->valid&&f+g->pre>=g->start&&(!g->end||f<g->end+1)&&enough(skill)){
        face_lead=(struct FaceLead){face,source,0.f,f>=g->start};
    }
}
static bool linked_wire(Word a,float f,Word held,Word pressed,float dt){
    if(face_lead.key){
        unsigned key=face_lead.key,source=face_lead.source;
        face_lead.age+=dt;
        if((held&(X|A))!=key||(held&(0x100|R|ZR|Y|ROLL))||
           (pressed&(X|A))||face_lead.age>4.01f||B(a,0x2505)||
           (source?source!=node:next||own_hit||countered||B(a,0x3025)))face_lead.key=0;
        else if(held&ZL){
            face_lead.key=0;
            if(pressed&ZL){
                if(wire_input(a,source,source?f:0,held,key))return true;
                if(wire_buffer)buffer=0;
                return false;
            }
        }
    }
    remember_face(a,node,f,held,pressed);
    return wire_input(a,node,f,held,pressed);
}

#include "field.inc"
#include "ledge.inc"
#include "slope.inc"
#include "climb.inc"
static void begin_roll(Word a,const struct Gate *g){
    int diff=(int16_t)(rollTarget-rollOrigin);
    bool retain=g->raw==4269;
    unsigned savedChain=chain,savedLevel=level;
    float savedCharge=charge;
    rollId=retain?4269:g->raw==236?236:back(diff)?239:diff>=8192?234:diff<=-8192?235:236;
    rollYaw=retain||g->raw==236?rollTarget:H(a,0xfec);
    rollBlend=g->blend;
    finish(a,1,6);
    if(H(a,0x2506)==1&&H(a,0x250a)==6&&!B(a,5)){
        if(retain){chain=savedChain;level=savedLevel;charge=savedCharge;}
        evade(a,0,0,0);
        if(retain&&(!bound(a)||node!=4269)){chain=0;set_level(0);}
    }else rollId=0;
}
static bool stick(Word a,unsigned cmd){
    bool moving=H(a,0x1410)>=50;
    if(cmd==3||cmd==6)return moving;
    if(cmd==4||cmd==49)return !moving;
    if(!moving)return false;
    int diff=(int16_t)(intent(a,false)-H(a,0xfec));
    return cmd==15?back(diff):!back(diff);
}
#include "follow.inc"
static bool gate(Word a,const struct Gate *g,unsigned j,float f,Word held,Word pressed,Word key){
    if(!follow_allowed(g))return false;
    /* Damage may be consumed after the action handler has shown its
       last legal frame. Accept that pending result on the next tick. */
    if(g->cmd==11){
        if(!countered||f<g->start)return false;
        play(a,g->to,g->entry,g->blend);
        return true;
    }
    /* The walking exit shows F1 on roll F35. Keep the F44 X/A
       deadline (exit F10), including taps before its own pre-window. */
    if(roll_exit(node)&&(g->cmd==1||g->cmd==2))f+=6;
    if(node==236&&g->to==340&&(buffer&HM_GATES))return false;
    if(f+follow_pre(g)<g->start||(g->end&&f>=g->end+1))return false;
    if(g->cmd==41){
        /* The armed walking drop also has a ZL+B escape. 570 permits
           ten ticks of buffering, 569 has none. Roll jumps lack this
           edge. 76 -> 78 retains forward when the lever is neutral. */
        if(!air.flying||!enough(FALL))return false;
        if(rise_recovery_edge(held,pressed,ZL|ROLL))buffer|=1u<<j;
        if(!(buffer&(1u<<j))||f<g->start)return false;
        uint16_t yaw=intent(a,false);
        if(!field_stage(a,g->to,g->entry,g->blend,true))return false;
        field.pulling=field.holding=false;field.airborne=true;
        recovery.remaining=0.f;
        face(a,yaw);node_impulse(a,g->to);stamina_cost(a);spend(FALL);
        forge_log(1,"[hammer] fall recovery f100=%u yaw=%u",(unsigned)(100*f+.5f),yaw);
        return true;
    }
    if(g->cmd==174){
        bool queued=(buffer&HM_CHARGE)&&(node<4000||g->to==4309||g->to==4310);
        if((node>=4000&&!air.flying&&(buffer&HM_GATES)&&F(a,0x13e0)>=150)||
           (!(held&key)&&!queued)||F(a,0x13e0)<=0)return false;
    }
    else if(g->cmd==12){if(!leave_slope(a))return false;}
    else if(g->cmd==8){if(!connected)return false;}
    else if(g->cmd==9){if((held&key)&&F(a,0x13e0)>0)return false;}
    else if(g->cmd==10){if(!stick(a,g->raw))return false;}
    else{
        unsigned mask=follow_mask(g->cmd);
        /* CommandFsm 143 is AtkNeutralX. Latch direction when the input
           enters its own pre-window, not on the later execution frame. */
        if((pressed&mask)&&!(g->cmd==143&&H(a,0x1410)>=50)){
            buffer|=1u<<j;
            if(mask==ROLL){
                rollOrigin=H(a,0xfec);
                rollTarget=intent(a,true);
            }
        }
        if(!(buffer&(1u<<j))||(g->cmd==5&&!(held&key)))return false;
    }
    if(f<g->start)return false;
    unsigned id=g->to;
    if(g->angle&&id!=1&&H(a,0x1410)>=50)
        steer(a,intent(a,false),(int)((g->angle*65536u+180u)/360u));
    if(g->cmd==12)play(a,H(a,0x1410)>=50?4416:4415,g->entry,g->blend);
    else if(id==2)finish(a,1,0);
    else if(armed_fall(node)&&(id==4322||id==4053))fall_attack(a,id==4322,g->blend);
    else if(id==1){
        if(g->raw==2981)return advance(a,rollTarget,g->blend);
        if(F(a,0x13e0)<150)return false;
        begin_roll(a,g);
    }else if(id==4)finish(a,1,g->raw==246?3:2);
    else if(id==5&&g->raw==4268)slide_attack(a,g->blend);
    else if(id==5&&(g->raw==4326||g->raw==4344))air_release(a,g->raw,g->blend);
    else if(id==5&&(node==4334||node==4338))release_wire(a,g->blend);
    else if(id==5)release(a,alt_spin,g->raw,g->blend);
    else{
        if(g->raw==4107)id=strength?4108:4105;
        else if(g->raw==4116)id=H(a,0x1410)>=50?4115:4120;
        else if(g->raw==4127)id=strength?4128:4125;
        else if(id==4481||id==4478){
            int count=(f>=58)+(f>=98)+(f>=126);
            /* 0x423f484. The two-count case is different from the
               audiovisual stage change at 0x4dda9e0. */
            unsigned carried=count==3?(roundStart==0?2:roundStart==1):count==2&&roundStart!=2;
            strength=true;
            init_charge(a);
            if(roundStart>=0){
                if(id==4478){chain=carried;set_level(2);}
                else set_level(carried);
            }
        }else if(id==99){
            id=strength?4298:courage?4303:4306;
            init_charge(a);
        }else if(g->raw==4279){
            /* No charge gain during 10 -> 301 / 303 / 302. */
            if(H(a,0x1410)>=50)id=stick(a,15)?4447:4448;
        }else if(g->cmd==174){
            init_charge(a);
            if(id==4462||id==4463)set_level(2);
            if(id==4094&&H(a,0x1410)>=50)id=stick(a,15)?4092:4093;
        }else if(id==340&&stick(a,15))id=338;
        else if(id==1931)id=first_step(a);
        if((id==4093||id==4448||g->raw==344)&&start_slope(a)){
            play(a,g->raw==344?4409:4411,0,10);
        }else{
            bool combo=g->cmd==8&&(buffer&HM_NEXT_A);
            play(a,id,g->entry,g->blend);
            if(combo&&bound(a)&&node==id&&move(id)->edges[0].cmd==1)buffer=1;
        }
    }
    return true;
}
static void settle_heading(Word a,unsigned source,uint16_t origin,float dt){
    if(!bound(a)||air.flying||B(a,0x2505)||node==236||node==234||node==235||
       node==239||node==4269||travelling(node))return;
    uint16_t target=H(a,0xfec);
    int delta=(int16_t)(target-origin),limit=yaw_step(dt,node);
    if(delta>=-limit&&delta<=limit)return;
    /* One budget for the old motion's steering and the incoming gate.
       A walk or run reads the lever again instead of chasing a stale aim. */
    if(source!=node&&!gait(node)&&!roll_exit(node)&&!mobile_charge(node)){
        follow_turn.target=target;
        follow_turn.active=true;
    }
    face(a,origin+(delta<0?-limit:limit));
}
static void attack(Word a,float f,Word held,Word pressed,unsigned key,float dt){
    const struct Move *m=move(node);
    /* Keep the authored late roll correction, spread over moving ticks. */
    if(m->late&&!aimed&&dt>0&&f>=(node==239?49:34)){
        int limit=(int)((m->late*65536u+180u)/360u);
        int diff=(int16_t)(intent(a,false)-H(a,0xfec));
        follow_turn.target=H(a,0xfec)+(diff>limit?limit:diff< -limit?-limit:diff);
        follow_turn.active=true;
        aimed=true;
    }
    bool turning=follow_turn.active;
    if(turning){
        steer(a,follow_turn.target,yaw_step(dt,node));
        if(H(a,0xfec)==follow_turn.target)follow_turn.active=false;
    }
    fx_frame(a,f,dt);
    motion_sound(a,motid[m->clip],f);
    hit(a,m,f);
    tick_extra(a,dt);
    if(m->flags&2){
        if(dt>0)((void (__attribute__((pcs("aapcs-vfp"))) *)(Word,float))(uintptr_t)(base+0x2a5ce4))(a,-dt);
    }
    /* Steam 60 Hz adds 1.00000202656f to its float timer. Preserve the
       strict comparison and the distinct carry case (70 + 50 == 120). */
    if(m->flags&1)add_charge(a,dt>.999f&&dt<1.001f?1.00000202656f:dt,
            node!=4309&&node!=4310&&(!(held&key)||F(a,0x13e0)<=0));
    slide_step(a,f,dt);
    if(silk_step(a,f,held,key,dt)||linked_wire(a,f,held,pressed,dt))return;
    if(held&ZL)pressed&=~(A|X);
    reserve_follow(a,m,f,held,pressed,key);
    if(node==4475){
        int count=(f>=58)+(f>=98)+(f>=126);
        if(!(held&key))roundStart=-1;
        else if(roundStart<0)roundStart=count;
        if(count!=roundCount&&roundStart>=0){
            int gain=count-roundStart;
            stage_sound(a,true,gain==3?2:gain==2?1:0,false);
        }
        roundCount=count;
    }
    /* Select the backstep before steering changes the 135 degree test. */
    bool pivot=node==4290&&stick(a,15);
    if((mobile_charge(node)&&!pivot)||roll_exit(node)||
       (!turning&&m->end==4286&&!m->hits[0].power&&(held&key)&&
        (motid[m->clip]==305||motid[m->clip]==313||motid[m->clip]==116)))
        walk_heading(a,dt);
    else if(!turning&&H(a,0x1410)>=50&&m->turn&&!gait(node)&&!pivot&&dt>0){
        if(m->turn==1&&!stick(a,15))steer(a,intent(a,false),(int)(dt*938.7347f+.5f));
        /* AngleSpeed.SlowL = .025 radians per step on Hammer slides. */
        else if(m->turn==5)steer(a,intent(a,false),(int)(dt*260.75946f+.5f));
        else if(node==4080||node==4081)steer(a,intent(a,false),(int)(dt*91.0222f+.5f));
    }
#ifdef HM_TRACE_CLOCKS
    unsigned gate_source=node;
#endif
    for(unsigned j=0;j<sizeof m->edges/sizeof *m->edges&&m->edges[j].to;j++){
        if(m->edges[j].cmd==10&&(node==4093||node==4448)&&f>=40&&!(held&key))continue;
        /* Defer stop/restart until after buttons (including Y on 843). */
        if(gait(node)&&m->edges[j].cmd==10&&m->edges[j].to!=1936)continue;
        /* In the charge loop and brake, the stick gate precedes A.
           Don't discard a same-tick charge switch at that boundary. */
        if(m->edges[j].cmd==10&&((node>=4000&&!air.flying&&(buffer&HM_GATES))||
           ((node==4290||node==4291)&&(pressed&A))))continue;
        struct FaceLead lead=face_lead;
        const struct Gate *edge=&m->edges[j];
        if(!gate(a,edge,j,f,held,pressed,key))continue;
        /* Accept late ZL over the first few frames of an ordinary ground
           swing only if the original wire window was already open. Keep
           the initial input age. Never replace a hit or charge payment. */
        if(lead.key&&lead.source&&lead.open&&(edge->cmd==1||edge->cmd==2)&&
           lead.key==follow_mask(edge->cmd)&&bound(a)&&!air.flying&&
           !edge->entry&&move(node)->hits[0].power&&!next&&!own_hit){
            lead.source=0;
            face_lead=lead;
        }
        if(bound(a)&&(node==1936||node==4293||node==4294||roll_exit(node)||
           node==4092||node==4093||node==4447||node==4448))walk_heading(a,dt);
#ifdef HM_TRACE_CLOCKS
        unsigned dest=bound(a)?node:(H(a,0x2506)==1&&(H(a,0x250a)==2||H(a,0x250a)==3)?4:0);
        forge_log(1,"[hammer] follow=%u raw=%u to=%u f100=%u book=%u",gate_source,m->edges[j].raw,dest,(unsigned)(f*100+.5f),page);
#endif
        return;
    }
    /* A forward roll can stay in MOT10 or exit to MOT14/15 on F35.
       Queue one fresh B from F40, commit at F50 (exit F16). */
    bool directional=node==234||node==235||node==239;
    if(directional&&f+10>=m->stop){
        if((held&(key|ZL|0x100))||(pressed&ROLL))buffer=0;
        else if(pressed&Y)buffer=HM_STORE;
        else if(pressed&(X|A))buffer=pressed&A?HM_NEXT_A:HM_NEXT_X;
        if(f>=m->stop&&(buffer&HM_STORE)){
            finish(a,1,H(a,0x1410)>=50?3:2);return;
        }
        if(f>=m->stop&&(buffer&(HM_NEXT_X|HM_NEXT_A))){
            play(a,buffer&HM_NEXT_A?(water?4225:4029):4027,0,10);return;
        }
    }
    if(node==236||roll_exit(node)||directional){
        const unsigned repeat=1u<<30;
        /* Side/back rolls return to idle at their own F44/F83 cut.
           Keep the last ten frames, never shorten that recovery. */
        float total=f+(roll_exit(node)?34.f:0.f);
        float commit=directional?m->stop:50.f;
        if((held|pressed)&(X|A|Y|key|ZL|0x100)||buffer&~repeat)buffer&=~repeat;
        else if(total>=commit-10&&(pressed&ROLL))buffer|=repeat;
        if(total>=commit&&(buffer&repeat)){
            buffer&=~repeat;
            if(F(a,0x13e0)>=150){
                rollOrigin=H(a,0xfec);
                rollTarget=intent(a,true);
                begin_roll(a,&(struct Gate){.raw=236,.blend=10});
                return;
            }
        }
    }
    /* Keep the authored button gates ahead of early brake and restart. */
    if(gait(node)){
        if(dt<=0)return;
        if(H(a,0x1410)<50){
            /* Enter after the five long deceleration strides. */
            if(node!=1928){play(a,1928,5,6);return;}
        }else{
            if(node==1928){play(a,first_step(a),0,6);walk_heading(a,dt);return;}
            walk_heading(a,dt);
            /* MOT16 plants the feet at F9..23 even after facing is aligned. */
            if(node==1936&&f>=8){play(a,843,0,6);return;}
            if(node==843)return;
        }
    }else if(try_climb(a))return;
    /* Only the locomotion tail can be shortened. The roll-to-charge
       303 -> 302 cut, charge accumulation and release gates stay intact. */
    if((node==4293||node==4294)&&dt>0){
        if(H(a,0x1410)<50){play(a,4291,0,10);return;}
        /* MOT300 has a dedicated sound at F12. */
        if(node==4294&&f>=13){play(a,4290,0,6);return;}
    }
    if(node==4290&&start_slope(a)){play(a,4412,0,10);return;}
    if((node==4320||node==4331)&&f<=SLIDE_LAND_END&&start_slope(a)){play(a,4414,0,10);return;}
    /* These two aerial commands precede IsGround in both ledge trees. */
    if(armed_fall(node)&&fall_land(a))return;
    if(node==4080&&f>=82&&(pressed&X))spinInput=true;
    if(node==4081||node==4082){
        if((pressed&X)&&(node==4081||f<=16))spinInput=true;
        /* The condition straddles F16. An X after it is for the
           next crossing, even while the current clip is still legal. */
        if(spinInput&&previousSpin<16&&f>=16){play(a,node==4081&&!turn?4088:4090,0,0);return;}
        previousSpin=f;
    }
    if(f<(m->stop?m->stop:lengths[m->clip]-1))return;
    if(node==4081){
        if(++turn>=2)play(a,4082,0,0);
        else transition(a,4081,0,0,false);
        return;
    }
    if(node==4286||node==4290||node==4414||node==4334||node==4338||node==4233||node==4235||node==4241)return; /* native looping LMT */
    if(air.flying&&(node==569||node==600||node==4330||node==4319||node==4341||motid[m->clip]==130||motid[m->clip]==128))return;
    if(node==4418||slide_fly(node)){
        /* Re-enter the 191 loop to give each revolution its own work. */
        float overflow=f-(lengths[m->clip]-1);
        float start=overflow/rate_for(node)*rate_for(m->end);
        transition(a,m->end,start,m->blend,false);
        if(bound(a)&&node==m->end)hit(a,move(node),start);
    }else if(node==4339||node==4337){
        /* 163 unlocks the aerial loop in its own 1.3x time base.
           Steam 50.70 + 1.235 -> 164 at (.935 / 1.3) = .72. */
        float overflow=f-(lengths[m->clip]-1);
        if(node==4339)overflow/=spin_start_rate;
        transition(a,4337,overflow,0,false);
        if(bound(a)&&node==4337)hit(a,move(4337),overflow);
    }else if(node==4115||node==4120){
        bool moving=node==4115;
        transition(a,strength?(moving?4142:4139):(moving?4073:4070),strength?14:moving?10:0,10,false);
    }else if(m->end){
        unsigned carry=m->end==4286?buffer&(HM_NEXT_A|HM_NEXT_B):0;
        transition(a,m->end,m->entry,m->blend,false);
        if(carry&&bound(a)&&node==4286){
            unsigned cmd=carry==HM_NEXT_B?24:5;
            for(unsigned j=0;j<10&&move(node)->edges[j].to;j++)
                if(move(node)->edges[j].cmd==cmd)buffer=1u<<j;
        }
    }
    else if(dt>0.f&&!air.flying&&drawn(a)&&H(a,0x1410)>=50&&
             !(pressed&(X|A|ROLL|Y|key))&&!(held&(ZL|0x100|key))&&
             (m->hits[0].power||directional||node==236||node==4043||node==4046||node==4051||
              node==4226||node==4054||motid[m->clip]==131)){
        /* Keep the outgoing pose through the walk bind, without an idle sample. */
        unsigned dest=first_step(a);
        clear(a);
        play(a,dest,0,10);
        if(!turning&&bound(a)&&node==dest)walk_heading(a,dt);
    }else finish(a,1,0);
}
static bool keep_step(Word a,Word g,Word n,Word p){
#ifdef HM_TRACE_CLOCKS
    if(g==4&&n==1&&a==owner&&a)forge_log(1,"[hammer] check floor node=%u p=%u body=%u mode=%u bound=%u group=%u gap100=%d",node,p,ground_check.actor==a,B(a,0x2505),bound(a),H(a,0x2506),(int)((F(a,0x44)-F(a,0x10f0))*100.f));
 #endif
    if(g!=4||n!=1||p!=0||ground_check.actor!=a||a!=owner||!a||!bound(a)||
       B(a,0x2505)!=2||air.flying||H(a,0x2506)!=16)return false;
    /* Carry attacks and paid cast starts. A walk or charge run must
       still leave the ledge, as must a roll or a real high drop. */
    if((move(node)->flags&3)||node==4293||node==4294||node==4290||node==4324||
       (travelling(node)&&!field_cast(node)&&!field_landing(node)))return false;
    float floor=F(a,0x10f0),gap=F(a,0x44)-floor;
    if(!(gap>30.f&&gap<=120.f))return false;
    F(a,0x44)=floor;F(a,0x1014)=0.f;B(a,0x2505)=0;
    ground_check.kept=1;
    if(!ground_check.had_request)U(a,0x2500)&=~1u;
    forge_log(1,"[hammer] kept step node=%u gap100=%u f100=%u",node,
        (unsigned)(gap*100.f+.5f),(unsigned)(F(a,0x500)*100.f+.5f));
    return true;
}

static Word allow(Word a,Word g,Word n,Word p){
#ifdef HM_TRACE_CLOCKS
    if(a&&a==owner&&g==1&&(n==137||n==138))
        forge_log(1,"[hammer] GU step node=%u old=%u/%u want=%u p=%u live=%u ground=%u mode=%u seam=%u xyz=%d,%d,%d",
            node,H(a,0x2506),H(a,0x250a),n,p,bound(a),ground_check.actor==a,B(a,0x2505),B(a,0x2ed4),
            (int)F(a,0x40),(int)F(a,0x44),(int)F(a,0x48));
#endif
    /* GU may request 1:137/138 before +0x318 (roll) or +0x31c
       (walk) even executes. Use only a real climb request on a
       supported leaf and recheck the actual crest and height. */
    if(a&&a==owner&&g==1&&(n==137||n==138)&&p==12&&bound(a)&&
       (node==236||gait(node))&&!menu_open()&&!forge_graphics_isMenuOpen()&&try_climb(a))return 0;
    /* Reserve the chord before GU can draw during the native gait tick.
       The field carrier itself uses call() and does not recurse here. */
    if(a&&a==owner&&(g==16||g==32||(g==1&&n==1))&&field_owns_chord(a))return 0;
    if(keep_step(a,g,n,p))return 0;
    if(a&&a==owner&&g==4&&ledge_carrier(n))notice_fall(a,n);
    if(a==owner&&bound(a)&&owned_mode(a)&&(g==16||(g==1&&(n==2||n==3||n==6||n==13||n==14))))return 0;
    return call(0x11765e0,a,g,n,p);
}
static bool update(Word a){
    if(a!=owner||!owned_mode(a))return false;
    Word p=pad();
    unsigned key=charge_key();
    Word held=p?U(p,0x1d0):0,pressed=p?U(p,0x1e0):0;
    if(split_keys&&(pressed&R)&&!(held&ZL))pressed|=Y;
    bool blocked=(held&0x100)||forge_graphics_isMenuOpen()||menu_open();
    if(blocked){
        field.requests=0;
        buffer=0;
        pressed=0;
        if(!bound(a)||(!(move(node)->flags&3)&&node!=4269&&node!=4447&&node!=4448&&node!=4449))held=0;
    }
    float step=F(a,0x1c);
    if(step<0||step>6)step=0;
    if(step>.9f&&step<1.1f)step=1;
    if(bound(a)){
        /* GU advances the bound clip after this handler. Dispatch hit,
           sound and command keys for the sample about to be displayed. */
        if(travelling(node)){
            float f=F(a,0x500)+step;
#ifdef HM_TRACE_CLOCKS
            unsigned source=node;
            accepted_field_command=0;
#endif
            if(node==2980||node==2988||node==2986||node==2987)fx_frame(a,f,step);
            travel_step(a,f,held,pressed,key,step);
#ifdef HM_TRACE_CLOCKS
            if(accepted_field_command&&(!bound(a)||node!=source)){
                unsigned dest=bound(a)?node:(H(a,0x2506)==1&&H(a,0x250a)==6?6:0);
                forge_log(1,"[hammer] follow=%u raw=%u to=%u f100=%u book=%u",source,accepted_field_command,
                    dest,(unsigned)(f*100.f+.5f),page);
            }
#endif
        }else{
            unsigned source=node;
            uint16_t origin=H(a,0xfec);
            attack(a,F(a,0x500)+step*rate_for(node),held,pressed,key,step);
            settle_heading(a,source,origin,step);
        }
        return true;
    }
    if(active)clear(a);
    if(H(a,0x2506)!=16||!p||F(a,0x500)>=2)return false;
    unsigned n=H(a,0x250a);
    if(!blocked&&(held&ZL)){
        if(!wire_input(a,0,0,held,pressed))finish(a,1,0);
        return true;
    }
    if(n==1||n==6||n==0){
        play(a,n==6?4034:n==0?(water?4225:4029):4027,0,10);
        if(n!=6&&bound(a))remember_face(a,0,0,held,pressed);
        return true;
    }
    if(n==7||n==17||n==28){
        if(split_keys&&!(held&ZR)){finish(a,1,2);return true;}
        init_charge(a);
        play(a,start_slope(a)?4410:4131,0,10);return true;
    }
    return false;
}
static Word tick(Word a,Word b,Word c,Word d){
    /* The GU crouch and the running draw can route X+A+R to 16:28
       before the onUpdate check of the sheathed chord. */
    if(a==owner&&!active&&!B(a,0x2505)&&H(a,0x2506)==16&&H(a,0x250a)==28&&(!B(a,5)||F(a,0x500)<2.f)){
        Word p=pad(),held=p?U(p,0x1d0):0;
        if(!(held&(ZL|0x100))&&(held&charge_key())&&!forge_graphics_isMenuOpen()&&!menu_open()){
            call(0x2a2560,a,1,0,0);init_charge(a);
            play(a,start_slope(a)?4410:4131,0,10);return 0;
        }
    }
    if(a==owner&&H(a,0x2506)==16&&update(a))return 0;
    Word result=call(0x2b8178,a,b,c,d);
    if(a==owner&&H(a,0x2506)==16&&!active&&F(a,0x500)<1.f)update(a);
    return result;
}
static bool stand_command(Word a){
    /* 232 tests Side Smash, overhead, then hold. GU may advance from
       idle to 2:0 before dispatching a same-tick stick + X/A/R. */
    Word p=pad();
    Word key=charge_key();
    if(!p||(U(p,0x1d0)&0x100)||forge_graphics_isMenuOpen()||menu_open())return false;
    Word keys=U(p,0x1e0);
    if(U(p,0x1d0)&ZL){
        if(wire_input(a,0,0,U(p,0x1d0),keys))return true;
        return (keys&(X|A))!=0;
    }
    if(split_keys&&(keys&R)){finish(a,1,2);return true;}
    unsigned id=(keys&A)?(water?4225:4029):(keys&X)?4027:
        (U(p,0x1d0)&key)&&F(a,0x13e0)>0?4059:0;
    if(!id)return false;
    if(id==4059){
        init_charge(a);
        if(H(a,0x2506)==2&&start_slope(a))id=4409;
    }
    play(a,id,0,10);
    if(id!=4059&&bound(a))remember_face(a,0,0,U(p,0x1d0),keys);
    return true;
}
static void walk_rate(Word a){F(a,0x273c)=F(a,0x14b0)=F(a,0x50c)=1.f;}
static Word walk(Word a,Word b,Word c,Word d){
    if(a!=owner||!drawn(a)||H(a,0x250a))return call(0x2e5810,a,b,c,d);
    uint16_t yaw=H(a,0xfec);
    if(!bound(a)||!gait(node)){
        unsigned id=first_step(a);
        Word result=call(0x2e5810,a,b,c,d);
        if(H(a,0x2506)!=2||H(a,0x250a)||!drawn(a)||H(a,0x4b4)!=0x504)return result;
        face(a,yaw);
        if(stand_command(a))return result;
        play(a,id,0,10);
        if(bound(a)){walk_rate(a);walk_heading(a,1.f);}
        return result;
    }
    if(node!=1928&&H(a,0x1410)>=50){
        Word p=pad();
        if(p&&!(U(p,0x1d0)&(charge_key()|0x100|ZL))&&!(U(p,0x1e0)&(X|A|Y|ROLL))&&
           !menu_open()&&!forge_graphics_isMenuOpen()&&try_climb(a))return 0;
        Word result=call(0x2e5810,a,b,c,d);
        if(!bound(a)||!drawn(a))return result;
        face(a,yaw);
    }
    walk_rate(a);
    update(a);
    return 0;
}
static bool binding_roll;
static Word __attribute__((pcs("aapcs-vfp"))) bind(Word a,Word layer,Word motion,Word flags,float blend,float start,float rate){
    PlayMotion native=(PlayMotion)(uintptr_t)(base+0x2a1d8c);
    if(a==owner&&a&&!layer&&!B(a,0x2505)&&(H(a,0x2506)==1||(H(a,0x2506)==2&&motion==5001))){
        unsigned n=H(a,0x250a);
        if(binding_roll&&(motion==28||motion==5011)&&n==6&&rollId){
            binding_roll=false;
            face(a,rollYaw);
            motion=5000+slots[move(rollId)->clip];
            flags|=0x81;
            blend=rollBlend>2?rollBlend-2.f:0.f;
            start=1;rate=1;
        }else if(motion==5001&&n<=2&&(B(a,0x2749)&1)){
#ifdef HM_TRACE_CLOCKS
            if(H(a,0x2508)==1&&H(a,0x250c)==137)
                forge_log(1,"[hammer] idle bind from GU climb mode=%u start100=%u",B(a,0x2505),(unsigned)(start*100.f));
#endif
            motion=5000+slots[0];flags|=0x81;
            if(blend<8.f)blend=8.f;
        }else if((motion==5002&&n==1)||(motion==5003&&n==2)||(motion==5009&&n==3)){
            motion=5000+slots[n==2&&H(a,0x1410)>=50?3:n];flags|=0x81;
            if(start==0.f)start=1.f;
        }
    }
    return native(a,layer,motion,flags,blend,start,rate);
}
static void recover_idle(Word a){
    /* A get-up sometimes binds native 5001 before GU sets DRAWN. */
    if(!native_drawn_idle(a))return;
    PlayMotion fn=(PlayMotion)(uintptr_t)U(U(a,0),0xc4);
#ifdef HM_TRACE_CLOCKS
    forge_log(1,"[hammer] idle late prev=%u/%u clock100=%u",H(a,0x2508),H(a,0x250c),(unsigned)(F(a,0x500)*100.f));
#endif
    fn(a,0,5001,0x81,8.f,0.f,1.f);
}
static Word evade(Word a,Word b,Word c,Word d){
    if(a!=owner||!drawn(a))return call(0x2cbfcc,a,b,c,d);
    if(bound(a)&&update(a))return 0;
    if(!H(a,0x250a)&&resting(a)==1&&stand_command(a))return 0;
    if(!rollId){
        unsigned from=H(a,0x2508),prev=H(a,0x250c);
        if(B(a,5)||!((from==1&&!prev)||(from==2&&prev<=3)))return call(0x2cbfcc,a,b,c,d);
        rollId=236;rollBlend=10;rollYaw=intent(a,false);
    }
    binding_roll=true;
    Word result=call(0x2cbfcc,a,b,c,d);
    if(!binding_roll&&H(a,0x2506)==1&&H(a,0x250a)==6&&drawn(a)&&H(a,0x4b4)==0x500+slots[move(rollId)->clip]){
        face(a,rollYaw);
        play(a,rollId,0,rollBlend);
    }
    binding_roll=false;rollId=0;
    return result;
}
/* GU owns draw and sheath. Keep a short tap only across the immediate
   return to grounded idle, never across another action or hunter. */
static struct {Word key;unsigned from;float ttl;} handoff;
static void draw_follow(Word a){
    Word p=pad();
    unsigned n=H(a,0x250a);
    if(!p||active||B(a,0x2505)||H(a,0x2506)!=1||n>3||
       (U(p,0x1d0)&(0x100|ZL))||menu_open()||forge_graphics_isMenuOpen()){
        handoff.key=0;return;
    }
    Word press=U(p,0x1e0);
    if(handoff.key&&(handoff.ttl-=F(a,0x1c))<0)handoff.key=0;
    if(n){
        if(n!=handoff.from)handoff.key=0;
        Word tap=press&(n==1?(X|A|ROLL|Y|(split_keys?R:0)):X);
        if(tap){
            handoff.key=tap;handoff.from=n;handoff.ttl=12;
        }
        return;
    }
    Word tap=handoff.key;
    handoff.key=0;
    if(!tap||(press&(X|A|Y|ROLL|R|ZR)))return;
    if(handoff.from!=1){
        if(!drawn(a)&&!(U(p,0x1d0)&(A|R|ZR)))finish(a,1,1);
    }else if(drawn(a)){
        if(tap&(Y|R))finish(a,1,H(a,0x1410)>=50?3:2);
        else if(tap&(X|A))play(a,tap&A?(water?4225:4029):4027,0,10);
        else if(F(a,0x13e0)>=150){
            rollOrigin=H(a,0xfec);rollTarget=intent(a,true);
            begin_roll(a,&(struct Gate){.raw=236,.blend=10});
        }
    }
}
#include "hammer_line.inc"
EXPORT void forge_onLoad(PluginInitParam *p){
    const char *s="Rise Hammer 0.8.6";
    p->major=2;p->minor=p->patch=0;
    for(unsigned i=0;i<sizeof p->name;i++)if(!(p->name[i]=s[i]))break;
}
EXPORT void forge_onInit(void){base=forge_mem_getMainTextAddr();install_hud();install_hammer_line();}
EXPORT void forge_onUpdate(float dt){
    (void)dt;
    static int installed;
    if(!base||installed<0)return;
    if(!installed){
        Word vt=base+VT;
        const unsigned slots[]={0x320,0x2f8,0x318,0xc4,0x31c,0x94,0x33c},orig[]={0x2b8178,0x11765e0,0x2cbfcc,0x2a1d8c,0x2e5810,0x1176570,0x2c8110};
        static const void *const repl[]={tick,allow,evade,bind,walk,struck,ledge_update};
        enum { sites=sizeof slots/sizeof *slots };
        static Patch patches[sites];
        installed=-1;
        for(unsigned i=0;i<sites;i++)if(U(vt,slots[i])!=base+orig[i])return;
        for(unsigned i=0;i<sites;i++){
            patches[i]=forge_patch_create((void*)(vt+slots[i]),&repl[i],4,0);
            if(patches[i].address)forge_patch_enable(&patches[i]);
            if(U(vt,slots[i])!=(Word)repl[i]){
                for(unsigned j=0;j<=i;j++)if(patches[j].address)forge_patch_disable(&patches[j]);
                return;
            }
        }
        Word site=base+0x3078b8;
        if((U(site,0)==0xe92d4bf0&&U(site,4)==0xe28db018)||
           (U(site,0)==0xe51ff004&&U(site,4)&&!(U(site,4)&3)))
            forge_hook_create((void*)site,(void*)place,(void**)&original_place);
        if(!original_place||!install_mechanics()){
            for(unsigned j=0;j<sites;j++)forge_patch_disable(&patches[j]);
            forge_log(2,"[hammer] incompatible equipment or combat hooks, GU retained");
            return;
        }
        install_root();
        install_quest_arts();
        if(!arts_ready){
            for(unsigned j=0;j<sites;j++)forge_patch_disable(&patches[j]);
            forge_log(2,"[hammer] incompatible quest arts hooks, GU retained");
            return;
        }
        install_menu();
        install_status();
        installed=1;
        forge_log(1,"[hammer] v0.8.9 registered");
    }
    bool options_ok=choices();
    Word stage=U(base,0x188ca48),m=U(base,0x1885b58);
    bool in_quest=stage&&call(0x3f8634,stage,0,0,0)==1;
    options_ok=use_quest_style(in_quest,options_ok);
    Word a=m&&in_quest?call(0x2772c4,m,0,0,0):0;
    Word live=a;
    Word equip=a?U(a,0x13c4):0;
    if(!equip||B(equip,1236)!=2||B(equip,1241)||U(a,0)!=base+VT||U(a,0x13c8))a=0;
    Word res=a?U(a,0xf18):0,cur=res?U(res,0x64):0;
    if(a&&a==owner&&(!options_ok||!H(a,0x13d6)||cur!=bank))clear(a);
    if(!options_ok||(a&&!H(a,0x13d6)))a=cur=0;
    if(cur!=bank||a!=owner){
        quest_ended=false;landing_run.actor=0;
        mount.actor=0;back_pose.actor=0;bank=cur;owner=matches(cur)&&has_shapes(a)?a:0;
        stride.pending=false;
        own_hit=carry_hit=false;
        handoff.key=0;active=0;next=0;strength=false;charge=0;level=0;chain=0;rollId=0;reset_sound();
        countered=extra.live=extra.spent=extra.pending=false;
        reset_wires();air.flying=false;ledge.actor=0;climb.actor=0;
        field.requests=0;field.pulling=field.holding=false;
        extra.last_primary=impact_count=overlap_mask=0;
        if(owner){apply_page(0);forge_log(1,"[hammer] ready %x",owner);}
    }
    if(art_owner&&(art_owner!=owner||art_record!=equip))release_quest_arts(live);
    hud_visible=false;
    if(owner){
        resume_run(owner);
        sync_quest_arts(owner);
        resource_step(owner,F(owner,0x1c));
        impact_step(owner,F(owner,0x1c));
        if(active&&(!bound(owner)||!owned_mode(owner)))clear(owner);
        if(ledge.actor&&H(owner,0x2506)!=4)ledge.actor=0;
        /* After victory GU goes from 512:2 back to idle for the results
         * shot. The two return-to-camp actions (0 and 1) resume play.
         * The supply and delivery prompts occupy the bottom HUD strip. */
        unsigned g=H(owner,0x2506),n=H(owner,0x250a);
        if(g==512&&(n==2||n==5))quest_ended=true;
        hud_visible=!quest_ended&&g<512&&B(owner,0x1054)!=0xff&&
                    !(g==1&&(n==112||n==113));
        if(!quest_ended){
            fx_load();
            draw_follow(owner);
            field_command(owner);
            if(!active)recover_idle(owner);
        }
        if(quest_ended)handoff.key=0;
        update_sound(owner,resting(owner));
    }
    hammer_line_step(owner&&!quest_ended&&bound(owner)?owner:0);
    update_hammer_hud(owner?F(owner,0x1c):0.f);
}
