/* The three GU ledge carriers enter here through Hammer +0x33c. Other
   group 4 handlers (climbing and mounting in particular) stay native. */
static struct {
    Word actor;
    unsigned area,from,kind,tier,stage;
    float charge,focus;
} ledge;
static bool ledge_carrier(Word n){return n==0||n==1||n==14;}
static bool armed_fall(unsigned id){return id==570||id==569||id==598||id==600;}
static bool retain_fall(unsigned id){
    return id==4269||id==4290||id==4291||id==4286||id==4293||id==4294||
        id==4309||id==4310||id==4324||id==4059||id==4094||id==4100||
        (id>=4409&&id<=4416);
}
static void notice_fall(Word a,Word n){
    ledge.actor=a;ledge.area=B(a,0x1054);ledge.kind=n;
    ledge.from=bound(a)?node:0;
    ledge.charge=charge;ledge.tier=level;ledge.stage=chain;ledge.focus=focus;
}
static void fall_attack(Word a,bool charging,unsigned blend){
    if(charging){
        init_charge(a);
        if(H(a,0x1410)>=50)face(a,intent(a,false));
        play(a,4322,0,blend);
        if(bound(a)&&node==4322)node_impulse(a,node);
    }else play(a,4053,0,blend);
}
static Word ledge_update(Word a,Word b,Word c,Word d){
    if(!a||a!=owner||H(a,0x2506)!=4||!H(a,0x13d6)||air.flying)
        return call(0x2c8110,a,b,c,d);
    unsigned n=H(a,0x250a);
    if(!ledge_carrier(n)||B(a,5))return call(0x2c8110,a,b,c,d);
    /* GU raises the dash-jump physics flag inside 4:0's first update.
       Drops and roll jumps already have it when their handlers run. */
    if(B(a,0x2505)!=2&&!(n==0&&!B(a,0x2505)&&ledge.actor==a&&ledge.kind==0))
        return call(0x2c8110,a,b,c,d);
    bool carry=ledge.actor==a&&ledge.kind==n&&ledge.area==B(a,0x1054)&&retain_fall(ledge.from);
    ledge.actor=0;
    bool armed=B(a,0x2749)&1;
    unsigned src=ledge.from;
    forge_log(1,"[hammer] ledge start kind=%u mode=%u drawn=%u",n,B(a,0x2505),armed);
    if(active)clear(a);
    Word p=pad(),held=p?U(p,0x1d0):0,pressed=p?U(p,0x1e0):0;
    if(!p||(held&0x100)||forge_graphics_isMenuOpen()||menu_open())held=pressed=0;
    bool resume=carry&&armed&&F(a,0x13e0)>0.f;
    if(resume){
        charge=ledge.charge;level=ledge.tier;chain=ledge.stage;focus=ledge.focus;
    }else init_charge(a);
    unsigned id=armed?(resume?4322:n==1?570:598):
        n==1?161:n==0?507:(held&R)?508:511;
    if(armed&&id==570&&(held&charge_key())&&!(held&ZL)&&F(a,0x13e0)>0.f)id=4322;
    field.holding=field.pulling=false;field.requests=0;field.age=0;
    field.heading=H(a,0xfec);
    if(armed)play(a,id,0,10);
    else field_stage(a,id,0,10,true);
    if(!bound(a)||node!=id){
        if(H(a,0x2506)==4)return call(0x2c8110,a,b,c,d);
        return 0;
    }
    node_impulse(a,id);
    forge_log(1,"[hammer] ledge kind=%u from=%u to=%u retained=%u area=%u",n,src,id,resume,B(a,0x1054));
    if(armed){
        if(!(held&ZL)&&id!=4322&&(pressed&X))fall_attack(a,false,10);
    }else if(pressed&(X|A|ZR|charge_key())){
        /* This sample already belongs to the jump. Respect its own
           command gates without advancing gravity or the fall clock. */
        travel_step(a,1.f,held,pressed,charge_key(),0.f);
    }
    return 0;
}
static bool fall_land(Word a){
    if(!air.flying||air.age<=1||!ground_contact(a))return false;
    bool run=H(a,0x1410)>=50;
    bool roll=node==598||node==600;
    bool large=air.age>=(roll?FALL598_BIG:FALL570_BIG);
    unsigned id=roll?(large?(run?609:611):(run?604:606)):(large?(run?578:572):(run?583:581));
    forge_log(1,"[hammer] foot from=%u to=%u age100=%u run=%u",node,id,(unsigned)(air.age*100+.5f),run);
    ground_reset(a,true);
    transition(a,id,1,!roll&&large?4:10,false);
    return true;
}
