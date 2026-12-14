// SPDX-License-Identifier: BSD-2-Clause
using System;
using System.Collections.Generic;
using System.Linq;
using ClassicUO.Game.Data;

namespace ClassicUO.Configuration;

internal static class SpellUi
{
    internal static string Circle(int index) => TazLang.IsSimplifiedChinese
        ? $"第{"一二三四五六七八"[index]}环" : SpellsMagery.CircleNames[index];

    internal static string MasteryGroup(int id)
    {
        string group = SpellsMastery.GetMasteryGroupByID(id);
        if (TazLang.IsSimplifiedChinese && group == "Passive")
            return TazLang.Get("passive");
        return SkillDisplay.Name(group);
    }

    internal static string Materials(SpellDefinition spell) => TazLang.IsSimplifiedChinese
        ? string.Join("\n", spell.Regs.Where(r => r != Reagents.None).Select(Material))
        : spell.CreateReagentListString("\n");

    internal static string Material(Reagents reagent) => reagent switch
    {
        Reagents.BlackPearl => "黑珍珠",
        Reagents.Bloodmoss => "血苔",
        Reagents.Garlic => "大蒜",
        Reagents.Ginseng => "人参",
        Reagents.MandrakeRoot => "曼德拉草根",
        Reagents.Nightshade => "夜影草",
        Reagents.SulfurousAsh => "硫磺灰",
        Reagents.SpidersSilk => "蜘蛛丝",
        Reagents.BatWing => "蝙蝠翼",
        Reagents.GraveDust => "坟墓尘土",
        Reagents.DaemonBlood => "恶魔之血",
        Reagents.NoxCrystal => "毒水晶",
        Reagents.PigIron => "生铁",
        Reagents.Bone => "骨头",
        Reagents.FertileDirt => "沃土",
        Reagents.DragonsBlood => "龙血",
        Reagents.DemonBone => "恶魔之骨",
        Reagents.Blackmoor => "黑沼土",
        Reagents.Bloodspawn => "血卵",
        Reagents.DeadWood => "枯木",
        Reagents.WyrmHeart => "巨龙之心",
        Reagents.Pumice => "浮石",
        Reagents.PetrifiedWood => "硅化木",
        Reagents.SpringWater => "泉水",
        Reagents.FenMoss => "沼泽苔藓",
        Reagents.DestroyingAngel => "毒鹅膏",
        Reagents.None => string.Empty,
        _ => reagent.ToString()
    };

    // Keep shard-specific descriptions and the original invocation intact.
    internal static string Tooltip(SpellDefinition spell, string original)
    {
        if (!TazLang.IsSimplifiedChinese || SpellDisplayNames.Chinese(spell?.Name) is not { } name)
            return original;
        return string.IsNullOrWhiteSpace(original) ? name : $"{name}\n{original}";
    }

    // Limit translated aliases to interactive searches. Scripts still use the original API.
    internal static SpellDefinition Find(string input, IEnumerable<SpellDefinition> spells, bool chinese,
        Func<SpellDefinition, string> localized = null)
    {
        if (string.IsNullOrWhiteSpace(input))
            return null;
        string query = input.Trim();
        SpellDefinition partial = null;
        foreach (var spell in spells)
        {
            bool Match(string name)
            {
                if (name == null)
                    return false;
                if (partial == null && name.Contains(query, StringComparison.OrdinalIgnoreCase))
                    partial = spell;
                return name.Equals(query, StringComparison.OrdinalIgnoreCase);
            }

            if (Match(spell.Name) || (chinese && Match(SpellDisplayNames.Chinese(spell.Name))) ||
                Match(localized?.Invoke(spell)))
                return spell;
        }
        return partial;
    }
}
