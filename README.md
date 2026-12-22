# MHGU 崛起风格大锤 / Rise Style Hammer · v0.8.9-Recomp

> **仅提供底板。作者不再维护或更新，遇到问题请自行解决。**  
> **Base project only. The author will not maintain or update it. Please resolve any issues yourself.**

本项目的原创代码、脚本和文档可以自由使用、修改、整合和再发布，无需另行征得作者同意。游戏素材及其他第三方内容的权利归各自权利人所有，不在上述授权范围内。

You may freely use, modify, integrate and redistribute the original code, scripts and documentation in this project without asking the author for further permission. This permission excludes game assets and other third-party content, which belong to their respective owners.

## 中文

[下载安装包](https://github.com/Akumi-xu/MHGU-Rise-Style-Hammer/releases/download/v0.8.9-Recomp/RiseHammer-v0.8.9-Recomp.zip) · [发布页](https://github.com/Akumi-xu/MHGU-Rise-Style-Hammer/releases/tag/v0.8.9-Recomp)

为 MHGU Recomp 提供崛起风格大锤底板，包含武锤、勇锤、水面击、红蓝书、虫技、疾翔、翔虫受身及配套音效和特效。装备、怪物和伤害结算沿用 GU。本版补齐移动前滚后的虫技和疾替，改善滚后收锤及先按 X/A 再补 ZL 的衔接。

1. 使用支持 Forge 和 ARC 差分合并的 Recomp。先移出旧版，将安装包中的 `romfs` 和 `说明.txt` 放入 `mods/RiseHammer/`，启用后重启。无需安装其他武器 MOD。
2. 装备大锤，在道具箱选择「崛起风格」。默认保留公会。按 A 编辑书页，L/R 换页，X 调整肩键和提示。也可在 Forge 的「大锤（Sunbreak）」中设置。
3. 避免同时替换大锤动作库、判定表或公会控制入口。卸载时停用或移出 MOD 并重启。偏好按角色槽保存，清除时只移走 `rise_hammer_a.bin` 和 `rise_hammer_b.bin`，保留 `system`。

已测 Windows Recomp 0.23.4、Forge 2.0.0 单人，包括与 SDK、崛起太刀 1.39.0、崛起斩斧 1.1.8 共装。未验证安卓、联机、实体手柄、全部武器外观及本版与盾斧共装。

## English

[Download the mod](https://github.com/Akumi-xu/MHGU-Rise-Style-Hammer/releases/download/v0.8.9-Recomp/RiseHammer-v0.8.9-Recomp.zip) · [Release page](https://github.com/Akumi-xu/MHGU-Rise-Style-Hammer/releases/tag/v0.8.9-Recomp)

A Rise-style Hammer base for MHGU Recomp with Strength and Courage, Water Strike, both Switch Skill Scrolls, Silkbind attacks, Wiredash, Wirefall, sound and visual effects. Equipment, monsters and damage resolution follow GU. This build restores Silkbind and scroll swap routes after moving forward rolls, improves sheathing after rolls and accepts late ZL after X/A on eligible routes.

1. Use Recomp with Forge and trimmed ARC merging. Remove the old version first. Place `romfs` and `说明.txt` under `mods/RiseHammer/`, enable the mod and restart. No other weapon mods are required.
2. Equip a Hammer and select Rise Style at the Item Box. Guild is the default. Press A to edit, L/R to change pages and X for shoulder buttons and prompts. You can also configure the Hammer in Forge.
3. Avoid conflicting Hammer motion, collision or Guild control replacements. Disable or remove the mod and restart to uninstall. To clear character preferences, remove only `rise_hammer_a.bin` and `rise_hammer_b.bin`. Keep `system`.

Tested in single player on Windows Recomp 0.23.4 with Forge 2.0.0, including a setup with the SDK, Rise Long Sword 1.39.0 and Rise Switch Axe 1.1.8. Android, multiplayer, physical controllers, all weapon models and co-installation with Charge Blade remain unverified for this build.

## 构建 / Building

[大锤源码 / Hammer source](01_plugins/rise_hammer) · [Python dependencies](requirements.txt)

以下供二次开发。仓库保留共用构建脚本的相对目录。游戏资源、第三方工具和生成表需自行准备，单独克隆无法完成构建。以下为原工作区流程，未在独立克隆中重建。

For developers, the source tree keeps the shared build scripts in their original relative locations. Supply your own game data and external tools to generate the tables. These are the original workspace steps. A clean clone alone is insufficient and has not been rebuilt separately.

- Python 3.13, PowerShell, arm-none-eabi-gcc 15.2.1 on PATH or via `ARM_CC`.
- GU RomFS → `04_assets/MHGU_romfs/romfs` and HUD source → `Windows-MHGURecomp/data/romfs/nativeNX`.
- Sunbreak 16.0.1 → `04_assets/MHRS_dump/0100559011740000/romfs` (base and patches through patch_015), `04_assets/MHRS_dump/0100B04011742000/exefs/main`.
- REasy → `.tools/reasy-8c35b7c`, RSZ schema → `01_plugins/hbg_mobile_repair/rise_audio_source_20261115/research/rszmhrise.json`, query_tdb → `.tools/mhrise-recomp/v1.0.137/tools`.
- Shared imports include `.cache/mhw_anim_tools_core`, wwiser at `.tools/mhw_audio_tools/wwiser-master` and arcBarber 1.3 at `.tools/arcBarber-1.3`.

```powershell
python -m pip install -r requirements.txt
$run = .\00_env\work.ps1 -New hammer
$hm = '01_plugins/rise_hammer'
python -B $hm/source.py $run
python -B $hm/build.py $run
python -B $hm/check.py $run
python -B $hm/check_fx.py $run
python -B $hm/check_exits.py $run
python -B .tools/arcBarber-1.3/arctool.py trim 04_assets/MHGU_romfs/romfs $run/RiseHammer --out $run/dist/RiseHammer --flat
```

差分输出 / Trimmed output → `$run/dist/RiseHammer`. 
