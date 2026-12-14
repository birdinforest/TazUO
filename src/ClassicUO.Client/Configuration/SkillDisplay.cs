// SPDX-License-Identifier: BSD-2-Clause

using System;
using System.Collections.Generic;

namespace ClassicUO.Configuration;

// Read-only presentation aliases. FE reuses classic skill IDs for different
// skills, so always translate the actual MUL / server spelling, never the ID.
internal static class SkillDisplay
{
    private static readonly Dictionary<string, string> Chinese = new(StringComparer.OrdinalIgnoreCase)
    {
        ["Alchemy"] = "炼金术",
        ["Anatomy"] = "解剖学",
        ["Druidism"] = "德鲁伊术",
        ["Mercantile"] = "经商",
        ["Arms Lore"] = "武器学",
        ["Parrying"] = "格挡",
        ["Begging"] = "乞讨",
        ["Blacksmithing"] = "锻造",
        ["Blacksmithy"] = "锻造",
        ["Bowcrafting"] = "制弓",
        ["Peacemaking"] = "安抚",
        ["Camping"] = "露营",
        ["Carpentry"] = "木工",
        ["Cartography"] = "制图",
        ["Cooking"] = "烹饪",
        ["Searching"] = "搜寻",
        ["Discordance"] = "失调",
        ["Psychology"] = "心理学",
        ["Healing"] = "治疗",
        ["Seafaring"] = "航海",
        ["Forensics"] = "法医学",
        ["Herding"] = "放牧",
        ["Hiding"] = "隐身",
        ["Provocation"] = "挑衅",
        ["Inscription"] = "抄写",
        ["Lockpicking"] = "开锁",
        ["Magery"] = "魔法",
        ["Magic Resistance"] = "魔法抗性",
        ["Tactics"] = "战术",
        ["Snooping"] = "窥探",
        ["Musicianship"] = "音乐",
        ["Poisoning"] = "施毒",
        ["Marksmanship"] = "射术",
        ["Spiritualism"] = "通灵术",
        ["Stealing"] = "偷窃",
        ["Tailoring"] = "裁缝",
        ["Taming"] = "驯兽",
        ["Tasting"] = "品尝鉴定",
        ["Tinkering"] = "机械工艺",
        ["Tracking"] = "追踪",
        ["Veterinary"] = "兽医",
        ["Swordsmanship"] = "剑术",
        ["Swordmanship"] = "剑术", // Mastery book spelling
        ["Bludgeoning"] = "钝器术",
        ["Fencing"] = "刺剑术",
        ["Fist Fighting"] = "拳术",
        ["Lumberjacking"] = "伐木",
        ["Mining"] = "采矿",
        ["Meditation"] = "冥想",
        ["Stealth"] = "潜行",
        ["Remove Trap"] = "解除陷阱",
        ["Necromancy"] = "死灵术",
        ["Focus"] = "专注",
        ["Knightship"] = "骑士道",
        ["Bushido"] = "武士道",
        ["Ninjitsu"] = "忍术",
        ["Elementalism"] = "元素术",
        ["Mysticism"] = "神秘术",
        ["Imbuing"] = "灌魔",
        ["Throwing"] = "投掷",
        ["Animal Lore"] = "动物学",
        ["Item Identification"] = "物品鉴定",
        ["Item ID"] = "物品鉴定",
        ["Parry"] = "格挡",
        ["Bowcraft/Fletching"] = "制弓制箭",
        ["Bowcraft"] = "制弓",
        ["Detect Hidden"] = "侦测隐藏",
        ["Enticement"] = "诱惑",
        ["Evaluating Intelligence"] = "智力评估",
        ["Evaluate Intelligence"] = "智力评估",
        ["Eval Int"] = "智力评估",
        ["Fishing"] = "钓鱼",
        ["Forensic Evaluation"] = "法医学",
        ["Inscribing"] = "抄写",
        ["Resisting Spells"] = "魔法抗性",
        ["Archery"] = "射术",
        ["Spirit Speak"] = "通灵术",
        ["Animal Taming"] = "驯兽",
        ["Taste Identification"] = "品尝鉴定",
        ["Taste ID"] = "品尝鉴定",
        ["Mace Fighting"] = "钝器术",
        ["Macefighting"] = "钝器术",
        ["Wrestling"] = "摔跤",
        ["Remove Traps"] = "解除陷阱",
        ["Chivalry"] = "骑士道",
        ["Spellweaving"] = "织法术"
    };

    internal static string Name(string original) =>
        TazLang.IsSimplifiedChinese ? ChineseName(original) : original;

    internal static string ChineseName(string original) =>
        original != null && Chinese.TryGetValue(original, out string translated) ? translated : original;

    internal static string GroupName(string original) =>
        TazLang.IsSimplifiedChinese ? ChineseGroupName(original) : original;

    // Group names also come from a player's editable profile. Match only exact defaults.
    internal static string ChineseGroupName(string original) => original switch
    {
        "Miscellaneous" => "其他",
        "Combat" => "战斗",
        "Trade Skills" => "生产技能",
        "Magic" => "魔法",
        "Wilderness" => "野外生存",
        "Thieving" => "盗贼",
        "Bard" => "吟游诗人",
        // The FE skillgrp.mul importer includes the next record’s first byte in this full-width name.
        "Not in skill cap!" or "Not in skill cap!\u0006" => "不计入技能上限",
        "New Group" => "新分组",
        "No Name" => "未命名",
        _ => original
    };
}
