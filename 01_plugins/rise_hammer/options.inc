/* Independent per-hunter scrolls. No edits to GU equipment or system saves.
 * Save files alternate; a menu draft is not an active scroll. */
extern bool igCollapsingHeader_TreeNodeFlags(const char *,int);
extern bool igCheckbox(const char *,bool *);
extern void igTextUnformatted(const char *,const char *);
extern bool igRadioButton_Bool(const char *,bool);
extern void igSameLine(float,float);
#ifndef HM_VEC2
#define HM_VEC2
typedef struct {float x,y;} Vec2;
#endif
extern bool igButton(const char *,Vec2);
enum {
    HM_LEGACY=0x484d0301, HM_SINGLE=0x484d0401, HM_SCROLLS=0x484d0501, HM_MAGIC=0x484d0701,
    HM_HIDE_HINTS=2, HM_HIDE_ICON=4,
    HM_OFF=1, HM_ALT=2, HM_COURAGE=4, HM_SELECT_WATER=8,
    HM_SILK_X=0x30, HM_SILK_A=0x40, HM_DEFAULT_SILK=0x20|HM_SILK_A,
    HM_DEFAULT=HM_OFF|HM_COURAGE|HM_SELECT_WATER|HM_DEFAULT_SILK,
    HM_BLUE=HM_ALT|HM_SELECT_WATER
};
/* First 12 bytes retain the single-page layout. Only the red byte has
 * the shared off bit. X uses bits 4..5 and A uses bit 6 on each page.
 * v0.7 keeps the split bit and uses two spare bits for display options. */
struct Prefs {
    Word magic,serial;
    uint8_t flags[3],marker;
    uint8_t blue[3],split[3],end1,end2;
};
_Static_assert(sizeof(struct Prefs)==20,"Hammer scroll settings");
static const char *const saves[]={"savedata:/rise_hammer_a.bin","savedata:/rise_hammer_b.bin"};
#define HM_DEFAULTS { .magic=HM_MAGIC, .flags={HM_DEFAULT,HM_DEFAULT,HM_DEFAULT}, .marker=0x48, \
    .blue={HM_BLUE,HM_BLUE,HM_BLUE}, .end1=0x48, .end2=0x35 }
static struct Prefs prefs=HM_DEFAULTS;
static bool loaded,readonly,failed;
static unsigned selected=3,page,silk_x,silk_a;
/* GU constructs its native Art strip at departure. Rebinding slots in
 * the field alone does not recreate that strip. Hold the chosen style
 * until leaving the quest, including zone changes and camp recovery. */
static unsigned quest_slot=3;
static bool quest_rise;
static bool use_quest_style(bool hunt,bool enabled){
    if(!hunt||!loaded||selected>=3){
        quest_slot=3;
        return false;
    }
    if(quest_slot!=selected){
        quest_slot=selected;
        quest_rise=enabled;
        forge_log(1,"[hammer] quest style slot=%u rise=%u",quest_slot,quest_rise);
    }
    return quest_rise;
}
static bool alt_spin,courage,water,split_keys;
static struct {
    uint8_t book[2];
    bool split,hints,icon,opened,commit;
    unsigned tab;
} draft;

static bool brave(void){return strength&&courage;}
static bool menu_open(void){
    Word p=U(base,0x1838bd8);
    Word ui=p?U(p,0):0;
    Word menu=ui?U(ui,0x154):0;
    return menu&&U(menu,0)==base+0x177aeb8&&U(menu,0x48)!=(Word)-1;
}
/* A real swap preserves regular versus changed charge. Only the skills
 * behind the changed state depend on the scroll. No menu or save writes. */
static __attribute__((noinline)) void apply_page(unsigned next){
    if(selected>=3||next>1)return;
    page=next;
    unsigned flags=page?prefs.blue[selected]:prefs.flags[selected];
    alt_spin=(flags&HM_ALT)!=0;
    courage=(flags&HM_COURAGE)!=0;
    water=(flags&HM_SELECT_WATER)!=0;
    silk_x=(flags&HM_SILK_X)>>4;
    silk_a=(flags&HM_SILK_A)>>6;
    split_keys=(prefs.split[selected]&1)!=0;
}
static bool valid_book(unsigned f){
    return !(f&128)&&(f&HM_SILK_X)!=HM_SILK_X;
}
static void load_choices(void){
    if(!forge_fs_mountSaveData())return;
    prefs=(struct Prefs)HM_DEFAULTS;
    readonly=false;
    for(unsigned i=0;i<2;i++){
        void *file=fopen(saves[i],"rb");
        if(!file)continue;
        struct Prefs p=HM_DEFAULTS;
        unsigned n=fread(&p,1,sizeof p,file);
        uint8_t extra;
        bool longer=fread(&extra,1,1,file)!=0;
        if(fclose(file)!=0||longer){readonly=true;continue;}
        if(n<4)continue;
        if(p.magic==HM_LEGACY||p.magic==HM_SINGLE){
            if(n>12){readonly=true;continue;}
            if(n!=12||p.marker!=0x48)continue;
            unsigned mask=p.magic==HM_LEGACY?3u:15u;
            if((p.flags[0]|p.flags[1]|p.flags[2])&~mask){readonly=true;continue;}
            for(unsigned j=0;j<3;j++)p.flags[j]|=HM_DEFAULT_SILK;
            p.magic=HM_MAGIC;
        }else if(p.magic==HM_SCROLLS||p.magic==HM_MAGIC){
            if(n!=sizeof p||p.marker!=0x48||p.end1!=0x48||p.end2!=0x35)continue;
            bool valid=true;
            for(unsigned j=0;j<3;j++){
                if(!valid_book(p.flags[j])||!valid_book(p.blue[j])||
                    (p.blue[j]&HM_OFF)||p.split[j]>(p.magic==HM_SCROLLS?1:7))valid=false;
            }
            if(!valid){readonly=true;continue;}
            p.magic=HM_MAGIC;
        }else{readonly=true;continue;}
        if((p.serial&1)==i&&p.serial>prefs.serial)prefs=p;
    }
    forge_fs_unmountSaveData();
    if(prefs.serial==UINT32_MAX)readonly=true;
    loaded=true;
}
static void reset_preview(void){
    draft.book[0]=prefs.flags[selected];
    draft.book[1]=prefs.blue[selected];
    draft.split=(prefs.split[selected]&1)!=0;
    draft.hints=!(prefs.split[selected]&HM_HIDE_HINTS);
    draft.icon=!(prefs.split[selected]&HM_HIDE_ICON);
    draft.tab=page;
}
static unsigned preview_controls(void){
    return draft.split|(!draft.hints?HM_HIDE_HINTS:0u)|(!draft.icon?HM_HIDE_ICON:0u);
}
static bool changed(void){
    return draft.book[0]!=prefs.flags[selected]||draft.book[1]!=prefs.blue[selected]||
           preview_controls()!=prefs.split[selected];
}
static bool locked(void){
    return owner&&(drawn(owner)||B(owner,0x2505));
}
static bool store_choice(void){
    if(readonly||!loaded||selected>=3||active||prefs.serial==UINT32_MAX)return false;
    if(!changed())return true;
    /* Recheck gameplay at commit time in case a draw started after preview. */
    if(((draft.book[0]^prefs.flags[selected])&HM_OFF)&&locked())return false;
    if(!forge_fs_mountSaveData())return false;
    struct Prefs p=prefs;
    p.flags[selected]=draft.book[0];
    p.blue[selected]=draft.book[1];
    p.split[selected]=preview_controls();
    p.serial++;
    void *file=fopen(saves[p.serial&1],"wb");
    bool ok=false;
    if(file){
        unsigned n=fwrite(&p,1,sizeof p,file);
        ok=fclose(file)==0&&n==sizeof p;
    }
    forge_fs_unmountSaveData();
    if(ok){
        bool before=courage;
        prefs=p;
        apply_page(page);
        if(courage!=before)strength=false;
        forge_log(1,"[hammer] settings saved slot=%u red=%u blue=%u controls=%u",
                  selected,p.flags[selected],p.blue[selected],p.split[selected]);
    }
    return ok;
}
static bool choices(void){
    Word s=U(base,0x188c76c);
    unsigned slot=s?U(s,64):3;
    if(slot>=3){
        selected=3;draft.opened=draft.commit=false;
        return false;
    }
    if(!loaded)load_choices();
    if(!loaded)return false;
    if(selected!=slot){
        selected=slot;
        draft.opened=draft.commit=failed=false;
        strength=false;
        apply_page(0);
        forge_log(1,"[hammer] options slot=%u flags=%u red=%u blue=%u split=%u display=%u",
                  slot,prefs.flags[slot]&15,prefs.flags[slot],prefs.blue[slot],prefs.split[slot]&1,prefs.split[slot]>>1);
    }
    if(draft.commit){
        draft.commit=false;
        failed=!store_choice();
        if(!failed)draft.opened=false;
    }
    if(draft.opened&&!forge_graphics_isMenuOpen())draft.opened=false;
    return !(prefs.flags[slot]&HM_OFF);
}
static void book_pick(uint8_t *f,unsigned mask,unsigned value,const char *label){
    if(igRadioButton_Bool(label,(*f&mask)==value))*f=(*f&~mask)|value;
}
EXPORT void forge_onImGuiRender(void){
    if(!base)return;
    Word p=U(base,0x1838eb8),ui=p?U(p,0):0;
    unsigned lang=ui?U(ui,0x24):7;
    bool zh=lang==7||lang==8;
    if(!igCollapsingHeader_TreeNodeFlags(zh?"大锤（Sunbreak）":"Sunbreak Hammer",0)){
        if(!draft.commit)draft.opened=false;
        return;
    }
    if(selected>=3||!loaded){
        igTextUnformatted(zh?"请先选择角色。":"Select a hunter first.",0);
        return;
    }
    if(readonly){
        igTextUnformatted(zh?"设置版本不兼容，已保护现有文件。":"Unsupported settings. Files are protected.",0);
        return;
    }
    if(active){
        igTextUnformatted(zh?"动作结束后可编辑替换技。":"Finish the current action to edit skills.",0);
        return;
    }
    if(draft.commit)return;
    if(!draft.opened){
        draft.opened=true;
        reset_preview();
    }
    if(failed)igTextUnformatted(zh?"未能保存，原设置仍生效。":"Could not save. Previous settings are still active.",0);
    if(locked()){
        igTextUnformatted(zh?"收武后可设置下次任务的风格。":"Sheathe to set the style for the next quest.",0);
    }else{
        bool enabled=!(draft.book[0]&HM_OFF);
        if(igCheckbox(zh?"启用 Rise 风格（公会栏，下次任务生效）##hmOn":"Rise Style in Guild slot (next quest)##hmOn",&enabled))
            draft.book[0]^=HM_OFF;
    }
    igCheckbox(zh?"分离肩键（两书共用）##hmSplit":"Separate sprint and charge (both scrolls)##hmSplit",&draft.split);
    igCheckbox(zh?"显示按键提示##hmHints":"Show button hints##hmHints",&draft.hints);
    igCheckbox(zh?"显示疾替之书##hmIcon":"Show scroll icon##hmIcon",&draft.icon);
    igTextUnformatted(zh?"编辑书页不会在战斗中疾替。":"Editing a scroll does not switch your active scroll.",0);
    if(igRadioButton_Bool(zh?"编辑红书##hmRed":"Edit Red Scroll##hmRed",!draft.tab))draft.tab=0;
    igSameLine(0.f,-1.f);
    if(igRadioButton_Bool(zh?"编辑蓝书##hmBlue":"Edit Blue Scroll##hmBlue",draft.tab!=0))draft.tab=1;
    uint8_t *f=&draft.book[draft.tab];
    book_pick(f,HM_SELECT_WATER,0,zh?"横挥##hmSide":"Side Smash##hmSide");
    igSameLine(0.f,-1.f);
    book_pick(f,HM_SELECT_WATER,HM_SELECT_WATER,zh?"水面击##hmWater":"Water Strike##hmWater");
    book_pick(f,HM_COURAGE,0,zh?"蓄力变化·武##hmStrength":"Strength##hmStrength");
    igSameLine(0.f,-1.f);
    book_pick(f,HM_COURAGE,HM_COURAGE,zh?"蓄力变化·勇##hmCourage":"Courage##hmCourage");
    book_pick(f,HM_ALT,0,zh?"回旋攻击##hmSpin":"Spinning Bludgeon##hmSpin");
    if(zh)igSameLine(0.f,-1.f);
    book_pick(f,HM_ALT,HM_ALT,zh?"回旋攻击·蓄力##hmAlt":"Spinning Bludgeon: Charge##hmAlt");
    book_pick(f,HM_SILK_X,0,zh?"ZL+X 铁虫回旋攻击##hmX0":"ZL+X Silkbind Spinning Bludgeon##hmX0");
    book_pick(f,HM_SILK_X,0x10,zh?"ZL+X 冲刺破击##hmX1":"ZL+X Dash Breaker##hmX1");
    book_pick(f,HM_SILK_X,0x20,zh?"ZL+X 续力闪避##hmX2":"ZL+X Keeping Sway##hmX2");
    book_pick(f,HM_SILK_A,0,zh?"ZL+A 天地大冲撞##hmA0":"ZL+A Impact Crater##hmA0");
    book_pick(f,HM_SILK_A,HM_SILK_A,zh?"ZL+A 冲击爆裂##hmA1":"ZL+A Impact Burst##hmA1");
    if(changed()){
        igTextUnformatted(zh?"更改尚未生效。关闭菜单会取消预览。":"Unsaved changes. Closing the menu discards them.",0);
        if(igButton(zh?"应用并保存##hmApply":"Apply and save##hmApply",(Vec2){0,0}))draft.commit=true;
        igSameLine(0.f,-1.f);
        if(igButton(zh?"取消##hmCancel":"Cancel##hmCancel",(Vec2){0,0}))
            draft.opened=draft.commit=failed=false;
    }
}
