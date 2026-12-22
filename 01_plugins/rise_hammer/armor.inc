/* Only the native damage dispatch for the bound Dash Breaker owns these
   nested guards. GU retains status processing and pre-existing stun. */
static Call native_hp,native_flinch,native_armor;
static Word armor_actor,debit_actor;
static Word dash_hp(Word a,Word value,Word c,Word d){
    if(a&&a==debit_actor&&(int)value<0&&(d==1||d==2)){
        debit_actor=0;
        int half=(int)value/2;
        value=half?(Word)half:(Word)-1;
    }
    return native_hp(a,value,c,d);
}
static Word dash_flinch(Word a,Word b,Word c,Word d){
    if(a&&a==armor_actor)return 1;
    return native_flinch(a,b,c,d);
}
static Word dash_armor(Word a,Word kind,Word c,Word d){
    if(a&&a==armor_actor)switch(kind){
        case 2:case 3:case 4:case 5:case 6:case 7:case 10:case 13:case 18:case 19:case 30:case 31:case 49:return 1;
    }
    return native_armor(a,kind,c,d);
}
static Word damage_dispatch(Word a,Word b,Word c,Word d){
    if(!a||a!=owner||!B(a,0x31e0)||!bound(a)||!drawn(a)||(int16_t)H(a,0x321c)<0||
       (int16_t)H(a,0x13d6)<=0)return native_damage(a,b,c,d);
    float f=F(a,0x500);
    bool attack=dash_hit(node)&&f>=DASH_ATTACK_START&&f<DASH_ATTACK_START+DASH_ATTACK_TIME+1;
    bool start=(node==4333&&f>=DASH_WINDUP_START&&f<DASH_WINDUP_START+DASH_WINDUP_TIME)||
               (node==4334&&launch_guard>0.f);
    unsigned kind=B(a,0x3216);
    if((!attack&&!start)||(kind>=25&&kind<=29)||kind==58||kind==67||kind==68||kind==70)
        return native_damage(a,b,c,d);
    if(kind==43&&!H(a,0x321c))B(a,0x31e0)=0;
    Word prev=armor_actor,old=debit_actor;
    armor_actor=a;debit_actor=attack?a:0;
    unsigned hp=H(a,0x13d6);
    Word result=native_damage(a,b,c,d);
    armor_actor=prev;debit_actor=old;
    forge_log(1,"[hammer] dash armor f=%u type=%u reduced=%u hp=%u->%u",(unsigned)f,kind,attack,hp,H(a,0x13d6));
    return result;
}
static bool install_silk_hooks(void){
    static const struct {Word off,first,second;Call fn;Call *saved;} hooks[]={
        {0x2e846c,0xe92d4df0,0xe28db018,hammer_floor,&native_floor},
        {0x2f0c9c,0xe92d47f0,0xe1a07002,dash_hp,&native_hp},
        {0x2f4ee0,0xe92d4070,0xe1a04000,dash_flinch,&native_flinch},
        {0x2f147c,0xe92d4070,0xe1a06001,dash_armor,&native_armor}
    };
    for(unsigned i=0;i<sizeof hooks/sizeof *hooks;i++){
        Word site=base+hooks[i].off;
        if(!((U(site,0)==hooks[i].first&&U(site,4)==hooks[i].second)||
             (U(site,0)==0xe51ff004&&U(site,4)&&!(U(site,4)&3))))return false;
    }
    for(unsigned i=0;i<sizeof hooks/sizeof *hooks;i++){
        forge_hook_create((void*)(base+hooks[i].off),(void*)hooks[i].fn,(void**)hooks[i].saved);
        if(!*hooks[i].saved)return false;
    }
    return true;
}
