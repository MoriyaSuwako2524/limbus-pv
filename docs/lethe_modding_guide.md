# Lethe 人格 mod 制作手册：接口、格式与坑

来自以实玛利「高级定制::Anthropic Claude」（人格 ID 10850）的制作过程。对应版本：

| 组件 | 版本 |
|---|---|
| Lethe | 1.2.7 |
| ModularSkillScripts（下称 Modular） | 5.4.9 |
| Motions | 1.0.0 |
| 游戏运行环境 | Unity 6000.3.12f1，IL2CPP，BepInEx 6 |

接口行为来自反编译这几个插件（2026-12），标 ★ 的在游戏里实际用过。插件或游戏更新后请重新核对。本文不含游戏文件、官方素材和 mod 成品。

目录：[1 总览](#1-总览) · [2 数据](#2-数据-custom_limbus_data) · [3 文案和图片](#3-文案和图片) · [4 Modular 脚本](#4-modular-脚本) · [5 Lua 接口](#5-lua-接口) · [6 Motions](#6-motions-动作) · [7 自写插件](#7-自写-bepinex-插件) · [8 游戏内特效](#8-游戏内特效) · [9 语音](#9-语音) · [10 调试](#10-调试与发布)

---

## 1. 总览

### 1.1 该用哪一层

| 要做的事 | 用什么 |
|---|---|
| 人格、技能、被动、状态的数值 | Lethe `custom_limbus_data/` |
| 触发条件、资源、换技能、逐币效果 | Modular 行内脚本或 Lua |
| 自己的小人、动作、命中时刻、镜头 | Motions |
| 全屏特效、改界面、改播放流程、自定义语音触发 | 自写 BepInEx 插件 |

规则尽量不进插件。插件坏了，人格仍然能打。

### 1.2 目录

```
Lethe/BepInEx/plugins/Lethe/mods/<Mod>/
  config.json                         可选：modName、modID、dependenciesList、excludedFilesList
  custom_limbus_data/<数据类>/*.json   如 personality、personality-passive、skill、passive、buff
  custom_limbus_locale/<语言>/<表>/*.json
  custom_buffs/<状态名>.txt            空文件，文件名就是新的状态关键词
  custom_unit_keywords/<关键词>.txt    空文件，同上
  custom_sprites/*.png|*.mp4
  modular_lua/*.lua
  motion_appearances/<外观名>/         Motions：全新外观
  custom_motions/<官方外观ID>/         Motions：覆盖已有外观
```

其他目录还有 `custom_appearance`（.bundle）、`custom_sounds`、`custom_panics`、`custom_synergy_keywords`、`custom_encounters`、`custom_stories`、`custom_chapters`、`custom_maps`。

- 文件夹名加前缀 `DISABLED_` 停用 mod，`FULLDISABLED_` 彻底跳过。
- `custom_buffs` 等登记文件认的扩展名是 `txt`、`shane`、`gun`、`limi`、`lethe`。

### 1.3 改了什么，要怎么重载

| 改动 | 生效方式 |
|---|---|
| Lua、图片 | 回到主界面时重新读取 |
| JSON 数据、文案 | 在游戏里按 `8`（Lethe 的 ReloadData），会重新加载数据并回主界面 |
| Motions 动作 | 每次进入战斗时重新读取 |
| 新的状态名、单位关键词 | 重启游戏（枚举在插件加载时注入） |
| 插件 DLL | 重启游戏 |

按 `0` 可以导出数据。启动时 Lethe 也会把原版数据导出到 `plugins/Lethe/dumpedData/limbus_data/<数据类>/`。**写任何 JSON 之前，先在这里找一个最像的官方条目照抄。** 目录名就是 `custom_limbus_data` 下该用的目录名。

---

## 2. 数据 `custom_limbus_data/`

所有文件都是 `{"list": [ … ]}`。

### 2.1 人格 `personality/`

```json
{"list": [{
  "id": 10850,
  "appearance": "!motions_10850_Ishmael_Claude",
  "characterId": 8,
  "rank": 3,
  "unitKeywordList": ["SMALL", "AI_MODEL"],
  "skillKeywordList": ["Charge", "Sinking"],
  "hp": {"defaultStat": 70, "incrementByLevel": 2.6},
  "minSpeedList": [3, 3, 4, 4], "maxSpeedList": [6, 6, 7, 7],
  "defenseSkillIDList": [1085004, 1085007],
  "initBuffList": [{"level": 1, "list": [{"buff": "ClaudeTokens", "stack": 1, "turn": 10}]}],
  "breakSection": {"sectionList": [60]},
  "resistInfo": {"atkResistList": [{"type": "SLASH", "value": 1}, {"type": "PENETRATE", "value": 0.5}, {"type": "HIT", "value": 2}]},
  "attributeList": [
    {"skillId": 1085001, "number": 3}, {"skillId": 1085002, "number": 2}, {"skillId": 1085003, "number": 1},
    {"skillId": 1085005, "number": 0}, {"skillId": 1085006, "number": 0}
  ]
}]}
```

（节选，其余字段如 `season`、`panicType`、`mentalConditionInfo` 照抄官方。）

- ID 留出余量，避开官方以后会用的号段。
- ★ **战斗中会换上来的技能也要登记在 `attributeList`，张数填 0。** 不登记，演出会卡住。
- `defenseSkillIDList` 第一个是默认守备。
- 官方外观直接写外观 ID；Motions 新外观写 `!motions_<外观名>`。

### 2.2 被动 `passive/` 和 `personality-passive/`

```json
{"id": 1085011,
 "attributeStockCondition": [{"type": "AZURE", "value": 3}],
 "requireIDList": ["Modular/TIMING:WhenUse/LUA:claude_ishmael/LUAMAIN:prompt_use"]}
```

- 脚本写在 `requireIDList` 里。条件用 `attributeStockCondition`（拥有）或 `attributeResonanceCondition`（共鸣），都不写就是无条件。
- `personality-passive` 按同步等级列出战斗被动和支援被动。高一级的列表要把低级的也写上：

```json
{"list": [{"personalityID": 10850,
  "battlePassiveList": [{"level": 1, "passiveIDList": [1085001, 1085002]}, {"level": 2, "passiveIDList": [1085001, 1085002, 1085011]}],
  "supporterPassiveList": [{"level": 3, "passiveIDList": [1085021]}]}]}
```

### 2.3 技能 `skill/`

```json
{"id": 1085001, "skillType": "SKILL", "skillTier": 1, "requireIDList": [],
 "skillData": [
  {"gaksungLevel": 1, "attributeType": "AMBER", "atkType": "PENETRATE", "defType": "ATTACK",
   "skillTargetType": "FRONT", "targetNum": 1, "skillLevelCorrection": 2, "defaultValue": 4,
   "canDuel": true, "canChangeTarget": true, "canTeamKill": false,
   "skillMotion": "S1", "viewType": "BATTLE", "parryingCloseType": "NEAR", "iconID": "1080101",
   "abilityScriptList": [{"scriptName": "Modular/TIMING:WhenUse/LUA:claude_ishmael/LUAMAIN:use(1)"}],
   "coinList": [
     {"operatorType": "ADD", "scale": 4, "abilityScriptList": [{"scriptName": "Modular/TIMING:OSA/LUA:claude_ishmael/LUAMAIN:s1_hit(1)"}]},
     {"operatorType": "ADD", "scale": 4, "abilityScriptList": [{"scriptName": "Modular/TIMING:OSA/LUA:claude_ishmael/LUAMAIN:s1_hit(2)"}]}]},
  {"gaksungLevel": 4, "defaultValue": 5}]}
```

| 字段 | 含义 |
|---|---|
| `gaksungLevel` | 同步等级。更高等级只写**有变化**的字段 |
| `skillLevelCorrection` | 攻击等级修正 |
| `defaultValue` / `coinList[].scale` | 基础威力 / 硬币威力 |
| `targetNum` | 攻击权重 |
| `defType` | `ATTACK` 攻击、`GUARD` 防御、`EVADE` 闪避、`COUNTER` 反击 |
| `skillMotion` | 对应 Motions 的动作名，`S1`–`S21`、`Default` 等 |
| `attributeType` | 罪孽。游戏内部名和颜色对应：CRIMSON 暴怒、SCARLET 色欲、AMBER 怠惰、SHAMROCK 暴食、AZURE 忧郁、INDIGO 傲慢、VIOLET 嫉妒 |
| `atkType` | `SLASH` 斩击、`PENETRATE` 突刺、`HIT` 打击 |

> 改罪孽后要把**每一个** `gaksungLevel` 都查一遍，高等级里可能还留着旧值。

### 2.4 状态 `buff/`

先在 `custom_buffs/` 放同名空文件，再写数据：

```json
{"id": "ClaudeTokens", "iconId": "ClaudeTokens", "subIdList": ["Charge"],
 "buffClass": "UsedTurnReportSinBuff", "buffType": "Positive", "attributeType": "VIOLET",
 "maxTurn": 20, "canBeDespelled": true, "destroyableOnZeroTurn": false, "destroyableOnBothZero": true,
 "categoryKeywordList": ["SIN", "CHARGE"],
 "list": [{"ability": "LoseTurnOnRoundEnd", "value": 1}]}
```

- **stack 是强度，turn 是层数。** 全文和所有接口都是这个顺序。
- `subIdList` 写官方关键词，就能被官方的充能、沉沦等效果识别。这里写 `Charge`，队友给充能时会加到 Tokens 上。
- `buffClass` 用过三种：`UsedTurnReportSinBuff`（带消耗统计的特殊充能）、`NonvolatileBuff`（常驻）、`VolatileBuff`（一回合）。
- `list[].ability` 可以写官方能力名，也可以写 Modular 脚本，敌人身上的状态就靠它触发：

```json
"list": [{"ability": "SpeedAdderAsStack", "value": 1}]
"list": [{"ability": "AtkSkillPowerResultAdderAsStack", "value": -5}]
"list": [{"ability": "Modular/TIMING:EndBattle/LUA:claude_ishmael/LUAMAIN:oracle_end"}]
```

---

## 3. 文案和图片

### 3.1 文案 `custom_limbus_locale/<语言>/<表>/*.json`

每张表都是以 ID 为键的对象（不是 `list`）：

```json
// skillList
{"1085001": {"id": 1085001, "levelList": [{"level": 1, "name": "思考中……",
   "desc": "[EndSkill] 消耗8层[ClaudeTokens]……",
   "coinlist": [{"coindescs": [{"desc": "[OnSucceedAttack] 对目标施加2级[Sinking]强度"}]}]}]}}
// passiveList
{"1085001": {"id": 1085001, "name": "Tokens 计费", "desc": "……"}}
// bufList 和 keywordList 都要写
{"ClaudeTokens": {"id": "ClaudeTokens", "name": "Tokens", "desc": "……", "summary": "特殊充能", "undefined": "-"}}
// personalityList
{"10850": {"id": 10850, "title": "高级定制::\nAnthropic Claude", "name": "以实玛利", "nameWithTitle": "以实玛利", "desc": "……"}}
// uiList：自定义单位关键词的显示名
{"UnitKeyword_AI_MODEL": {"id": "UnitKeyword_AI_MODEL", "content": "AI模型"}}
```

- `[ClaudeTokens]`、`[Sinking]` 会显示成带图标的关键词，`[WhenUse]`、`[OnSucceedAttack]` 会显示成时机标签。
- 只读取**当前语言**的目录（配置项 `LocaleLoad` 可以指定别的）。想在各语言下都显示中文，就把同一份内容放进 `EN`、`JP`、`KR`，改字时三份一起改。
- `personality-voice`（人格语音文本）**没有**自定义表，要用插件塞进去，见第 9 节。

### 3.2 图片 `custom_sprites/`

| 文件名 | 用处 |
|---|---|
| `buffIcon_<iconId>` | 状态图标。文字中的小图标会缩到 128×128 |
| `skill_<iconID>`，没有再找 `skill_<技能ID>` | 技能图标 |
| `profile_<人格ID>` | 头像 |
| `info_<ID>` / `info_gacksung_<ID>` | 编队立绘，初始 / 三觉 |
| `cg_<ID>` | 大图 |

- ★ **大图接口不区分初始和三觉**，两边都会取 `cg_<ID>`。要分开，需在插件里补 `PlayerUnitSpriteList.GetCGData` 的后置补丁，按 `gacksung` 参数换图。
- 查找方式是「路径**包含**这个名字」，取第一个。`xxcg_10850.png` 也会被当成 `cg_10850`，所以别起会互相包含的名字，也别把这类字符串写进目录名。

---

## 4. Modular 脚本

可以写在技能、硬币、被动、状态能力里，格式统一：

```
Modular/TIMING:<时机>/<批次>/<批次>/…
```

### 4.1 语法

- `/` 分批次，`:` 分同一批次里的语句，按顺序执行。全部空白会先被删掉。
- 每批里的 `IF(条件)` 不成立时，只跳过**本批剩下的部分**，下一批照常执行。
- `VALUE_0`–`VALUE_9`：十个整数变量，只认一位数字。赋值写成 `VALUE_0:getdata(Self,1)`。
- 数字参数的写法：

| 写法 | 含义 |
|---|---|
| `5`、`-5` | 数字 |
| `VALUE_3` | 变量 |
| `mVALUE_0-VALUE_1` | `m` 开头是算式，**从左到右算，没有优先级** |
| `Ghpcheck{Self-%}` | `G` 开头直接取值，`{}` 代替括号，`-` 代替逗号 |

算符：`+ - *`，`%` 是**除法**，`?` 是取余，`!` 取较小，`¡` 取较大。结果取整。

条件：`IF(VALUE_0>3)`、`IF(AND,VALUE_0>3,VALUE_1=2)`、`IF(OR,…)`、`IF(XOR,…)`、`IFNOT(…)`。只有 `<`、`>`、`=`，没有 `>=`。

> `STOPIF(条件)` 的名字有歧义：代码里它和 `CONTINUEIF` 一样，条件**不成立**时停止整段脚本。想在条件成立时停止，用 `CONTINUEIFNOT(条件)`。

其他开关：`LOOP:<目标>` 对每个目标各执行一次；`CLEARVALUES` 每次执行前把变量清零，不写的话变量会留着上次的值。

★ 行内脚本实例，把整场计数同步到全场状态：

```
Modular/TIMING:EndSkill
  /VALUE_0:getdata(Encounter,1085100)/VALUE_1:stagebuf(ClaudeContext,stack)
  /VALUE_2:mVALUE_0-VALUE_1/stagebuf(ClaudeContext,add,stack,VALUE_2)
```

（为了好读折了行，实际写成一行。）

### 4.2 时机

| 分类 | 时机 |
|---|---|
| 回合 | `RoundStart`、`AfterSlots`（行动槽生成后）、`StartBattle`（开打）、`EndBattle`（回合战斗结束）、`EncounterStart` |
| 技能 | `BeforeUse`、`WhenUse`、`BeforeAttack`、`EndSkill` |
| 命中 | `BSA`（命中前，= BeforeSA）、`OSA`（命中后，= OnSucceedAttack）、`BWH` / `WH`（自己被命中前后） |
| 拼点 | `StartDuel`、`WinDuel`、`DefeatDuel`、`DuelClash`、`AfterDuelClash` |
| 硬币 | `OnCoinToss`、`BeforeAnyFlip`、`TryForcedCoinResult`、`OnCoinAfterAttack` |
| 守备 | `BeforeDefense`、`OnSucceedEvade`、`OnDefeatEvade`、`DefenseSwitch`、`DefenseCycle` |
| 体力 | `Immortal`、`ImmortalOther`、`AfterChangeHP`、`OnZeroHP`、`OnDie`、`OnBreak` |
| 状态 | `OnGainBuff(关键词)`、`OnUseBuff`、`BufMaxStackAdder`、`BufMaxTurnAdder` |
| 目标 | `CanDealTarget`、`CanDuel` |
| 预览 | `FakePower`、`ExpectedBasePower`：只影响界面上的预测威力 |

- `OSA`、`BSA` 可以带条件：`OSA(Head)`、`OSA(Tail)`、`OSA(Crit)`、`OSA(NoCrit)`。
- 群攻时，同一枚硬币会对每个目标各触发一次 `OSA`。
- 有些时机用 `VALUE_9` 传入和传出结果。`CanDealTarget` 进来时是 1，改成 0 就表示这枚硬币不能打这个目标，目标用 `Victim` 指代。

### 4.3 目标写法

| 写法 | 含义 |
|---|---|
| `Self`、`Target`（当前结算的目标）、`MainTarget`、`Victim`、`Killer` | 单个 |
| `EveryTarget`、`SubTarget`、`All` | 本技能目标 / 副目标 / 全场 |
| `EveryCoreAlly`、`EveryCoreEnemy` | 我方 / 敌方全体，按本体算 |
| `inst<实例号>`、`id<单位ID>`、`adjLeft` | 指定单位、相邻单位 |
| `LowestHPAlly1`、`RandomEnemy2` 一类组合 | 词缀组合：`Slowest` `Fastest` `HighestHP` `LowestHP` `Random`，加 `Ally`/`Enemy`，可再加 `ExceptSelf`、`ExceptTarget`、`NoParts`、`AbnoOnly`。末尾数字是人数，默认 1；加 `$状态名` 只选带该状态的 |

异想体的部位是单独的单位，需要本体时用带 `Core` 的写法。最后一行的组合我们没有用过，用前先试。

---

## 5. Lua 接口

### 5.1 调用

```
Modular/TIMING:OSA/LUA:claude_ishmael/LUAMAIN:s1_hit(1)
```

- `LUA:` 后是文件名（不带扩展名），`LUAMAIN:` 是要调用的函数，参数可以是数字、`true`/`false`、字符串。
- **文件名在所有 mod 之间共用**，重名的后一个会被跳过。取一个独特的名字。
- `LUA` 不能和行内批次、`LOOP` 混用。
- ★ **每次触发都会从头执行整个文件**，再调用函数。文件里的局部变量每次都是新的，要保存的东西用 `setdata`。
- 所有行内指令和取值都能当函数调用。传进去的小数会**截断成整数**，不能传表。
- 报错只写日志，不会中断游戏。语法错误在回主界面加载时就会报。

### 5.2 存数据

| 接口 | 范围 | 说明 |
|---|---|---|
| `setdata(目标, 编号, 值)` / `getdata(目标, 编号)` | 单位；目标写 `"Encounter"` 是整场 | 编号和值都是整数，没存过返回 0。每场战斗清空 |
| `setldata(目标, "键", 值)` / `getldata` | 单位 | 可存任意 Lua 值，没存过返回 nil |
| `setgdata("键", 值)` / `getgdata` | 全局 | 不会随战斗自动清空，用 `clearallgdata` 清 |

编号是所有 mod 共用的，用自己的 ID 段（如 `1085001`）避免冲突。插件里也能读：`SkillScriptInitPatch.GetModUnitData(单位指针, 编号)`，★ 我们就是这样让画面跟着规则走的。

### 5.3 常用函数

| 函数 | 说明 |
|---|---|
| `buf(目标, 状态, 强度, 层数, 回合)` | 回合：0 本回合，1 下回合。负数是减少；**再加第六个参数**就算「消耗」，会计入消耗统计 |
| `bufcheck(目标, 状态, "stack"\|"turn"\|"+"\|"*")` | 默认连同 `subIdList` 归属的状态一起算；第四个参数写 `"main"` 只算它自己。`"turnConsumed"`、`"stackConsumed"` 查消耗量 |
| `destroybuff(目标, 状态, 回合)` | 移除 |
| `hpcheck(目标, "hp"\|"%"\|"max"\|"missing")` | 目标不存在时返回 −1 |
| `healhp(目标, 数值或"30%")` | 负数是扣血 |
| `bonusdmg(目标, 数值, 攻击类型, 罪孽)` | 类型和罪孽用编号，−1 是不计该抗性。4 是忧郁 |
| `base(n)` `scale(n)` `final(n)` `clash(n)` | 基础威力、硬币威力、最终威力、拼点威力 |
| `dmgmult(n)` `dmgadd(n)` `critchance(n)` | 伤害 +n%、伤害 +n、暴击率 |
| `headschance(n)` | 正面概率，负数就是更容易反面 |
| `makeunbreakable("all")` 或序号（从 0 开始） | 不可破坏硬币，−1 是当前这枚 |
| `changeskill(技能ID)` | 换掉正在使用的技能，`DefenseSwitch` 时机用它换守备 |
| `skillslotreplace("All", 旧ID, 新ID)` | 换行动槽里的技能，"All" 可改成槽位号 |
| `insertskill(技能ID, "bottom", 槽位号)` | 直接改某个槽的下方（或上方）技能 |
| `refreshallslotvisual()` | 换完技能后刷新界面，**不调用就看不到变化** |
| `refreshspeed(目标)` | 速度类状态变化后重算速度 |
| `setimmortal(1)` | 只在 `Immortal` 时机里有效，保住 1 点体力 |
| `reusecoin`、`atkweight`、`changemotion`、`battledialogline` | 复用硬币、攻击权重、换动作、头顶气泡 |
| `selecttargets("EveryTarget")` | 返回目标表，每项是 `"inst123"`，可以直接当目标用 |
| `getinstid(目标)`、`getskillid()`、`getround()`、`haskey(目标, "AND", 关键词…)` | 查询 |
| `log(…)` | 写日志 |

> **同一次脚本执行里，`base`、`scale`、`dmgmult`、`headschance` 是覆盖，不是累加。** `dmgmult(10)` 后再 `dmgmult(20)`，结果是 20。写在不同被动或不同脚本条目里的，才会各自生效再相加。

面向对象的接口在 `ModsaInterface` 上：`GetVALUE` / `SetVALUE`、`FetchModsaUnitModel()`、`FetchModsaSkillModel()`、`FetchModsaCoinModel()`、`FetchUnitList(…)`、`Heal(…)`、`BonusDmg(…)` 等。

### 5.4 写法范例

**每枚硬币只结算一次**（群攻时 `OSA` 会触发多次）：

```lua
local D_ONCE = 1085020
function use() for i = 1, 4 do setdata("Self", D_ONCE + i, 0) end end   -- 挂在 WhenUse
local function first(i)
  if getdata("Self", D_ONCE + i) == 1 then return false end
  setdata("Self", D_ONCE + i, 1); return true
end
```

**让一枚硬币只打指定目标**（时机 `CanDealTarget`）：

```lua
if getinstid("Victim") ~= lock then ModsaInterface:SetVALUE(9, 0) end
```

锁定的目标存进 `setdata`，不要在每次判定时重选，因为同一枚硬币会对每个候选目标各问一次。

**回合开始换技能**（时机 `AfterSlots`）：

```lua
function slots()
  skillslotreplace("All", 1085003, 1085005)
  refreshallslotvisual()
end
```

**锁血**：`Immortal` 里 `setimmortal(1)` 并记标记；`AfterChangeHP` 里确认体力真的到 1，再扣资源；下回合 `RoundStart` 才回血。`Immortal` 一次攻击可能触发多次，不要在里面直接扣资源。

**全场状态**（像血宴那样显示在左上角）：先 `stagebuf(状态, init, Self)`，再 `stagebuf(状态, add, stack, n)`，读取用 `stagebuf(状态, stack)`。左上角的栏只认识官方状态，自定义的要用插件教它，见 7.4。

### 5.5 在游戏外运行同一份 Lua

用 Python 的 `lupa` 执行真正上线的脚本，补上用到的十几个接口，其余填空函数：

```python
from lupa import LuaRuntime
L = LuaRuntime(unpack_returned_tuples=True); G = L.globals()
G.getdata = lambda u, k: store(u).get(k, 0)
G.setdata = lambda u, k, v: store(u).__setitem__(k, v)
G.bufcheck = …; G.buf = …; G.selecttargets = lambda k: L.table_from(foes)
for name in "log base scale dmgmult headschance refreshallslotvisual".split(): G[name] = lambda *a: None
L.execute(open("my_script.lua").read())
```

适合查逻辑、跑资源循环。注意结算顺序：命中时先触发已有的沉沦，再执行 `OSA`。

---

## 6. Motions 动作

### 6.1 外观

```
motion_appearances/10850_Ishmael_Claude/
  appearance.json          {"base": "10801_Ishmael_BaseAppearance"}
  S1.json … S6.json        每招的时间轴
  motions/S1/              第 1 枚硬币
  motions/S1_1/            第 2 枚硬币
  motions/S1_2/            第 3 枚硬币
  motions/Idle/ …
```

- `base` 是借用动作槽的官方外观，画面会被隐藏。不写则用基础李箱。
- ★ 外观文件夹名**不能包含 `Appearance`**，否则直接跳过。
- `_数字` 变体只对 S 开头的动作有效。`Damaged_2`、`Damaged_3` 本身就是动作名。
- ★ 没提供的动作会露出底座人物。至少补齐：

```
Idle Move Default Evade Guard Attack Damaged Damaged_2 Damaged_3 Break Dead Retire Retreat UnRetreat
Parrying Parrying_Range Parrying_Lose Duel_Ready Duel_Ready_Actor Duel_Ready_Target Duel_Win Duel_Lose Duel_Compation
Reload RoundEndAction，以及用到的 S1–S21
```

### 6.2 逐帧画面 `motions/<动作>/animation.json`

```json
{"duration": 1.7, "ppu": 200, "filter": "bilinear",
 "frames": [{"t": 0.0, "sprite": "000.png", "scale": 1.0, "offset": [0.12, 0.0]}],
 "sfx": [{"t": 0.4, "file": "slash.wav", "clipIn": 0, "duration": 0.9}]}
```

- `offset` 单位是游戏里的米，相对脚底中点：x 是图片中心，y 是图片底边。
- `ppu` 是每米多少像素，默认 200。`filter` 写 `point` 是硬边缩放。
- 没有 `animation.json` 时，把目录里的 PNG 按名字排序、以 12 fps 播放。
- PNG 必须是非索引的 8 位图。
- 音效用 WAV，音量跟随游戏的音效设置。`duration` 是**截断时长**，0 表示放完。

### 6.3 时间轴 `S*.json`

```json
{"coins": [{
  "totalDuration": 1.7,
  "phases": [
    {"type": "ToTargetWide", "start": 0, "end": 0, "steps": 1, "duration": 0.2, "easingType": "OutQuad", "move": {"x": 4.547, "y": 0, "z": 0}},
    {"type": "GiveDamage", "start": 0.58235, "end": 0.58235, "steps": 1, "damageRatio": 1,
     "damage": {"multiHit": 6, "multiHitDuration": 0.5, "isUpAttack": false},
     "sturn": {"sturnType": "KNOCKBACK", "sturnDir": "DIR_TOTARGET", "sturnTiming": "ALL", "forcePower": 1}}],
  "hitCheckers": [{"time": 1.0, "isNextMotionCoinDelay": 0}],
  "shakes": [{"start": 0.58, "duration": 0.15, "strength": 0.2, "vibrato": 40, "randomness": 70, "fadeOut": true}],
  "zooms": [], "rotates": [], "vfx": []
}]}
```

- `coins` 按硬币顺序，一枚一个。
- ★ **所有 `start`、`end`、`hitCheckers.time` 都是占 `totalDuration` 的比例（0–1）；所有 `duration` 是秒。**
- `phases.type`：`ToTarget`（按半径走到目标）、`ToTargetWide`（按向量停在目标前）、`Relative`（相对位移）、`MoveEnemy`（直接设定敌人位置）、`GiveDamage`（伤害）。
- `steps` 是在 `start` 到 `end` 之间放几次，**不写就是 0，等于没有这一段**。
- 一枚硬币可以有多个 `GiveDamage`，用 `damageRatio` 分配。
- `hitCheckers` 不写时默认在 15% 处。我们统一放在 1.0，让动作完整播完再接下一枚。
- `S*.json` 的 `totalDuration` 和 `animation.json` 的 `duration` 保持一致。

官方节奏参考（近两年 75 个人格，60 fps，首枚命中的中位数）：S1 第 28 帧，S2 第 28 帧，S3 第 50 帧。命中、震屏、特效、声音要落在同一拍。

### 6.4 其他入口

- `custom_motions/<官方外观ID>/`：同样的格式，覆盖已有人格。
- `.bundle`：放 Unity 时间轴和预制体，逐帧图做不到的特效可以走这里。
- `custom_motions/` 下名字含 `DASHBOARD`、`CUSTOMSCREEN`、`PRODUCE` 或 `MOTIONBUFF_<状态名>` 的文件夹是保留用途，分别对应行动面板、屏幕边框、演出、状态特效。

### 6.5 图太多时：自定义压缩包

全套 PNG 解码慢、占显存。★ 我们给 `SpriteMotionLoader.Build` 打前置补丁，目录里有 `frames.cbp` 就读它，没有则走原流程。格式（小端）：

```
int32   'CBP1' (0x31504243)
double  总时长
int32   帧数 n
n ×     float t, 偏移x, 偏移y, ppu;  int32 宽, 高, 字节数
deflate 全部帧的 BC7 数据依次相接（raw deflate，没有 zlib 头）
```

- BC7 宽高必须是 4 的倍数。Python 用 `etcpak.compress_bc7`，行序上下颠倒。
- 缩小前先转预乘透明，透明边缘向外渗色，否则描边发黑。
- 画面相同的动作放一个 `alias.txt`，写另一个目录的相对路径，共用贴图。

---

## 7. 自写 BepInEx 插件

### 7.1 工程

```xml
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup><TargetFramework>net6.0</TargetFramework><AllowUnsafeBlocks>true</AllowUnsafeBlocks><LangVersion>latest</LangVersion></PropertyGroup>
  <ItemGroup>
    <Reference Include="$(Lethe)/BepInEx/core/*.dll"    Private="false" />
    <Reference Include="$(Lethe)/BepInEx/interop/*.dll" Private="false" />
    <Reference Include="$(Lethe)/BepInEx/plugins/*.dll" Private="false" />
  </ItemGroup>
</Project>
```

`interop/` 是 BepInEx 首次启动时生成的游戏接口。`dotnet build -c Release -p:Lethe=<Lethe 目录>`，把 DLL 放进 `BepInEx/plugins/`。以后重编时，`plugins/*.dll` 会把自己的旧 DLL 也引用进来，出现类型重名警告（CS0436），可以忽略。

```csharp
[BepInPlugin("you.yourmod", "YourMod", "1.0.0")]
[BepInDependency("Limi.Motions")]
public class Main : BasePlugin {
  internal static ManualLogSource L;
  public override void Load() {
    L = Log; var h = new Harmony("you.yourmod");
    foreach (var t in new[] { typeof(PatchA), typeof(PatchB) })      // 一个失败不影响其他
      try { h.PatchAll(t); L.LogInfo("patched " + t.Name); } catch (Exception e) { L.LogError($"patch {t.Name}: {e}"); }
    AddComponent<Driver>();                                          // 每帧更新用的 MonoBehaviour
  }
}
```

IL2CPP 注意：

- 自定义 `MonoBehaviour` 要有 `public Driver(IntPtr p) : base(p) { }`。
- 类型转换用 `TryCast<T>()`，不能用 `as`。
- 传给网格的数组用 `Il2CppStructArray<T>` 并反复使用，不要每帧新建。
- 比较或缓存对象用 `((Il2CppObjectBase)x).Pointer`。
- 运行时创建的贴图要设 `HideFlags.HideAndDontSave`，否则换场景会丢。

### 7.2 看游戏代码

```bash
ilspycmd -p -o out/ motions.dll                       # 插件：能看到完整实现
ilspycmd -t BattleUnitView interop/Assembly-CSharp.dll # 游戏：只有类型和签名，没有方法体
```

游戏方法里写了什么看不到，只能打补丁加日志来观察调用顺序。

### 7.3 用过的挂接点 ★

| 目的 | 类.方法 | 说明 |
|---|---|---|
| 播放动作时介入 | `Motions.MotionInjector.PlayCustomMotion(appearance, detail, index)` | `index` 是第几枚硬币的动作。后置补丁里可换帧、换音效 |
| 换动作资源 | `Motions.SpriteMotionLoader.Build` / `LoadCharacterFolder` | 自定义格式、额外的配色套组 |
| 拦下卸载 | `Motions.MotionData.UnloadAll` | 见 7.5 |
| 暂停战斗流程 | `StageController.FixedUpdate` | 前置返回 false 就停在这一拍；务必加超时 |
| 战斗结束 | `StageController.EndStage` | `IsWin` 判断胜负 |
| 换场景 | `GlobalGameManager.LoadScene` | 在这里清理所有自建物体 |
| 主界面就绪 | `LobbyUIPresenter.Initialize` | 需要游戏先初始化好的事放这里 |
| 左上角状态栏 | `StageBuffUI.Init`、`CreateUIData`、`ApplyUIData`、`SetData`、`RefreshStacks`、`GetExchangeBuffIcon` | 见 7.4 |
| 大图 | `PlayerUnitSpriteList.GetCGData` / `SetCgData`、`UnitInformationLeftSideIllust.SetIllustSprite`、`UnitInformationFullScreenIllust.SetSprite` | 换图、叠加动态立绘 |
| 单位语音 | `BattleUnitView.SetPlayVoice` | 静音底座人物的原声 |

常用对象：

```csharp
var view = appearance.GetView();                       // CharacterAppearance → BattleUnitView
var unit = view._unitModel;                            // → 数据端 BattleUnitModel
int shownHp = view._uiManager.DisplayState._hp;        // 画面上的体力
var sv = view.GetCurrentSkillViewer();                 // 正在播放的技能
var targets = sv.GetCurrentTargets();                  // 这枚硬币打到的单位
int coins = sv._coinLogs.Count;                        // 这一招实际打出几枚硬币
var sync = appearance.transform.FindChild("Motions_Sandbox_Test").GetComponent<SidecarSyncBehavior>();
sync.Frames; sync.FrameTimes; sync.SoundCues; sync.CurrentMotion; sync.CurrentCoin; sync.SlaveDirector.time;
sync.ResetFrameCursor();                               // 换帧之后调用
view._uiManager.ShowDialog(new BattleDialogLine(text, ""), seconds, true);   // 头顶气泡
SingletonBehavior<BattleObjectManager>.Instance.GetViewList(UNIT_FACTION.NONE);   // 场上所有单位
SingletonBehavior<BattleCamManager>.Instance.CurCam;                              // 当前相机
SingletonBehavior<BattleMapManager>.Instance._mapObject._currentMap;              // 当前地图
Lethe.Patches.CustomBuffs.ParseBuffUniqueKeyword("ClaudeContext");                // 状态名 → 枚举
Lethe.Patches.Texture.LoadSpriteFromFile("buffIcon_ClaudeContext");               // custom_sprites 里的图
```

### 7.4 左上角显示自定义全场状态

1. `StageBuffUI.Init` 后，把状态名加进 `_checkBuffList`，枚举加进 `_checkBuffKeywordList`。
2. `CreateUIData` 和 `GetExchangeBuffIcon` 遇到自己的枚举时，返回自己的图标和名称。
3. 在 `ApplyUIData`、`SetData`、`SetActive`、`RefreshStacks`、`SetData_Tooltip` 之后再写一遍图标、数字、说明，隐藏用不到的副图标。只改一处会被别的刷新覆盖。

### 7.5 踩过的坑

| 现象 | 原因 | 做法 |
|---|---|---|
| 一装插件，主界面和全部语音报错 | 加载时就给 `VoiceGenerator` 打补丁，提前触发了静态初始化 | 等 `LobbyUIPresenter.Initialize` 之后再打 |
| 胜利后小人消失 | Motions 在 `EndStage` 就卸载贴图，人物还站在场上 | 结算期间拦下 `UnloadAll`，换场景时放行 |
| 敌人已死，还在播后面硬币的动作 | 动作请求照样会来 | 和 `_coinLogs.Count` 比较，多出来的停在上一帧，并清掉音效 |
| 最后一枚没打出，却做了它的起手 | 起手画在上一枚的片段末尾 | 起手画在自己那枚的开头 |
| 台词比画面早 | 游戏**先算完整个回合再播放** | 看 `DisplayState`，不看 `_unitModel` |
| 全屏动画中途被待机顶掉 | 别的动作请求插进来 | 播放期间在 `PlayCustomMotion` 前置里拦住 |
| 暂停流程后卡死 | 动画没正常结束 | 用真实时间做超时，到点强制放行 |
| 初始立绘显示成三觉 | Lethe 只找 `cg_<ID>` | 见 3.2 |
| 日志被刷满 | 每帧代码出错 | 同一处错误只记前几次 |

---

## 8. 游戏内特效

### 8.1 画法

逐帧图适合贴着角色的特效。全屏、跟随敌人、跟随数值的，用一张 `Mesh` 装许多小方块，每帧只改顶点、颜色和 UV：

- 预先分配固定数量的方块，用不到的顶点归零。
- `mesh.bounds` 设得很大，避免被相机剔除。
- 材质从临时的 `SpriteRenderer.sharedMaterial` 复制，省得自己带着色器。

几何计算写成**不引用 Unity 的类**，只输出「四个顶点 + 颜色 + 贴图编号」。同一份代码能在游戏外渲染成视频检查，也能统计方块数来定上限。

### 8.2 挂在哪里、排在第几层

- ★ **挂在敌人贴图节点下面的子物体在游戏里不显示。** 要挂到外层的 `SortingGroup` 下，每帧把位置、旋转、缩放对齐到贴图节点。
- 父级可能带镜像缩放。对齐后比较两边 `TransformVector(right)` 的方向，反了就翻过来。
- Motions 的小人画在 `Front` 层、序号 999，其父级没有分组时会盖住大多数东西。
- 各地图的排序不同。放全屏层之前，先读场上单位的 `sortingLayerID` 和 `sortingOrder`，再决定自己的序号。
- 全屏层：放在相机前固定距离，按视角算出大小，再放大约 3%，防止震屏露边。

### 8.3 地图和异想体

- 地面可能是 `SpriteRenderer`，也可能是贴图的 `MeshRenderer`，还可能分步加载。两种都找，取平放且面积最大的；找不到就隔 1.5 秒再试；最后自己铺一层。
- 异想体的状态挂在部位上，要在本体和 `PartList` 里取最大值。

### 8.4 从 PV 搬过来

- **先读原镜头脚本**（`shots/`），连随机种子、切法和时间轴一起搬，不要凭印象重做。
- 离线算得出的（碎片形状、文字块位置）在 Python 里算好导出，游戏里只移动顶点。
- 撕纸像不像，关键在碎片形状不规则、裂纹先爬满再炸开、边缘露出白色纸芯。

---

## 9. 语音

Lethe 的 `custom_sounds/` 有自己的声音系统。我们需要跟着战斗状态触发，所以由插件直接放 WAV：

```csharp
var ch = Motions.FMODAudioUtil.PlaySound(File.ReadAllBytes(wav), 0f, SingletonBehavior<SoundManager>.Instance.Volume_Voice);
```

- 同时只放一句，重要的可以打断。时长从 WAV 头里算：（文件长 − 44）÷ 每秒字节数。
- 官方语音入口（都在主界面起来后再打补丁）：`VoiceGenerator.PlayBasicVoice(人格ID, 语音ID)`、`PlaySmallTalkVoice`、`PlayBattleClearVoice`、`PlayBattleClearEXVoice`。
- ★ Lethe 里打赢**不会**调用 `PlayBattleClearVoice`，要在 `EndStage` 时自己判断。
- 人格页的语音列表：把 `{"dataList": [{"id", "desc", "dlg"}]}` 用 `JsonUtility.FromJson` 转成 `LocalizeTextDataRoot<TextData_PersonalityVoice>`，放进 `TextDataSet._personalityVoiceText._voiceDictionary`。

---

## 10. 调试与发布

### 10.1 日志 `BepInEx/LogOutput.log`

| 想知道 | 搜 |
|---|---|
| 数据、文案有没有读到 | `loading file from`、`Loaded custom locale for`、`ERROR PARSING` |
| Lua 有没有加载 | `Loaded Modular Lua Script`、`Failed to load` |
| Lua 调用了什么 | `Lua -> Modular:`（默认就开；量很大，正式录制时可在 Modular 配置里关掉 `EnableLogging`） |
| 指令写错名字 | `Invalid Consequence`、`Invalid Getter` |
| 状态名没登记 | `Invalid status` |
| 动作有没有读到 | `[SpriteMotion] Loaded`、`[Appearance]` |

自己的日志写清楚：第几回合、第几枚共几枚、场上每个敌人带什么特效。要能分清「没触发」和「触发了但看不见」。

### 10.2 分步做

1. 用官方外观搭数据骨架，确认能编队、能出招。
2. 加 Lua，确认资源和换技能。
3. 换成 Motions 外观，确认全程不露底座。
4. 最后加插件和语音。

### 10.3 出版本前

- [ ] JSON 能解析，ID 互相对得上，换上来的技能都在 `attributeList`
- [ ] 数值、Lua、三份文案一致
- [ ] 每枚硬币打死人都能正常收尾
- [ ] 1 名、2 名、3 名以上敌人和异想体各打一次
- [ ] 换两张不同类型的地图
- [ ] 打赢、打输、中途退出后，再开下一场没有残留
- [ ] 日志里没有自己的报错
- [ ] 旧版本已备份，覆盖后校验过文件

### 10.4 联机须知

Lethe 会把 `custom_limbus_data` 的内容上传到配置里的服务器（`ServerRoot`），不要在数据里写不想公开的东西。日志、`lethe-auth.json` 和登录令牌不要随 mod 一起发布。
