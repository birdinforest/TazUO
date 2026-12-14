// SPDX-License-Identifier: BSD-2-Clause

using System;
using System.Collections.Generic;
using System.Globalization;
using System.Net;
using System.Text;
using System.Text.RegularExpressions;
using ClassicUO.Assets;
using ClassicUO.Game.UI.MyraWindows;
using ClassicUO.Renderer;
using FontStashSharp;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace ClassicUO.Game.UI.Controls;

// Only the two Stillheart panels opt in. Keep links and other UO HTML on the classic path.
internal sealed partial class FeGumpText
{
    [GeneratedRegex(@"^<FEUI role=(title|name|body|note|button)><BASEFONT COLOR=#([0-9a-fA-F]{6})>((?:[^<]|<br>)*)</BASEFONT>\z", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant)]
    private static partial Regex PanelLine();

    internal static bool Parse(string source, out string role, out string text, out Color color)
    {
        var match = PanelLine().Match(source);
        role = match.Groups[1].Value;
        text = WebUtility.HtmlDecode(match.Groups[3].Value.Replace("<br>", "\n", StringComparison.OrdinalIgnoreCase)).Replace("\r", "");
        if (!int.TryParse(match.Groups[2].Value, NumberStyles.HexNumber, CultureInfo.InvariantCulture, out int rgb))
        {
            color = default;
            return false;
        }

        color = new Color(rgb >> 16, (rgb >> 8) & 255, rgb & 255);
        foreach (var rune in text.EnumerateRunes())
            if (rune == Rune.ReplacementChar)
                return false;
        return true;
    }

    internal static FeGumpText Create(string source, int width)
    {
        if (!Parse(source, out var role, out var text, out var color) ||
            QuestJournalWindow.ChineseFontName is not { } family)
            return null;

        return new FeGumpText(role, text, color, width, size => TrueTypeLoader.Instance.GetFont(family, size));
    }

    private readonly SpriteFontBase _font;
    private readonly Color _color;
    private readonly float _scale, _center;
    private readonly int _lineHeight;
    internal List<string> Lines { get; } = new();
    internal int Height => Lines.Count * _lineHeight;

    internal FeGumpText(string role, string text, Color color, int width, Func<float, SpriteFontBase> font)
    {
        _color = color;
        var (size, height) = role switch
        {
            "title" => (20, 30),
            "name" => (16, 24),
            "note" => (14, 21),
            "button" => (15, 24),
            _ => (15, 23)
        };
        _lineHeight = height;

        // FontStash uses font metrics, not em size. Calibrate against a full-width cell
        // and rasterize at twice logical resolution for a filtered downsample.
        int cell = font(48).GetGlyphs("国", Vector2.Zero)[0].XAdvance;
        _font = font(Math.Clamp(MathF.Round(96f * size / Math.Max(1, cell)), 1, 128));
        var reference = _font.GetGlyphs("国", Vector2.Zero)[0];
        _scale = (float)size / Math.Max(1, reference.XAdvance);
        _center = (reference.Bounds.Y + reference.Bounds.Height / 2f) * _scale;
        foreach (string paragraph in text.Split('\n'))
            Wrap(paragraph, Math.Max(1, width));
    }

    // Keep Latin words, clocks, signed values and common time units together.
    [GeneratedRegex(@"(?:[（《【“「]*)(?:[+\-]?\d+(?:[:.–-]\d+)*(?:[ ]?(?:小时|分钟|[秒天次击格耐血魔点敌%]|hours?\b|days?\b|s\b))?|[a-zA-Z]+(?:['’-][a-zA-Z]+)*|[\uD800-\uDBFF][\uDC00-\uDFFF]|.)(?:[，。！？、；：）】》”」,.!?;:%]*)")]
    private static partial Regex Token();

    private void Wrap(string paragraph, int width)
    {
        var glyphs = _font.GetGlyphs(paragraph, Vector2.Zero);
        int i = 0, start = 0, advance = 0;
        foreach (var part in Token().EnumerateMatches(paragraph))
        {
            int first = i, length = 0;
            foreach (var _ in paragraph.AsSpan(part.Index, part.Length).EnumerateRunes())
                length += glyphs[i++].XAdvance;

            if (advance > 0 && (advance + length) * _scale > width)
            {
                Lines.Add(paragraph[start..part.Index].TrimEnd());
                start = part.Index;
                advance = 0;
            }
            if (advance == 0 && paragraph[part.Index] == ' ')
            {
                start++;
                continue;
            }

            // Break exceptionally long words only when even an empty row cannot fit them.
            int index = part.Index;
            for (int j = first; j < i; j++)
            {
                int next = glyphs[j].XAdvance;
                if (advance > 0 && (advance + next) * _scale > width)
                {
                    Lines.Add(paragraph[start..index]);
                    start = index;
                    advance = 0;
                }
                advance += next;
                index += glyphs[j].Codepoint > 0xffff ? 2 : 1;
            }
        }
        Lines.Add(paragraph[start..].TrimEnd());
    }

    internal void Draw(UltimaBatcher2D batcher, int x, int y, int height, double scale, float alpha, bool scroll)
    {
        float zoom = (float)scale;
        float top = y + (scroll ? 0 : Math.Max(0, (height - Height * zoom) / 2));
        var previous = batcher.CurrentSampler;
        batcher.SetSampler(SamplerState.LinearClamp);
        try
        {
            foreach (string line in Lines)
            {
                float origin = top + (_lineHeight / 2f - _center) * zoom;
                _font.DrawText(batcher, line, new Vector2(x, MathF.Round(origin)),
                    _color * alpha, scale: new Vector2(_scale * zoom));
                top += _lineHeight * zoom;
            }
        }
        finally
        {
            batcher.SetSampler(previous);
        }
    }
}
