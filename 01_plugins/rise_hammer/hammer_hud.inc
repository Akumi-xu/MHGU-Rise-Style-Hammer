/* Same FreeRender service as the LS and CB. No shared runtime pointer,
   native palette replacement or draw detour. Only the game update touches
   the actor and the active page. A render never advances gameplay clocks. */
#ifndef HM_VEC2
#define HM_VEC2
typedef struct {float x,y;} Vec2;
#endif
enum { HM_HUD_WIRES=3 };
_Static_assert(sizeof bug_left / sizeof bug_left[0]==HM_HUD_WIRES&&
               sizeof bug_max / sizeof bug_max[0]==HM_HUD_WIRES,"Hammer wire HUD slots");
static float scroll_hud_age,hm_hud_fill[HM_HUD_WIRES];
static bool hm_hud_zh;
static const char *hm_charge_chord,*hm_spin_chord;
static float hm_hud_sine(uint16_t angle){
    int a=(int16_t)angle;
    if(a>16384)a=32768-a;
    if(a< -16384)a=-32768-a;
    float x=(float)a*(3.14159265f/32768.f),y=x*x;
    /* Shared by the air impulse. Keep the cardinal axes at unit length. */
    return x*(1.f+y*(-1.f/6.f+y*(1.f/120.f+y*(-1.f/5040.f+y*(1.f/362880.f-y/39916800.f)))));
}
#include "hm_gauge.inc"

struct HmGauge {
    float fill[HM_HUD_WIRES],burst,age,fade;
    unsigned book,x,a,guide;
    bool zh,mod,ground,zr,side,brave,spin,show_hints,show_icon;
};
static struct HmGauge hm_views[2];
static unsigned hm_front;
/* Use the A32 DMB sequence supported by both the guest and the simulator. */
static void publish_hud(unsigned index){
    __atomic_thread_fence(__ATOMIC_RELEASE);
    __atomic_store_n(&hm_front,index,__ATOMIC_RELAXED);
}

static bool install_hud(void){
    /* Forge provides the renderer. Let it allocate its texture only once,
       with an active ImGui context on the first visible frame. */
    publish_hud(0);
    return base!=0;
}

static void update_hammer_hud(float step){
    static Word actor;
    static float fade,age,hints;
    static unsigned last_page;
    static bool last_mod;
    if(!owner||!hud_visible||forge_graphics_isMenuOpen()||menu_open()){
        publish_hud(0);
        if(!owner||owner!=actor)actor=0;
        hints=0.f;last_mod=false;
        return;
    }
    if(!(step>0.f&&step<=6.f))step=0.f;
    if(actor!=owner){
        actor=owner;
        fade=0.f;age=11.f;hints=0.f;
        last_page=page;last_mod=false;
    }
    if(page!=last_page){age=0.f;last_page=page;}
    else if(age<11.f)age+=step;
    fade+=step;
    if(fade>SCROLL_FADE_FRAMES)fade=SCROLL_FADE_FRAMES;
    Word p=pad(),o=U(base,0x1897f78),q=U(base,0x1838eb8),ui=q?U(q,0):0;
    unsigned lang=ui?U(ui,0x24):7;
    bool mod=p&&(U(p,0x1d0)&0x400),out=(B(owner,0x2749)&1)!=0;
    if(!out)hints=0.f;
    else if(mod||last_mod)hints=300.f;
    else if(hints>0.f)hints-=step;
    last_mod=mod;
    unsigned back=__atomic_load_n(&hm_front,__ATOMIC_RELAXED)==1?2:1;
    struct HmGauge *v=&hm_views[back-1];
    v->show_hints=!(prefs.split[selected]&HM_HIDE_HINTS);
    v->show_icon=!(prefs.split[selected]&HM_HIDE_ICON);
    v->book=page;v->x=silk_x;v->a=silk_a;
    v->age=age;v->fade=fade;
    v->zh=lang==7||lang==8;
    v->mod=mod;v->ground=!B(owner,0x2505);
    v->zr=split_keys||(o&&B(o,0x446e));
    v->side=!water;v->brave=courage;v->spin=alt_spin;
    v->guide=!v->ground?GUIDE_HIDDEN:mod?(out?GUIDE_SILKBIND:GUIDE_FIELD):
             hints>0.f?GUIDE_WEAPON:GUIDE_HIDDEN;
    for(unsigned i=0;i<HM_HUD_WIRES;i++){
        float left=bug_left[i],total=bug_max[i];
        /* A queued second cost can exceed one recharge interval. */
        v->fill[i]=left<=0.f?1.f:left<total?1.f-left/total:0.f;
    }
    v->burst=burst_left;
    publish_hud(back);
}

static void hm_burst_meter(void *draw,void *font,const Viewport *view,float left){
    if(!(left>0.f))return;
    if(left>3600.f)left=3600.f;
    float scale=view->size.y/1080.f;
    float x=view->pos.x+view->size.x*.5f+126.f*scale;
    float y=view->pos.y+(wire_anchor_y+28.f)*scale;
    const char *caption=hm_hud_zh?"冲击爆裂":"Impact Burst";
    float size=scale*21.f>12.f?scale*21.f:12.f;
    struct ScrollText label=measure_scroll_text(font,caption,size);
    float width=label.width+54.f*scale;
    unsigned sec=(unsigned)(left/60.f);
    if(left>sec*60.f)sec++;
    char text[4]={(char)('0'+sec/10),(char)('0'+sec%10),'s',0};
    const char *n=sec<10?text+1:text;
    struct ScrollText value=measure_scroll_text(font,n,size);
    Word color=left<=300.f?0xff73b4ff:0xff9fe8ff;
    draw_hint_back(draw,(Vec2){x+width*.5f,y},width,size+10.f*scale,scale);
    draw_scroll_text(draw,font,caption,label,(Vec2){x+label.width*.5f,y-5.f*scale},size,0xffffffff);
    draw_scroll_text(draw,font,n,value,(Vec2){x+width-value.width*.5f,y-5.f*scale},size,color);
    y+=size*.5f;
    ImDrawList_AddRectFilled(draw,(Vec2){x,y},(Vec2){x+width,y+5.f*scale},0xc8202020,0.f,0);
    ImDrawList_AddRectFilled(draw,(Vec2){x,y},(Vec2){x+width*left/3600.f,y+5.f*scale},color,0.f,0);
}

static void hm_commands(const struct HmGauge *v,unsigned ready){
    static const char *const attacks[3][2]={
        {"Silkbind Spin","铁虫回旋攻击"},
        {"Dash Breaker","冲刺破击"},{"Keeping Sway","续力闪避"}};
    bool zh=v->zh;
    hm_charge_chord=v->zr?"ZR + A":"R + A";
    hm_spin_chord=v->zr?(zh?"满蓄移动松开 ZR":"Move + release ZR (max)"):
                          (zh?"满蓄移动松开 R":"Move + release R (max)");
    if(v->guide==GUIDE_WEAPON){
        guide_names[0]=v->side?(zh?"横挥":"Side Smash"):(zh?"水面击":"Water Strike");
        guide_names[1]=v->brave?(zh?"蓄力变化·勇":"Courage Switch"):(zh?"蓄力变化·武":"Strength Switch");
        guide_names[2]=v->spin?(zh?"回旋攻击·蓄力":"Spinning Charge"):(zh?"回旋攻击":"Spinning Bludgeon");
        guide_ready[0]=guide_ready[1]=guide_ready[2]=true;
        return;
    }
    guide_names[1]=zh?"疾替":"Switch Skill Swap";
    guide_ready[1]=v->ground;
    if(v->guide==GUIDE_SILKBIND){
        guide_names[0]=attacks[v->x<3?v->x:0][zh];
        guide_names[2]=v->a?(zh?"冲击爆裂":"Impact Burst"):(zh?"天地大冲撞":"Impact Crater");
        guide_ready[0]=ready>=1;
        guide_ready[2]=ready>=(v->a?1u:2u);
    }else{
        guide_names[0]=zh?"疾翔（上方）":"Wiredash (Up)";
        guide_names[2]=zh?"疾翔（前方）":"Wiredash (Forward)";
        guide_ready[0]=guide_ready[2]=ready>=1;
    }
}

EXPORT void forge_onImGuiFreeRender(void){
    unsigned front=__atomic_load_n(&hm_front,__ATOMIC_RELAXED);
    __atomic_thread_fence(__ATOMIC_ACQUIRE);
    if(!front||forge_graphics_isMenuOpen())return;
    const Viewport *view=igGetMainViewport();
    void *draw=igGetForegroundDrawList_Nil(),*font=igGetFont();
    if(!view||!draw||!font||view->size.y<100.f)return;
    const struct HmGauge *v=&hm_views[front-1];
    hm_hud_zh=v->zh;
    scroll_hud=v->book+1;scroll_hud_age=v->age;
    scroll_hud_view.book=v->show_icon;
    scroll_hud_view.button_hints=v->ground&&v->show_hints;
    scroll_hud_view.entrance=v->fade;
    scroll_hud_view.modifier=v->mod;
    scroll_hud_view.guide=v->show_hints?v->guide:GUIDE_HIDDEN;
    unsigned ready=0;
    for(unsigned i=0;i<HM_HUD_WIRES;i++){
        hm_hud_fill[i]=v->fill[i];ready+=v->fill[i]>=1.f;
    }
    hm_commands(v,ready);
    /* Use the same viewport and bottom anchor as Rise LS. */
    draw_scroll_icon(draw,font,view);
    hm_burst_meter(draw,font,view,v->burst);
}

