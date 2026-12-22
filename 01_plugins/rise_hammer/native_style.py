"""Use the local Rise equipment box and Hunter Art handlers without editing
the common runtime. Check the shared glue at build time, keep skill data here.
"""
from pathlib import Path

def part(s,first,last):
    i=s.index(first)
    return s[i:s.index(last,i)]

def replace(s,a,b):
    if s.count(a)!=1:raise ValueError('Unexpected common source: '+a[:70])
    return s.replace(a,b)

def emit(run):
    common=Path(__file__).resolve().parent.parent/'rise_common'
    menu=(common/'menu.inc').read_text(encoding='utf-8-sig')
    core=(common/'runtime.c').read_text(encoding='utf-8-sig')
    scroll=(common/'scroll.inc').read_text(encoding='utf-8-sig')
    pre=part(core,'static bool english(void)', '#include "physics.inc"')
    pre+=part(scroll,'static bool morph_weapon_entry(', '#include "redirect.inc"')
    pre+=part(menu,'enum { MENU_PAD','static const RiseWeapon *menu_weapon')
    pre=replace(pre,'BOOK_SETUP,BOOK_SKILL_LIST,BOOK_PICKER','BOOK_SETUP,BOOK_PICKER')
    pre+=part(menu,'#define style_name ','static bool selected_style(')
    pre+='static bool selected_style(void);\n'
    pre+=part(menu,'static void set_text(', '/* Keep the native six-row')
    pre+=part(menu,'static void close_book_menu(', 'static void update_book_menu(')
    # Only the localized detail text, scroll content, selection and apply
    # belong to Hammer. Preserve the overflow handling and stock confirmation.
    post=menu[menu.index('static Word open_menu('):]
    post=replace(post,'    menu_weapon=registered(player(PLAYER_RECORD));','    book_view=BOOK_CLOSED;pending_choice=false;')
    post=replace(post,'!installed || !menu_weapon || !menu || !down','!installed || !box || !menu || !down')
    post=replace(post,'!= menu_weapon->kind || !load_profiles()', '!= 2 || !hammer_menu_user()')
    post=replace(post,'== menu_weapon->kind)', '== 2)')
    post=replace(post,'    style_box = box;', '''    style_box = box;style_hunter=selected;
    forge_log(1,"[hammer] box slot=%u row=%u guild=%u selected=%u column=%u",selected,rise_row,
        !U(menu,104),selected_style(),has_book_value_column(menu));''')
    post=replace(post,'if (!installed || box != style_box)', 'if (!installed || !box || box != style_box)')
    post=replace(post,'        bool selected = FIELD(Word, menu, 104)', '''        if (forge_graphics_isMenuOpen()) return 1;
        bool selected = FIELD(Word, menu, 104)''')
    post=post.replace('[rise-base]', '[hammer]')
    for text in ('menu_weapon','SA_','sa_art','BOOK_SKILL_LIST'):
        assert text not in (pre+post),text
    body=part(menu,'static Word describe(', 'static void close_book_menu(')
    body=replace(body,'BOOK_END+SA_TALENTS','BOOK_END')
    body=replace(body,'X 斩斧设置','X 大锤设置')
    body=replace(body,'按 A 设置替换技。','按 A 或 X 编辑大锤替换技。')
    body=replace(body,'Press A to choose Switch Skills.','Press A or X to edit Hammer skills.')
    body=replace(body,'装备崛起风格后可设置朱之书和苍之书的替换技。','装备后可选择大锤替换技。任务内停用狩技。')
    body=replace(body,'Equip Rise Style to edit both scrolls.',r'Equip to edit both Hammer scrolls.\nHunter Arts are disabled on quests.')
    body=replace(body,part(body,'    if(view==BOOK_SKILL_LIST){','if(view==BOOK_SETUP){'),'    ')
    body=replace(body,'book_skill_full(pick_row)?SA_FULL:', '')
    body=replace(body,'option==BOOK_SKILLS?talent_title(settings(menu_weapon->kind)):', '')
    body=replace(body,'if(view==BOOK_SETUP||view==BOOK_SKILL_LIST)','if(view==BOOK_SETUP)')
    body=replace(body,'    if(pick_row>=BOOK_END)show_book_menu(box,BOOK_SKILL_LIST,pick_row-BOOK_END);\n    else if','    if')
    body=replace(body,'    book_view=view;','''    book_view=view;
    forge_log(1,"[hammer] style view=%u book=%u row=%u option=%u",view,edit_book,row,pick_row);''')
    body+=part(menu,'static void update_book_menu(','static Word open_menu(')
    body=replace(body,'        else if(book_view==BOOK_SKILL_LIST)show_book_menu(box,BOOK_SETUP,BOOK_SKILLS-BOOK_SPLIT);\n','')
    body=replace(body,part(body,'            if(row&&book_skill_full(pick_row)){','            bool ok='),'')
    body=replace(body,part(body,'            if(option==BOOK_SKILLS){','            if(!book_editable(option))'),'')
    assert not any(k in body for k in ('SA_', 'sa_', 'BOOK_SKILL_LIST','BOOK_SKILLS','menu_weapon'))
    (run/'hm_menu_draw.h').write_text(body,encoding='utf8')
    (run/'hm_menu_start.h').write_text(pre,encoding='utf8')
    (run/'hm_menu_end.h').write_text(post,encoding='utf8')
    arts=(common/'native_arts.inc').read_text(encoding='utf-8-sig')
    arts=replace(arts,'a==ctx.actor&&active&&active->kind==8&&','a==owner&&')
    arts=replace(arts,'WEAPON_KIND)==8','WEAPON_KIND)==2')
    assert arts.count('base+active->vtable')==2
    arts=arts.replace('base+active->vtable','base+VT').replace('sa_art_owner','hammer_art_owner').replace('[rise-sa]','[hammer]')
    arts=replace(arts,'    if(restore)stock_art_bind(live);','''    if(restore){
        stock_art_bind(live);
        forge_log(1,"[hammer] quest arts restored");
    }''')
    (run/'hm_native_arts.h').write_text(arts,encoding='utf8')
