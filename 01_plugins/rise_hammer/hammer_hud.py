"""Hammer adaptation of the LS/CB scroll HUD. Only staged headers are produced."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
SHARED = HERE.parent / "rise_shared_wire"


def gauge_source():
    # Like rise_common/import_common.py, reuse the draw functions but
    # leave out CB/LS command tables and their gameplay update callbacks.
    src = (SHARED / "scroll_hud.inc").read_text(encoding="utf8")
    src, rest = src.split("static void update_scroll_hud(")
    if not rest.startswith("Word actor, float step)"):
        raise ValueError("Shared HUD update signature changed")
    src = src[:src.index("#if !defined(RISE_LS_ITEMS) && !defined(RISE_CB_METER)")]
    idx = src.index("#ifdef RISE_LS_ITEMS", src.index("static void draw_scroll_guide("))
    tail = src.index("    if (scroll_hud_view.guide == GUIDE_HIDDEN)", idx)
    src = src[:idx] + "    const char *const weapon_commands[] = {\"A\",hm_charge_chord,hm_spin_chord};\n" + src[tail:]
    idx = src.index("static float hud_wire_fill(")
    tail = src.index("static void draw_wirebugs(", idx)
    src = src[:idx] + src[tail:]
    # This port supplies its own language, gauge state and sin approximation.
    for before, after in (
        ('RISE_TEXT("飞","M")', 'hm_hud_zh ? "飞" : "M"'),
        ('#include "std_scroll_tiles.h"', '#include "hm_scroll_tiles.h"'),
        ('WIREBUG_COUNT', 'HM_HUD_WIRES'),
        ('hopper_sine(', 'hm_hud_sine('),
        ('hud_wire_fill(i)', 'hm_hud_fill[i]'),
    ):
        if before not in src:
            raise ValueError(f"Missing shared HUD symbol {before}")
        src = src.replace(before, after)
    if "book_session" in src or "cb_weapon_pad" in src:
        raise ValueError("Foreign HUD state in Hammer renderer")
    return src


def generate(run):
    run = Path(run).resolve()
    if run.parent != HERE.parents[1] / "02_build/latest/runs" or not (run / ".mhgu-task").is_file():
        raise ValueError("Use an isolated work.ps1 task")
    sys.path[:0] = [str(HERE.parent / "rise_charge_blade"), str(HERE.parent)]
    import build_scroll_hud as gui
    from rise_shared_wire.scroll_tiles import write_tiles
    raw = run / "hm_scroll_source.h"
    gui.write_scroll_hud(raw, guide_back=False, item_wheel=False)
    write_tiles(raw.read_text(encoding="ascii"), run / "hm_scroll_tiles.h")
    (run / "hm_gauge.inc").write_text(gauge_source(), encoding="utf8", newline="\n")


if __name__ == "__main__":
    generate(sys.argv[1])

