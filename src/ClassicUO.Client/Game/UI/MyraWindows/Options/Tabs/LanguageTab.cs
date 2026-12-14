// SPDX-License-Identifier: BSD-2-Clause

using System;
using System.Linq;
using ClassicUO.Configuration;
using ClassicUO.Game.UI.MyraWindows.Widgets;

namespace ClassicUO.Game.UI.MyraWindows.Options.Tabs;

internal static class LanguageTab
{
    internal static IOptionSource GetContent(string[] languages, Action<string> onSelect)
    {
        int selected = Array.FindIndex(languages, code =>
            code.Equals(Settings.GlobalSettings.UILanguage, StringComparison.OrdinalIgnoreCase));
        string label = TazLang.Get("uilangentry");
        return OptionsUi.Vertical(
            Option.ComboBox(
                label,
                selected < 0 ? Array.IndexOf(languages, "EN") : selected,
                languages.Select(code => code switch
                {
                    "EN" => "English",
                    TazLang.SimplifiedChinese => TazLang.Get("uilang_simplified_chinese"),
                    _ => code
                }).ToArray(),
                index => onSelect(languages[index]),
                TazLang.Get("uilangtooltip"),
                new SearchMetadata(label, Keywords: ["Language", "语言", "English", "简体中文"])
            ),
            Option.Custom(() => new MyraLabel(TazLang.Get("mog_language_help"), MyraLabel.TextStyle.P)),
            Option.Custom(() => new MyraLabel(TazLang.Get("mog_language_server"), MyraLabel.TextStyle.P))
        );
    }
}
