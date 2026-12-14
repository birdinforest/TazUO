// SPDX-License-Identifier: BSD-2-Clause
using System;
using System.Linq;
using ClassicUO.Assets;
using ClassicUO.Configuration;
using ClassicUO.Game.Data;
using ClassicUO.Utility;
using Xunit;

namespace ClassicUO.UnitTests.Configuration;

public class SkillSpellLanguageTests
{
    [Fact]
    public void AllBooksHaveSearchableChineseNamesWithoutChangingCastData()
    {
        var spells = SpellDefinition.GetAllSpells().Concat(SpellsDruid.GetAllSpells.Values)
            .Concat(SpellsCleric.GetAllSpells.Values).ToArray();
        Assert.Equal(214, spells.Length);
        foreach (var spell in spells)
        {
            var original = (spell.Name, spell.ID, spell.PowerWords);
            string zh = SpellDisplayNames.Chinese(spell.Name);
            Assert.False(string.IsNullOrWhiteSpace(zh), spell.Name);
            Assert.Same(spell, SpellUi.Find(zh, spells, true));
            Assert.Same(spell, SpellUi.Find(spell.Name, spells, true));
            Assert.Equal(original, (spell.Name, spell.ID, spell.PowerWords));
        }
        var heal = SpellUi.Find(" 治疗术 ", spells.Reverse(), true);
        Assert.Equal(("Heal", 4, "In Mani"), (heal.Name, heal.ID, heal.PowerWords));
        Assert.Same(heal, SpellUi.Find("hEaL", spells.Reverse(), true));
        Assert.Same(heal, SpellUi.Find("治療術", spells, false, s => s.ID == 4 ? "治療術" : null));
        Assert.Equal(18, SpellUi.Find("火球", spells, true).ID);
        Assert.Null(SpellUi.Find("火球", spells, false));
        Assert.Null(SpellUi.Find("无匹配项", spells, true));
        Assert.Null(SpellUi.Find(" ", spells, true));
        Assert.Null(SpellDisplayNames.Chinese("Unknown shard spell"));
    }

    [Fact]
    public void SkillAliasesLeaveCustomGroupsAndUnknownNamesAlone()
    {
        Assert.Equal("魔法", SkillDisplay.ChineseName("Magery"));
        Assert.Equal("元素术", SkillDisplay.ChineseName("Elementalism"));
        for (int i = 1; i <= 45; i++)
        {
            string group = SpellsMastery.GetMasteryGroupByID(i);
            if (group != "Passive")
                Assert.NotEqual(group, SkillDisplay.ChineseName(group));
        }
        Assert.Equal("战斗", SkillDisplay.ChineseGroupName("Combat"));
        Assert.Equal("不计入技能上限", SkillDisplay.ChineseGroupName("Not in skill cap!\u0006"));
        Assert.Equal("Combat II", SkillDisplay.ChineseGroupName("Combat II"));
        Assert.Equal("My custom skill", SkillDisplay.ChineseName("My custom skill"));
        string path = Environment.GetEnvironmentVariable("GUMP_DATA");
        if (string.IsNullOrEmpty(path))
            return;
        using var files = new UOFileManager(ClientVersion.CV_7000, path);
        files.Skills.Load();
        Assert.NotEmpty(files.Skills.Skills);
        foreach (var skill in files.Skills.Skills)
            Assert.NotEqual(skill.Name, SkillDisplay.ChineseName(skill.Name));
    }

    [Fact]
    public void ReagentsAndClientLabelsAreCovered()
    {
        foreach (var material in Enum.GetValues<Reagents>().Where(r => r != Reagents.None))
            Assert.Contains(SpellUi.Material(material), c => c >= '一' && c <= '鿿');
        if (TazLang.DefaultLanguage != TazLang.SimplifiedChinese)
            return;
        var zh = LangIniSerializer.ReadEmbedded("ClassicUO.Configuration.language.ZH.ini");
        var en = LangIniSerializer.ReadEmbedded();
        foreach (var key in en.Keys.Where(k => k.StartsWith("spellbar_") || k.StartsWith("spellschool_") ||
            k.StartsWith("skill_") || k is "index" or "reagents" or "show_caps" or "show_real" or "reset_groups"))
            Assert.NotEqual(en[key], zh[key]);
        Assert.Equal("维持消耗 1\n法力消耗 2\n技能要求 3", string.Format(zh["upkeep0_mana1_min_skill2"], 1, 2, 3));
        Assert.Contains(2102u, GumpCaptions.Entries.Keys);
    }
}
