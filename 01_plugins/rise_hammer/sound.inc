/* MOT frames are local to the selected source clip, including nonzero
   entries. A request is consumed once, even during a long hit-stop. */
struct SoundKey {uint16_t mid,frame,first,count;};
#include "sound.h"
static struct {
    Word archive,requests;
    unsigned mid,index;
    float frame;
    bool loop,hang;
    unsigned swap_area;
    float swap_wait;
} snd;
static bool audio_path(Word p){
    const char path[]="sound/se/forge/rise_hammer/snd_hm";
    for(unsigned i=0;i<sizeof path;i++){
        char c=B(p,8+i);
        if((c=='\\'?'/':c)!=path[i])return false;
    }
    return true;
}
static bool audio_ready(void){
    if(snd.requests)return true;
    if(!snd.archive){
        Word m=U(base,0x2126a64);
        if(!m)return false;
        typedef Word (*Load)(Word,Word,const char*,Word);
        snd.archive=((Load)(uintptr_t)U(U(m,0),0x30))(m,base+0x2124df0,"arc/forge/rise_hammer_audio",1);
    }
    if(!snd.archive||(B(snd.archive,0x50)&0x51)!=1)return false;
    Word objects=U(snd.archive,0x64);
    for(unsigned i=0;objects&&i<U(snd.archive,0x68);i++){
        Word p=U(objects,4*i);
        if(p&&U(p,0)==base+0x1794210&&(B(p,0x50)&0x51)==1&&audio_path(p)&&U(p,0x68)==HM_HANG_STOP+1){
            snd.requests=p;
            forge_log(1,"[hammer] audio ready count=%u",HM_HANG_STOP+1);
            return true;
        }
    }
    return false;
}
static void emit(Word a,unsigned number){
    Word manager=U(base,0x1896f5c);
    if(!manager||number>HM_HANG_STOP||!audio_ready())return;
    if(number==HM_LOOP||number==HM_STOP){
        if(snd.loop==(number==HM_LOOP))return;
        snd.loop=number==HM_LOOP;
    }
    if(number==HM_HANG||number==HM_HANG_STOP){
        if(snd.hang==(number==HM_HANG))return;
        snd.hang=number==HM_HANG;
    }
    if(number==HM_HANG_TAIL){
        if(!snd.hang)return;
        emit(a,HM_HANG_STOP);
    }
    typedef void (*Play)(Word,unsigned,Word,unsigned,Word,const float*,Word);
    const float *pos=(const float*)(uintptr_t)(a+0x40);
    ((Play)(uintptr_t)(base+0x4ee980))(manager,B(a,0x111a)?13:12,snd.requests,number,a,pos,a);
    forge_log(1,"[hammer] sound=%u mot=%u f=%u",number,snd.mid,(unsigned)snd.frame);
}
static void stop_sound(Word a){
    if(snd.loop)emit(a,HM_STOP);
    if(snd.hang)emit(a,HM_HANG_TAIL);
    snd.mid=0;
}
static void reset_sound(void){
    snd.archive=snd.requests=0;
    snd.loop=snd.hang=false;snd.mid=0;snd.swap_wait=0.f;
}
static unsigned variant(unsigned n){
    static Word seed=0x2b5aee8d;
    if(n==1)return 0;
    seed^=seed<<13;seed^=seed>>17;seed^=seed<<5;
    return (unsigned)(((uint64_t)seed*n)>>32);
}
#define KEY_COUNT (sizeof sound_keys/sizeof *sound_keys)
static void motion_sound(Word a,unsigned mid,float f){
    if(mid!=snd.mid)return;
    if(f+.25f<snd.frame)snd.index=0;
    bool counter=mid==174&&snd.frame<2.f&&f>=2.f;
    bool burst=mid==193&&snd.frame<66.f&&f>=66.f;
    snd.frame=f;
    if(burst)emit(a,HM_BURST);
    if(counter)emit(a,HM_WATER);
    while(snd.index<KEY_COUNT){
        const struct SoundKey *q=&sound_keys[snd.index];
        if(q->mid>mid||(q->mid==mid&&q->frame>f))break;
        snd.index++;
        if(q->mid==mid)emit(a,q->first+variant(q->count));
    }
}
static void begin_sound(Word a,unsigned mid,float start){
    stop_sound(a);
    snd.mid=mid;snd.index=0;snd.frame=start;
    while(snd.index<KEY_COUNT){
        const struct SoundKey *q=&sound_keys[snd.index];
        if(q->mid>mid||(q->mid==mid&&q->frame>=start))break;
        snd.index++;
    }
    motion_sound(a,mid,start);
}
static void update_sound(Word a,unsigned rest){
    if(!snd.requests)audio_ready();
    if(snd.swap_wait>0.f){
        float dt=F(a,0x1c);
        if(B(a,0x1054)!=snd.swap_area)snd.swap_wait=0.f;
        else if(dt>0.f&&dt<=6.f){
            snd.swap_wait-=dt;
            if(snd.swap_wait<=0.f)emit(a,HM_RETURN);
        }
    }
    if(active)return;
    if(!rest){if(snd.mid)stop_sound(a);return;}
    unsigned m=motid[rest-1];
    if(snd.mid!=m)begin_sound(a,m,0);
    motion_sound(a,m,F(a,0x500));
}
static void stage_sound(Word a,bool blue,unsigned lv,bool release){
    if(lv>2)return;
    unsigned id=epv[(release?2:0)+(blue?1:0)][lv];
    emit(a,id);
    forge_log(1,"[hammer] cue=%u blue=%u release=%u stage=%u mot=%u",id,blue,release,lv+1,snd.mid);
}
static void charge_sound(Word a,unsigned lv){stage_sound(a,strength,lv,false);}
static void on_entry_sound(Word a,unsigned prev,unsigned id){
    /* Courage starts on 147/148 immediately. A retained charge during
       the special evasion has already played its start cue. */
    if(prev==4485||((id==4334||id==4338)&&continued_charge))return;
    if(prev==4447||prev==4448||prev==4449||prev==4478)return;
    if(id==4307||id==4304||id==4299||id==4481||id==4478||id==4309||id==4310||
       /* 305 and 313 are recovery starts too. An existing hold, including a
          carried charge from 196, must not play a second start on movement. */
       ((move(id)->flags&1)&&!(move(prev)->flags&3)&&prev!=4481))charge_sound(a,level);
}
