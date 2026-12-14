// SPDX-License-Identifier: BSD-2-Clause

using System;
using System.Collections.Generic;
using System.Globalization;
using System.Net;
using System.Text;
using System.Text.RegularExpressions;
using ClassicUO.Assets;
using ClassicUO.Renderer;
using FontStashSharp;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace ClassicUO.Game.UI.Controls;

// Shared text layout for classic controls and styled server panels.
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

    private readonly SpriteFontBase _font;
    internal (SpriteFontBase Font, float Scale, float Center) PreviewMetrics => (_font, _scale, _center);
    private readonly Color _color;
    private readonly float _scale, _center;
    private readonly int _lineHeight;
    private readonly bool _smooth, _shadow;
    private readonly int _width;
    private readonly TEXT_ALIGN_TYPE _align;
    private readonly List<float> _advances = new();
    internal int Width { get; private set; }
    internal List<string> Lines { get; } = new();
    internal int Height => Lines.Count * _lineHeight;

    internal FeGumpText(string role, string text, Color color, int width, Func<float, SpriteFontBase> font,
        int baseSize = 15, bool smooth = true, TEXT_ALIGN_TYPE align = TEXT_ALIGN_TYPE.TS_LEFT,
        bool shadow = false, int maxHeight = int.MaxValue)
    {
        _color = color;
        var (size, height) = role switch
        {
            "title" => (20, 30),
            "name" => (16, 24),
            "note" => (14, 21),
            "button" => (15, 24),
            "menu" => (14, 20),
            "plain" => (15, 20),
            _ => (15, 23)
        };
        _width = width;
        _align = align;
        _smooth = smooth;
        // A black shadow on already dark type fills in thin strokes on parchment.
        _shadow = shadow && (color.R > 96 || color.G > 96 || color.B > 96);
        size += baseSize - 15;
        _lineHeight = Math.Max(size + 1, Math.Min(maxHeight, height + baseSize - 15));

        // Calibrate the em from a CJK cell or the cap height for Latin-only fonts.
        var probe = font(48).GetGlyphs("国H", Vector2.Zero);
        bool latin = probe[0].Bounds.Width == 0;
        int cell = latin ? probe[1].Bounds.Height : probe[0].XAdvance;
        float target = latin ? size * .72f : size;
        float pixels = MathF.Round((smooth ? 96f : 48f) * target / Math.Max(1, cell));
        _font = font(Math.Clamp(pixels, 1, 128));
        var reference = _font.GetGlyphs(latin ? "H" : "国", Vector2.Zero)[0];
        _scale = target / Math.Max(1, latin ? reference.Bounds.Height : reference.XAdvance);
        _center = (reference.Bounds.Y + reference.Bounds.Height / 2f) * _scale;
        foreach (string paragraph in text.Split('\n'))
            Wrap(paragraph, Math.Max(1, width));
        foreach (string line in Lines)
        {
            int advance = 0;
            foreach (var glyph in _font.GetGlyphs(line, Vector2.Zero))
                advance += glyph.XAdvance;
            _advances.Add(advance * _scale);
            Width = Math.Max(Width, (int)MathF.Ceiling(advance * _scale));
        }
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

    internal void Draw(UltimaBatcher2D batcher, int x, int y, int height, double scale, float alpha, bool scroll, int scrollY = 0)
    {
        float zoom = (float)scale;
        float top = y - scrollY + (scroll ? 0 : Math.Max(0, (height - Height * zoom) / 2));
        var previous = batcher.CurrentSampler;
        batcher.SetSampler(_smooth ? SamplerState.LinearClamp : SamplerState.PointClamp);
        try
        {
            float step = _lineHeight * zoom;
            int first = scroll && step > 0 ? Math.Max(0, (int)(scrollY / step) - 1) : 0;
            top += first * step;
            for (int i = first; i < Lines.Count && top < y + height; i++)
            {
                string line = Lines[i];
                float spare = (_width - _advances[i]) * zoom;
                float dx = _align switch
                {
                    TEXT_ALIGN_TYPE.TS_CENTER => spare / 2,
                    TEXT_ALIGN_TYPE.TS_RIGHT => spare,
                    _ => 0
                };
                float origin = top + (_lineHeight / 2f - _center) * zoom;
                var pos = new Vector2(x + MathF.Round(dx), MathF.Round(origin));
                if (_shadow)
                    _font.DrawText(batcher, line, pos + new Vector2(zoom), Color.Black * alpha, scale: new Vector2(_scale * zoom));
                _font.DrawText(batcher, line, pos,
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
