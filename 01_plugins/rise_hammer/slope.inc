/* Rise supplies a slide material bit. GU supplies the triangle, the
   floor type and the resolved movement. Use the five-degree entry on
   walkable downhill faces, never the near-vertical side of a ledge. */
static bool slope_face(Word a,uint16_t heading,float limit){
    if(B(a,0x2505)||B(a,0x2ed4)||B(a,0x1062))return false;
    float x=F(a,0x1080),y=F(a,0x1084),z=F(a,0x1088);
    if(!(y>=.64f&&y<=1.001f))return false;
    float along=x*hm_hud_sine(heading)+z*hm_hud_sine(heading+16384u);
    /* Project the normal into the vertical plane of travel. */
    return along>0.f&&along>limit*wire_length(along,y,0);
}
static bool slide_wall(Word a,uint16_t heading){
    /* 455f120, 47d0080 and 526527c all call the same Rise 0.8 m
       check. Use GU's climb ray (2e7d34) on the current area. GU
       needs a height for the horizontal ray; use waist height. */
    Word world=U(base,0x21270e0),area=B(a,0x1054);
    if(!area||area>=32||!world||(world&3)||B(a,0x2505))return false;
    Word site=base+0x1831cc;
    if(!((U(site,0)==0xe92d4070&&U(site,4)==0xe24dd018)||
         (U(site,0)==0xe51ff004&&U(site,4)&&!(U(site,4)&3))))return false;
    typedef Word (*Ray)(Word,Word,float*,float*,Word,float*,float*,Word,Word);
    float dx=hm_hud_sine(heading),dz=hm_hud_sine(heading+16384u);
    float from[4] __attribute__((aligned(16)))={F(a,0x40),F(a,0x44)+80.f,F(a,0x48),0};
    float to[4] __attribute__((aligned(16)))={from[0]+80.f*dx,from[1],from[2]+80.f*dz,0};
    float hit[4] __attribute__((aligned(16)))={0},normal[4] __attribute__((aligned(16)))={0};
    if(((Ray)(uintptr_t)site)(world,a,from,to,area,hit,normal,0,2)!=1)return false;
    float dist=(hit[0]-from[0])*dx+(hit[2]-from[2])*dz;
    if(!(dist>=0.f&&dist<=80.01f&&normal[1]>-.64f&&normal[1]<.64f&&
         normal[0]*dx+normal[2]*dz<-.15f))return false;
#ifdef HM_TRACE_CLOCKS
    forge_log(1,"[hammer] slide wall leaf=%u cm100=%u area=%u",node,(unsigned)(100.f*dist+.5f),area);
#endif
    return true;
}
static bool start_slope(Word a){
    if(H(a,0x1410)<50)return false;
    uint16_t yaw=intent(a,false);
    return slope_face(a,yaw,slopeSinStart)&&!slide_wall(a,yaw);
}
static bool slide_move(unsigned id){return id>=4409&&id<=4416;}
static bool slide_jump(unsigned id){return id>=4329&&id<=4331;}
static bool slide_fly(unsigned id){return id==4420||id==4419;}
static void slide_entry(Word a,unsigned prev,unsigned id){
    if(!slide_move(id)&&!slide_jump(id)){
        slide.speed=slide.outside=0.f;
        return;
    }
    if(!slide_move(prev)&&!slide_jump(prev)){
        slide.speed=slide.outside=0.f;
        slide.stuck=0.f;
    }
    if(id==4415||id==4416){slide.speed=slide.outside=0.f;return;}
    /* SlidingAddSpeed.start floors the retained slide speed on 186
       and 124..126. The jump clips also have IgnoreChangeMotionSpeed. */
    if((id==4414||slide_jump(id))&&slide.speed<slopeStartSpeed)slide.speed=slopeStartSpeed;
    if(id==4414)F(a,0x50c)=F(a,0x14b0)=slide.speed;
    if(id==4411&&slide.speed<slopeEscapeStartSpeed)slide.speed=slopeEscapeStartSpeed;
    if(id==4329){
        /* AccelVariableSetSpeed uses last horizontal displacement over
           elapsed frames, clamped to 0.50 m. Keep the actual GU stride. */
        float v=slide.dx;
        if(!(v>=0.f&&v<=50.f))v=v>50.f?50.f:0.f;
        impulse(a,H(a,0xfec),jump4329[0],v+jump4329[1],jump4329[2]);
    }
    slide.x=F(a,0x40);slide.z=F(a,0x48);
}
static void slide_step(Word a,float f,float dt){
    if(!(dt>0.f))return;
    if(!slide_move(node)&&!slide_jump(node))return;
    float x=F(a,0x40),z=F(a,0x48);
    slide.dx=wire_length(x-slide.x,0,z-slide.z)/dt;
    slide.x=x;slide.z=z;
    if(node==4414||slide_jump(node)){
        float sec=dt/60.f;
        if(air.flying)slide.speed-=slopeFlySubSpeed*sec;
        else if(slope_face(a,H(a,0xfec),slopeSinEnd)){
            slide.speed+=slopeAddSpeed*sec;
            slide.outside=0.f;
        }else{
            slide.speed-=slopeSubSpeed*sec;
            slide.outside+=dt;
        }
        if(slide.speed<1.f)slide.speed=1.f;
        if(slide.speed>slopeMaxSpeed)slide.speed=slopeMaxSpeed;
        if(node==4414)F(a,0x50c)=F(a,0x14b0)=slide.speed;
    }
    if(node==4413||node==4414){
        if(f>2.f&&slide.dx<.6f)slide.stuck+=dt;
        else slide.stuck=0.f;
    }
}
static bool leave_slope(Word a){
    return slide.outside>=slopeKeepTime*60.f||slide.stuck>=3.f||
           B(a,0x2ed4)||B(a,0x1062)||slide_wall(a,H(a,0xfec));
}
static void slide_attack(Word a,unsigned blend){
    wire_level=level;
    play(a,4418,0,blend);
    if(bound(a)&&node==4418)stage_sound(a,strength,wire_level,true);
    set_level(0);chain=0;
}
