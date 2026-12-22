/* Step transitions are present only on the leaves listed in step_from.
   GU has continuous triangles instead of Rise's StepClimbData. Query
   the current GU zone with the same floor resolver as GU 0x2a81dc.
   No relocation of a player or writes to the collision result buffer. */
static int climb_select(unsigned from,float height){
    const unsigned short *order=step_from[index_of[from]];
    for(unsigned j=0;j<3&&order[j];j++){
        unsigned i=order[j]-1,t=i%3;
        if(height>=step_band[t][0]&&height<=step_band[t][1])return (int)i;
    }
    return -1;
}
static float climb_floor(Word a,Word area,Word world,float dx,float dz,float length,float start){
    typedef float (__attribute__((pcs("aapcs-vfp"))) *Floor)(Word,Word,float*,float*,Word,uint8_t*,Word,Word,Word);
    float pos[4] __attribute__((aligned(16)))={F(a,0x40)+dx*length,start+302.f,F(a,0x48)+dz*length,0};
    uint8_t valid=0;
    float floor=((Floor)(uintptr_t)(base+0x1813bc))(world,a,pos,0,area,&valid,0,0,0);
    return valid?floor-start:-10000.f;
}
static bool start_climb(Word a,unsigned choice,float height){
    const unsigned id[]={566,567,816,4311,4313,4316};
    unsigned from=node;
    float origin=F(a,0x44);
    if(choice>=6)return false;
    play(a,id[choice],0,10);
    if(!bound(a)||node!=id[choice])return false;
    climb.actor=a;climb.area=B(a,0x1054);climb.index=choice;
    climb.origin=origin;climb.height=height;
    climb.offset=0;
    forge_log(1,"[hammer] climb from=%u to=%u h100=%u area=%u",from,node,(unsigned)(height*100.f+.5f),climb.area);
    return true;
}
static bool try_climb(Word a){
    if(!step_from[index_of[node]][0]||B(a,0x2505)||air.flying||!(B(a,0x2749)&1)||
       !H(a,0x13d6)||F(a,0x1c)<=0.f||B(a,0x1062))return false;
    unsigned area=B(a,0x1054);
    bool roll=node==236||node==4269||node==2982;
    if(!area||area>=32||(!roll&&H(a,0x1410)<50))return false;
    uint16_t yaw=H(a,0xfec);
    if(!roll&&back((int16_t)(intent(a,false)-yaw)))return false;
    Word world=U(base,0x21270e0);
    if(!world||(world&3))return false;
    float x=hm_hud_sine(yaw),z=hm_hud_sine(yaw+16384u);
    float start=F(a,0x44);
    /* GU checks its forward 60 cm on a walk before dispatching 1:137.
       Cover one walking stride so the existing gait can take its edge. */
    float near=climb_floor(a,area,world,x,z,gait(node)?68.f:50.f,start);
    if(!(near>=step_band[0][0]&&near<=step_band[2][1]))return false;
    float top=climb_floor(a,area,world,x,z,100,start);
    float end=climb_floor(a,area,world,x,z,140,start);
#ifdef HM_TRACE_CLOCKS
    forge_log(1,"[hammer] scan stair=%u near=%d top=%d end=%d x=%d y=%d z=%d",node,
        (int)near,(int)top,(int)end,(int)F(a,0x40),(int)start,(int)F(a,0x48));
#endif
    /* The top of a tall step can be beyond the one-metre sample.
       Check the final 14 cm of the shelf separately. Do not accept
       a continuously rising wall or a height above the source bands. */
    if(top>=step_band[1][0]&&end>top+24.f&&end>=step_band[2][0]&&end<=step_band[2][1]){
        float lip=climb_floor(a,area,world,x,z,126,start);
        if(lip>=step_band[2][0]&&lip<=step_band[2][1]&&end>=lip-8.f&&end<=lip+8.f)
            top=lip;
    }
    /* Require a crest. A long continuous ramp, a wall without a ledge,
       a hole in the collision mesh, or a different area belongs to GU. */
    if(!(top>=near-18.f&&end>=top-25.f&&end<=top+24.f&&end<=step_band[2][1]))return false;
    if((end-top)*100.f>=top*36.f)return false; /* constant grade */
    int choice=climb_select(node,top);
    return choice>=0&&start_climb(a,(unsigned)choice,top);
}
