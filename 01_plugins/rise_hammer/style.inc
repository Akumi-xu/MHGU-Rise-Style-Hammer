/* Equipment box for w02. Reuse the shared list/cursor/confirmation code.
 * Native selection and Forge share the same two rotating preference files. */
#define ARRAY_SIZE(x) (sizeof(x)/sizeof((x)[0]))
enum {
    PAD_A=A, PAD_B=ROLL, PAD_X=X, PAD_R=R, PAD_L=0x100,
    EQUIP_RECORD=0x13c4, WEAPON_KIND=1236, NATIVE_STYLE=1241,
    BOOK_SIDE=0, BOOK_CHANGE, BOOK_SPIN, BOOK_ZLX, BOOK_ZLA, BOOK_SETTINGS,
    BOOK_SPLIT, BOOK_HINTS, BOOK_ICON, BOOK_END
};
#include "hm_menu_start.h"
#include "hm_native_arts.h"
static unsigned pick_row,style_hunter=3;
static bool profile_current(void){
    Word s=U(base,0x188c76c);
    return loaded&&selected<3&&s&&U(s,64)==selected;
}
static bool hammer_menu_user(void){
    if(!profile_current()||readonly||owner)return false;
    Word m=U(base,0x1885b58),p=m?call(0x275a30,m,0,0,0):0;
    return p&&B(p,WEAPON_KIND)==2;
}
static bool selected_style(void){
    return profile_current()&&style_hunter==selected&&!(prefs.flags[selected]&HM_OFF);
}
static bool begin_box_change(void){
    if(!profile_current()||selected!=style_hunter||readonly||active||owner||draft.commit||
       forge_graphics_isMenuOpen())return false;
    draft.opened=failed=false;
    reset_preview();
    return true;
}
static bool select_style(bool enabled){
    if(!begin_box_change())return false;
    if(enabled)draft.book[0]&=~HM_OFF;
    else draft.book[0]|=HM_OFF;
    bool ok=store_choice();
    forge_log(1,"[hammer] style slot=%u rise=%u saved=%u",selected,enabled,ok);
    return ok;
}
static unsigned book_count(enum BookMenuView view){
    if(view==BOOK_PICKER)return pick_row==BOOK_ZLX?3:2;
    if(view==BOOK_SETUP)return BOOK_END-BOOK_SPLIT;
    return BOOK_ROW_COUNT;
}
static unsigned book_option(enum BookMenuView view,unsigned row){
    if(view==BOOK_PICKER)return pick_row;
    return view==BOOK_SETUP?BOOK_SPLIT+row:row;
}
static const uint8_t book_masks[]={HM_SELECT_WATER,HM_COURAGE,HM_ALT,HM_SILK_X,HM_SILK_A};
static const uint8_t book_shifts[]={3,2,1,4,6};
_Static_assert(BOOK_SETTINGS==ARRAY_SIZE(book_masks)&&BOOK_SPLIT==(unsigned)BOOK_ROW_COUNT,"Hammer skill rows");
static unsigned book_choice(unsigned option){
    if(!profile_current()||style_hunter!=selected)return 0;
    if(option==BOOK_SPLIT)return prefs.split[selected]&1;
    if(option==BOOK_HINTS)return !(prefs.split[selected]&HM_HIDE_HINTS);
    if(option==BOOK_ICON)return !(prefs.split[selected]&HM_HIDE_ICON);
    if(option>=BOOK_SETTINGS)return 0;
    unsigned flags=edit_book?prefs.blue[selected]:prefs.flags[selected];
    return (flags&book_masks[option])>>book_shifts[option];
}
static bool book_set(unsigned option,unsigned choice){
    if(option>=BOOK_END||option==BOOK_SETTINGS||choice>=(option==BOOK_ZLX?3u:2u)||
       !selected_style()||!begin_box_change())return false;
    if(option==BOOK_SPLIT)draft.split=choice;
    else if(option==BOOK_HINTS)draft.hints=choice;
    else if(option==BOOK_ICON)draft.icon=choice;
    else draft.book[edit_book]=(draft.book[edit_book]&~book_masks[option])|(choice<<book_shifts[option]);
    return store_choice();
}

static const char *book_label(unsigned option){
    static const char *const names[BOOK_END][2]={
        {"A 起手","A Attack"},{"蓄力变化","Charge Switch"},{"回旋攻击","Spinning Attack"},
        {"铁虫丝技 ZL+X","Silkbind ZL+X"},{"铁虫丝技 ZL+A","Silkbind ZL+A"},
        {"大锤设置","Hammer Setup"},{"冲刺与蓄力键","Dash / Charge"},
        {"显示按键提示","Button Hints"},{"显示疾替之书","Scroll Icon"}
    };
    return names[option][english()];
}
static const char *book_text(unsigned option,unsigned choice,bool compact){
    static const char *const names[5][3][2]={
        {{"横挥","Side Smash"},{"水面击","Water Strike"}},
        {{"蓄力变化 武","Strength"},{"蓄力变化 勇","Courage"}},
        {{"回旋攻击","Spinning Bludgeon"},{"回旋攻击 蓄力","Spinning Bludgeon: Charge"}},
        {{"铁虫回旋攻击","Silkbind Spinning Bludgeon"},{"冲刺破击","Dash Breaker"},{"续力闪避","Keeping Sway"}},
        {{"天地大冲撞","Impact Crater"},{"冲击爆裂","Impact Burst"}}
    };
    if(option==BOOK_SETTINGS)return 0;
    if(option==BOOK_SPLIT)return choice?RISE_TEXT("分离模式","Split"):RISE_TEXT("原生模式","Native");
    if(option>=BOOK_HINTS)return choice?RISE_TEXT("开启","On"):RISE_TEXT("关闭","Off");
    if(compact&&option==BOOK_CHANGE&&!english())return choice?"勇":"武";
    if(compact&&english()){
        if(option==BOOK_SPIN)return choice?"Spinning Charge":"Standard";
        if(option==BOOK_ZLX&&!choice)return "Silkbind Spin";
    }
    return names[option][choice][english()];
}
static const char *book_help(unsigned option,unsigned choice){
    switch(option){
    case BOOK_SIDE:return choice?RISE_TEXT("以锤身化解攻击。成功后按 X 或 A 上捞。",
        "Parry an attack, then press X or A\nfor an upswing."):
        RISE_TEXT("从侧面快速挥锤，按 A 可接叩打。","Swing from the side. Press A again\nfor Big Bang.");
    case BOOK_CHANGE:return choice?RISE_TEXT("蓄力中按 A 切换。出锤后再蓄力，\n连续衔接三锤。","Tap A while charging. Charge again\nafter attacking for a three-hit chain."):
        RISE_TEXT("蓄力中按 A 切换。以重击收尾，\n推杆可改变攻击和前进距离。","Tap A while charging. Finish with a\nheavy blow. Move to change the attack.");
    case BOOK_SPIN:return choice?RISE_TEXT("回旋时再次蓄力，按 A 可转入武或勇。",
        "Charge during the spin. Press A\nto switch to Strength or Courage."):
        RISE_TEXT("普通满蓄时向前移动并松开蓄力。\n按 X 的时机决定收尾。","Release at full normal charge while\nmoving. Time X for different finishers.");
    case BOOK_ZLX:
        if(!choice)return RISE_TEXT("向前跃起回旋攻击，可携带蓄力。\n消耗一只翔虫。","Leap forward with a spinning attack.\nCarries charge. Uses one Wirebug.");
        return choice==1?RISE_TEXT("向前突进。准备时可抵抗击飞。\n消耗一只翔虫。","Rush forward. Resist knockback during\nstartup. Uses one Wirebug."):
            RISE_TEXT("保留蓄力并向指定方向闪避。\n消耗一只翔虫。","Evade in the chosen direction and\nkeep your charge. Uses one Wirebug.");
    case BOOK_ZLA:return choice?RISE_TEXT("强化持续 60 秒，蓄力命中可追加打击。\n消耗一只翔虫。","Add hits to charged attacks for 60s.\nUses one Wirebug."):
        RISE_TEXT("高高跃起后砸地，蓄力可强化落地攻击。\n消耗两只翔虫。","Jump high and slam down. Charge for\na stronger landing. Uses two Wirebugs.");
    case BOOK_SETTINGS:return RISE_TEXT("两书共用的肩键和显示设置。","Controls and display options apply\nto both scrolls.");
    case BOOK_SPLIT:return choice?RISE_TEXT("R 冲刺，ZR 蓄力或拔锤蓄力。","R to sprint. ZR to charge or draw\ninto a charge."):
        RISE_TEXT("沿用 GU 肩键互换设置。","Follow GU's shoulder-button settings.");
    case BOOK_HINTS:return RISE_TEXT("显示按键和替换技提示。关闭不影响操作。","Show button and Switch Skill hints.\nControls stay active when hidden.");
    default:return RISE_TEXT("显示当前书页。关闭后仍可正常疾替。","Show the active scroll. Swap still\nworks while the icon is hidden.");
    }
}
static bool book_editable(unsigned option){return option<BOOK_END&&option!=BOOK_SETTINGS;}
#include "hm_menu_draw.h"
#include "hm_menu_end.h"

/* Same two local status views as Rise Charge Blade. Keep GU's six
 * style IDs, the original SP selection and remote player cards intact. */
static Call native_status_large,native_status_small;
static bool shows_hammer_style(Word record){
    if(!record||!profile_current())return false;
    Word m=U(base,0x1885b58);
    if(!m||record!=call(0x275a30,m,0,0,0)||B(record,WEAPON_KIND)!=2||
       B(record,NATIVE_STYLE))return false;
    if(quest_slot==selected)return quest_rise&&owner&&art_record==record;
    return !(prefs.flags[selected]&HM_OFF);
}
static Word status_large(Word ui,Word record,Word detail,Word d){
    Word result=native_status_large(ui,record,detail,d);
    if(ui&&shows_hammer_style(record)){
        set_text(ui,0x5c,1,style_name);
        Word cursor=U(ui,80);
        if(detail&&cursor&&!B(cursor,13)){
            set_text(ui,0x14,1,style_name);
            set_text(ui,0x14,2,RISE_TEXT("大锤专用。任务中停用狩技。\n可在道具箱切回公会风格。",
                "Hunter Arts are off on quests.\nSelect Guild to use them again."));
        }
    }
    return result;
}
static Word status_small(Word ui,Word b,Word c,Word d){
    Word result=native_status_small(ui,b,c,d);
    if(ui&&shows_hammer_style(U(ui,76)))set_text(ui,0x69,2,style_name);
    return result;
}
static void install_status(void){
    /* Optional display hooks. A foreign entry must not cancel combat or
     * the Item Box. Call the original destination in either plugin order. */
    const struct {Word address,second;Call draw,*original;} hooks[]={
        {0x62fb78,0xe24dd004,status_large,&native_status_large},
        {0x633450,0xe24dd014,status_small,&native_status_small}
    };
    for(unsigned i=0;i<ARRAY_SIZE(hooks);i++){
        if(!morph_weapon_entry(hooks[i].address,0xe92d4ff0,hooks[i].second)){
            forge_log(2,"[hammer] status %x unavailable",hooks[i].address);
            continue;
        }
        forge_hook_create((void*)(base+hooks[i].address),(void*)hooks[i].draw,(void**)hooks[i].original);
        if(!*hooks[i].original)forge_log(2,"[hammer] status hook skipped %x",hooks[i].address);
    }
}
