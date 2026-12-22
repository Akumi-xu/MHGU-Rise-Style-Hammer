/* Restore native mount before the next pass. */
static Call original_place;
static struct {Word actor,model,local[8],prev,joint,kind,cache,scale[3];bool scaled;} mount;
static struct {Word actor,model,local[8],kind,scale[3];} back_pose;
static void attach(Word model,Word a,Word joint){
    ((Call)(uintptr_t)U(U(model,0),0x48))(model,a,joint,0);
}
static Word place(Word model,Word a,Word c,Word d){
    if(!a||!model||a!=owner||model!=U(a,0x23a0)||U(model,0x30)!=a)
        return original_place(model,a,c,d);
    unsigned rest=resting(a);
    /* GU 1:137/138 can finish on 5001 without calling bind. The model
       pass precedes recover_idle by one render. Use the same grip on
       this first sample, without changing motion inside model placement. */
    if(!rest&&native_drawn_idle(a)&&F(a,0x500)<1.f)rest=1;
#ifdef HM_TRACE_CLOCKS
    if(H(a,0x2506)==1&&((!H(a,0x250a)&&H(a,0x2508)==1&&H(a,0x250c)==137&&F(a,0x500)<3.f)||
       (H(a,0x250a)==137&&F(a,0x500)>=34.f)))
        forge_log(1,"[hammer] idle model action=%u mode=%u slot=%u rest=%u f100=%u",H(a,0x250a),
            B(a,0x2505),H(a,0x4b4),rest,(unsigned)(F(a,0x500)*100.f));
#endif
    bool on=(bound(a)&&!travelling(node))||rest;
    if(mount.actor==a&&mount.model==model){
        for(unsigned i=0;i<8;i++)U(model,0x40+i*4)=mount.local[i];
        if(mount.scaled)for(unsigned i=0;i<3;i++){
            if(U(model,0x60+4*i)==back_pose.scale[i])U(model,0x60+4*i)=mount.scale[i];
        }
        mount.scaled=false;
        U(model,0x13c8)=mount.prev;
        U(model,0x13cc)=mount.joint;
        U(model,0x13d4)=mount.kind;
        U(model,0x1408)=mount.cache;
        if(!on&&mount.joint<255)attach(model,a,mount.joint);
        mount.actor=0;
    }
    Word result=original_place(model,a,c,d);
    /* Keep GU's own back transform for this exact equipment. WeaponHold
       chooses the parent. Never reuse a wrist curve under a different bone. */
    if(U(model,0x13cc)==2&&!drawn(a)&&!B(a,0x2505)&&!rest&&!on&&
       (H(a,0x2506)==1||H(a,0x2506)==2)&&!H(a,0x250a)&&F(model,0x60)>0.f){
        back_pose.actor=a;back_pose.model=model;back_pose.kind=U(model,0x13d4);
        for(unsigned i=0;i<3;i++)back_pose.scale[i]=U(model,0x60+i*4);
        for(unsigned i=0;i<8;i++)back_pose.local[i]=U(model,0x40+i*4);
    }
    if(!on)return result;
    unsigned clip=rest?rest-1:move(node)->clip;
    float frame=F(a,0x500);
    unsigned last=lengths[clip]-1;
    unsigned index=frame>0?(frame>=last?last:(unsigned)frame):0;
    unsigned pos=gripBase[clip]+index,id=grip_id[pos],joint=grip[id].joint;
    if(joint==2&&(back_pose.actor!=a||back_pose.model!=model)){
        if(U(model,0x13cc)==2)attach(model,a,2);
        return result;
    }
    mount.actor=a;mount.model=model;
    mount.prev=U(model,0x13c8);mount.joint=U(model,0x13cc);
    mount.kind=U(model,0x13d4);mount.cache=U(model,0x1408);
    for(unsigned i=0;i<8;i++)mount.local[i]=U(model,0x40+i*4);
    mount.scaled=back_pose.actor==a&&back_pose.model==model&&
        ((rest==2&&frame<SCALE_DRAW)||(rest==3&&frame>=SCALE_SHEATHE)||
         (rest==4&&frame>=SCALE_RUN_SHEATHE));
    if(mount.scaled)for(unsigned i=0;i<3;i++){
        mount.scale[i]=U(model,0x60+4*i);
        U(model,0x60+4*i)=back_pose.scale[i];
    }
    if(joint==2){
        for(unsigned i=0;i<8;i++)U(model,0x40+4*i)=back_pose.local[i];
        U(model,0x13c8)=mount.joint;U(model,0x13cc)=2;
        U(model,0x13d4)=back_pose.kind;U(model,0x1408)=0;
        attach(model,a,2);
        return result;
    }
    const float *pose=grip[id].v;
    unsigned after=index<last?grip_id[pos+1]:id;
    /* A hold change takes effect at the integer sample. During the
       preceding fraction, interpolate the outgoing wrist up to that
       instant, without ever blending across parents. */
    if(grip[after].joint!=joint){
        for(unsigned i=0;i<sizeof grip_tail/sizeof *grip_tail;i++)
            if(grip_tail[i].frame==pos){after=grip_tail[i].pose;break;}
    }
    float frac=grip[after].joint==joint&&index<last&&frame>0?frame-index:0.f;
    const float *other=frac>0?grip[after].v:pose;
    for(unsigned i=0;i<3;i++)F(model,0x40+i*4)=pose[i]+(other[i]-pose[i])*frac;
    float dot=0,mag=0,q[4];
    for(unsigned i=3;i<7;i++)dot+=pose[i]*other[i];
    for(unsigned i=0;i<4;i++){
        q[i]=pose[i+3]*(1.f-frac)+other[i+3]*(dot<0?-frac:frac);
        mag+=q[i]*q[i];
    }
    float norm=mag>0?1.f/__builtin_sqrtf(mag):1.f;
    for(unsigned i=0;i<4;i++)F(model,0x50+i*4)=q[i]*norm;
    U(model,0x13c8)=mount.joint;U(model,0x13cc)=joint;
    U(model,0x13d4)=1;U(model,0x1408)=0;
    attach(model,a,joint);
    return result;
}
