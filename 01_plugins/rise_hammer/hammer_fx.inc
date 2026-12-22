/* Same private group-2 PEL registration as Rise CB. Only the private silk strip needs a live handle. */
static struct { Word arc,manager,handle,silk; float last,pulse,accent; unsigned pending; bool failed; } hfx;
static void fx_load(void){
    Word manager=U(base,0x18509e8),resources=U(base,0x2126a64);
    if(!manager||!resources||hfx.failed||manager!=U(base,0x188a0d4)||U(manager,0)!=base+0x1731534)return;
    if(hfx.manager==manager&&hfx.handle)return;
    if(!hfx.arc){
        typedef Word (*Load)(Word,Word,const char*,Word);
        hfx.arc=((Load)(uintptr_t)U(U(resources,0),0x30))(resources,base+0x2124df0,"arc/forge/rise_hammer_fx",1);
        if(!hfx.arc){hfx.failed=true;return;}
    }
    if(B(hfx.arc,0x50)&0x50){hfx.failed=true;return;}
    if(!(B(hfx.arc,0x50)&1))return;
    Word objects=U(hfx.arc,0x64),count=U(hfx.arc,0x68),pel=0;
    if(!objects||count!=52)return;
    for(unsigned i=0;i<count;i++){
        Word p=U(objects,4*i);
        if(!p||(B(p,0x50)&0x51)!=1)return;
        if(U(p,0)==base+0x175261c)pel=p;
        const char *path="effect/rise_hm/silk";
        for(unsigned j=0;;j++){
            unsigned c=B(p,8+j);
            if((c==92?47:c)!=(unsigned)path[j])break;
            if(!c){hfx.silk=p;break;}
        }
    }
    if(!pel)return;
    Word handle=call(0x3268d8,manager,pel,0,0);
    if(!handle||U(handle,4)>=U(manager,0x5c)){hfx.failed=true;return;}
    hfx.manager=manager;hfx.handle=handle;
    forge_log(1,"[hammer] fx ready members=%u",count);
}
static Word fx_at(Word a,unsigned id,const float *at){
    if(!hfx.handle||hfx.manager!=U(base,0x18509e8)||hfx.manager!=U(base,0x188a0d4)||a!=owner||id>=28)return 0;
    uint8_t storage[0x110] __attribute__((aligned(16)));
    Word request=(Word)(uintptr_t)storage;
    call(0x40b10,request,0,0,0);
    U(request,8)=2;U(request,20)|=1;U(request,44)=0;
    for(unsigned i=0;i<3;i++)F(request,32+4*i)=at[i];
    typedef Word (*Spawn)(Word,Word,Word,Word,Word,Word);
    Word proof=((Spawn)(uintptr_t)U(U(a,0),0x138))(a,hfx.handle,2,0x4700+id,request,U(a,0x3310));
    call(0x40b50,request,0,0,0);
    if(!proof||(id<21&&(id%4||id>=12)))forge_log(1,"[hammer] fx=%u node=%u live=%u",id,node,!!proof);
    return proof;
}
static unsigned fx_tint(void){return strength?(brave()?8:4):0;}
static void fx_light(Word a,unsigned id,bool body){
    if(!hfx.handle)return;
    Word w=U(a,0x23a0);
    float point[3];
    if(body){
        for(unsigned i=0;i<3;i++)point[i]=F(a,0x40+4*i);
        point[1]+=92.f;
    }else{
        if(!w||U(w,0x30)!=a||!(B(a,0x2749)&1))return;
        for(unsigned i=0;i<3;i++){
            point[i]=F(w,0xe0+4*i)+128.f*F(w,0xd0+4*i);
            float delta=point[i]-F(a,0x40+4*i);
            if(!(delta>=-480.f&&delta<=480.f))return;
        }
    }
    /* Lift billboards out of the solid head, along the actual camera. */
    Word cam=U(base,0x184d750),view=cam?U(cam,0x54):0;
    if(id!=20&&view&&U(view,0x85c)==a){
        uint16_t pitch=H(view,0x9d8),yaw=H(view,0x9dc);
        float dist=body?38.f:63.f,flat=dist*hm_hud_sine(pitch+16384);
        point[0]+=flat*hm_hud_sine(yaw);
        point[1]-=dist*hm_hud_sine(pitch);
        point[2]+=flat*hm_hud_sine(yaw+16384);
    }
    fx_at(a,id,point);
    if(id<12&&id%4==1)fx_at(a,21+id/4,point);
    if(id==13||id==16)fx_at(a,id==13?25:26,point);
}
static __attribute__((noinline)) void fx_frame(Word a,float f,float dt){
    if(!hfx.handle||dt<=0)return;
    float old=hfx.last;
    if(f<old)old=-1.f;
    hfx.last=f;
    unsigned mid=motid[move(node)->clip];
    if(hfx.pending&&f>=hfx.accent){
        fx_light(a,hfx.pending,false);
        hfx.pending=0;
    }
    if(move(node)->flags&1){
        hfx.pulse-=dt;
        if(hfx.pulse<=0){fx_light(a,fx_tint(),false);hfx.pulse=level==2?4.f:level?6.f:9.f;}
    }else hfx.pulse=0;
    if(mid==174&&old<2&&f>=2){fx_light(a,12,true);fx_light(a,13,false);}
    if((mid==619||mid==1250||mid==1251)&&old<32&&f>=32)fx_light(a,page?5:19,true);
    if(mid==193&&old<move(node)->hits[1].start&&f>=move(node)->hits[1].start){fx_light(a,15,true);fx_light(a,16,false);}
    if(mid==141||mid==157||mid==159||mid==196||mid==197){
        float key=mid==141?15:mid==157?6:4;
        unsigned tint=mid==141?4:mid==157?0:mid==196?4:8;
        if(old<key&&f>=key){fx_light(a,tint+2,true);fx_light(a,tint+1,false);}
    }
    if(mid==1250||mid==1251||mid==161||mid==170||mid==177||mid==194||mid==155||mid==163||mid==164||mid==172||mid==178||mid==190||mid==192||
       (mid>=615&&mid<=619)){
        if(mid!=178&&old<2&&f>=2)fx_light(a,15,true);
        if(f>=10&&f<=42&&(int)(old/10)!=(int)(f/10))
            fx_light(a,mid>=615?24:14,mid==161||mid==170||mid==177||mid==194||mid>=615);
    }
}
static void fx_strike(Word a,unsigned power,float frame,float left){
    if(!hfx.handle)return;
    unsigned mid=motid[move(node)->clip];
    if(mid==193){fx_light(a,24,false);return;}
    fx_light(a,mid==173||mid==175?25:mid==164||mid==178||mid==172||mid==163?24:21+fx_tint()/4,false);
    if(mid>=101&&mid<=149&&power>=40)fx_light(a,20,true);
    if(mid==173||mid==175){fx_light(a,12,false);return;}
    if(mid==180){fx_light(a,17,false);fx_light(a,16,false);return;}
    if(mid==178||mid==192||mid==155||mid==172||mid==164||mid==190){
        fx_light(a,15,false);
        if(power>=80)fx_light(a,16,false);
    }else if(power>=75){
        /* At contact start the model palette still shows the windup.
           Sample the actual weapon during the active part of the swing. */
        if(left<=2.f)fx_light(a,fx_tint()+3,false);
        else{
            hfx.accent=frame+(left>=8.f?4.f:left*.5f);
            hfx.pending=fx_tint()+3;
        }
    }
    else if(power>=30)fx_light(a,18,false);
}
