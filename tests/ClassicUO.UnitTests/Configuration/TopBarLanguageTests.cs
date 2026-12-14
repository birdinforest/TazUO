// SPDX-License-Identifier: BSD-2-Clause

using System;
using System.Linq;
using ClassicUO.Configuration;
using Xunit;

namespace ClassicUO.UnitTests.Configuration;

public sealed class TopBarLanguageTests
{
    [Fact]
    public void ToolbarAndLanguageSettingsHaveCompleteEmbeddedCatalogs()
    {
        string[] keys =
        [
            "topbargump_character", "inventory", "journal", "chat", "world_map", "uostore",
            "topbargump_assistant", "topbargump_legionscript", "topbargump_more",
            "topbargump_questjournal", "topbargump_openoriginaljournal",
            "debug", "help", "net_stats", "healthbarcollector_title", "mog_kw_options",
            "mog_language", "mog_language_help", "mog_language_server", "uilangentry",
            "uilang_simplified_chinese"
        ];
        var english = LangIniSerializer.ReadEmbedded();
        Assert.All(keys, key => Assert.False(string.IsNullOrWhiteSpace(english[key])));
        Assert.Equal("Character", english["topbargump_character"]);

        if (TazLang.DefaultLanguage != TazLang.SimplifiedChinese)
            return;

        var chinese = LangIniSerializer.ReadEmbedded("ClassicUO.Configuration.language.ZH.ini");
        var menuKeys = english.Keys.Where(key => key.StartsWith("topbargump_", StringComparison.Ordinal));
        foreach (string key in keys.Union(menuKeys))
        {
            Assert.False(string.IsNullOrWhiteSpace(chinese[key]));
            Assert.NotEqual(english[key], chinese[key]);
        }
        Assert.Equal("角色", chinese["topbargump_character"]);
        Assert.Equal("任务日志", chinese["topbargump_questjournal"]);
    }
}
