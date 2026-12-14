// SPDX-License-Identifier: BSD-2-Clause
using System;
using System.Globalization;
using System.Net;
using System.Text;
using System.Text.RegularExpressions;
using ClassicUO.Assets;
using ClassicUO.Configuration;
using ClassicUO.Game.UI.MyraWindows;
using FontStashSharp;
using Microsoft.Xna.Framework;

namespace ClassicUO.Game.UI.Controls;

internal sealed partial class FeGumpText
{
    // Refresh lazily. No global references to controls, including closed server pages.
    internal static int Revision { get; private set; }
    internal static void Refresh() => Revision++;

    internal static bool HasCjk(string text)
    {
        foreach (var rune in text.EnumerateRunes())
            if (rune.Value is >= 0x3000 and <= 0x30ff or >= 0x3400 and <= 0x9fff
                or >= 0xf900 and <= 0xfaff or >= 0xff01 and <= 0xff60 or >= 0x20000 and <= 0x323af)
                return true;
        return false;
    }

    internal static bool UseTrueType(string mode, bool cjk, bool styled) => mode switch
    {
        "Classic" => false,
        "Modern" or "Custom" => true,
        _ => cjk || styled // Keep the original FE English typography in Auto.
    };

    internal static bool Covers(SpriteFontBase font, string text)
    {
        if (font == null) return false;
        // FontStash substitutes a blank glyph for unsupported codepoints.
        foreach (var glyph in font.GetGlyphs(text, Vector2.Zero))
            if (glyph.Bounds.Width == 0 && !Rune.IsWhiteSpace(new Rune(glyph.Codepoint)))
                return false;
        return true;
    }

    internal static string ResolveFamily(string text, string preferred)
    {
        if (string.IsNullOrWhiteSpace(text)) return null;
        var loader = TrueTypeLoader.Instance;
        bool Supports(string family) => !string.IsNullOrEmpty(family)
            && Covers(loader.GetFont(family, 32), text);
        if (Supports(preferred)) return preferred;
        if (!HasCjk(text) && Supports(EmbeddedFontNames.ROBOTO)) return EmbeddedFontNames.ROBOTO;
        string fallback = QuestJournalWindow.ChineseFontName;
        return Supports(fallback) ? fallback : null;
    }

    [GeneratedRegex(@"^<basefont\s+color\s*=\s*[""']?#([0-9a-f]{6})[""']?\s*>", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant)]
    private static partial Regex BaseColor();

    [GeneratedRegex(@"<br\s*/?>", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant)]
    private static partial Regex Break();

    // Accept whole-field wrappers only. A link, inline formatting, an unknown or
    // unmatched tag must retain the classic HTML renderer and its hit rectangles.
    internal static bool SimpleHtml(string source, out string text, ref Color color, ref TEXT_ALIGN_TYPE align)
    {
        text = source;
        const StringComparison ignore = StringComparison.OrdinalIgnoreCase;
        for (int depth = 0; depth < 4 && text.StartsWith('<'); depth++)
        {
            if (text.StartsWith("<body>", ignore) && text.EndsWith("</body>", ignore))
                text = text[6..^7];
            else if (text.StartsWith("<center>", ignore) && text.EndsWith("</center>", ignore))
            {
                align = TEXT_ALIGN_TYPE.TS_CENTER;
                text = text[8..^9];
            }
            else if (BaseColor().Match(text) is { Success: true } match && text.EndsWith("</basefont>", ignore))
            {
                int rgb = int.Parse(match.Groups[1].Value, NumberStyles.HexNumber, CultureInfo.InvariantCulture);
                color = new Color(rgb >> 16, (rgb >> 8) & 255, rgb & 255);
                text = text[match.Length..^11];
            }
            else break;
        }
        text = Break().Replace(text, "\n");
        if (text.Contains('<')) return false;
        text = WebUtility.HtmlDecode(text);
        return true;
    }

    internal static FeGumpText Create(string source, int width, int height, Color color,
        bool html, bool scroll, TEXT_ALIGN_TYPE align, string role = "plain", bool shadow = false)
    {
        var profile = ProfileManager.CurrentProfile;
        if (profile == null || profile.GumpFontMode == "Classic" || string.IsNullOrWhiteSpace(source)
            || width <= 0 || height <= 0) return null;

        bool styled = html && source.StartsWith("<FEUI ", StringComparison.Ordinal);
        string text = source;
        if (styled)
        {
            if (!Parse(source, out role, out text, out color)) return null;
        }
        else if (html && !SimpleHtml(source, out text, ref color, ref align)) return null;

        text = text.Replace("\r", "").Replace("\t", "    ");
        bool cjk = HasCjk(text);
        if (!UseTrueType(profile.GumpFontMode, cjk, styled)) return null;
        foreach (var rune in text.EnumerateRunes())
            if (rune == Rune.ReplacementChar) return null;

        string family = profile.GumpFontMode == "Custom"
            ? (cjk ? profile.GumpChineseFont : profile.GumpEnglishFont)
            : (cjk || styled ? EmbeddedFontNames.NOTO_SANS_CJK_SC : EmbeddedFontNames.ROBOTO);
        family = ResolveFamily(text, family);
        if (family == null) return null;

        return Fit(role, text, color, width, height, pixels => TrueTypeLoader.Instance.GetFont(family, pixels),
            profile.GumpFontSize, profile.GumpFontAntialias, align, shadow, profile.GumpFontAutoFit && !scroll);
    }

    internal static FeGumpText Fit(string role, string text, Color color, int width, int height,
        Func<float, SpriteFontBase> font, int baseSize, bool smooth, TEXT_ALIGN_TYPE align, bool shadow, bool fit)
    {
        // Toolbar buttons have a single fixed row even when document auto-fit is off.
        bool menu = role == "menu";
        int size = Math.Clamp(baseSize, 12, 20);
        for (;;)
        {
            var panel = new FeGumpText(role, text, color, width, font, size, smooth, align,
                shadow, fit || menu ? height : int.MaxValue);
            if (menu)
            {
                if (panel.Lines.Count == 1 && panel.Height <= height && panel.Width <= width - 8)
                    return panel;
            }
            else if (!fit || (panel.Height <= height && panel.Width <= width)) return panel;
            if (--size < 11) return null;
        }
    }
}
