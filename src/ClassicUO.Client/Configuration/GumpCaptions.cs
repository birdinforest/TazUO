// SPDX-License-Identifier: BSD-2-Clause
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using ClassicUO.Assets;
using FontStashSharp.Interfaces;
using FontStashSharp.Rasterizers.StbTrueTypeSharp;
using Microsoft.Xna.Framework;

namespace ClassicUO.Configuration;

// All coordinates refer to the original, unscaled Gump. The source artwork stays in the player's MUL.
internal static class GumpCaptions
{
    internal sealed record Caption(string Text, int Width, int Height, Rectangle Box, int Em,
        int Angle, string Style, string Prefix, Rectangle[] Illustrations);

    internal static readonly Dictionary<uint, List<Caption>> Entries = Read();
    private static readonly Lazy<IFontSource> Face = new(LoadFont);

    private static Dictionary<uint, List<Caption>> Read()
    {
        Dictionary<uint, List<Caption>> result = new();
        using var data = typeof(GumpCaptions).Assembly.GetManifestResourceStream("ClassicUO.Configuration.GumpCaptions.tsv");
        if (data == null)
            return result;

        using var reader = new StreamReader(data);
        reader.ReadLine();
        while (reader.ReadLine() is { } line)
        {
            var f = line.Split('\t');
            int Number(int column) => int.Parse(f[column], System.Globalization.CultureInfo.InvariantCulture);
            uint id = (uint)Number(0);
            if (!result.TryGetValue(id, out var labels))
                result.Add(id, labels = new());
            labels.Add(new Caption(f[3], Number(4), Number(5),
                new Rectangle(Number(6), Number(7), Number(8), Number(9)), Number(10), Number(11), f[12], f[13],
                f.Length == 14 ? Array.Empty<Rectangle>() : f[14].Split(';').Select(value =>
                {
                    var a = value.Split(',').Select(int.Parse).ToArray();
                    return new Rectangle(a[0], a[1], a[2] - a[0], a[3] - a[1]);
                }).ToArray()));
        }
        return result;
    }

    private static IFontSource LoadFont()
    {
        using var stream = typeof(GumpsLoader).Assembly.GetManifestResourceStream("ClassicUO.Assets.fonts.NotoSansCJKsc-Regular.otf");
        if (stream == null)
            return null;

        var bytes = new byte[stream.Length];
        stream.ReadExactly(bytes);
        return new StbTrueTypeSharpLoader(new StbTrueTypeSharpSettings { KernelWidth = 1, KernelHeight = 1 }).Load(bytes);
    }

    internal static bool EnabledFor(uint id) => TazLang.IsSimplifiedChinese && Entries.ContainsKey(id);

    internal static bool Apply(uint id, GumpInfo image)
    {
        if (!Entries.TryGetValue(id, out var labels))
            return false;

        var first = labels[0];
        if (image.Width != first.Width || image.Height != first.Height || image.Pixels.Length != image.Width * image.Height)
            return false;

        Span<byte> digest = stackalloc byte[32];
        SHA256.HashData(MemoryMarshal.AsBytes(image.Pixels), digest);
        if (Convert.ToHexString(digest[..8]) != first.Prefix || Face.Value == null)
            return false;

        foreach (var label in labels)
        {
            if (label.Text.Any(c => Face.Value.GetGlyphId(c) is null or 0))
                return false;
        }

        if (first.Style == "Manual")
            return DrawPage(image, first);

        var original = image.Pixels.ToArray();
        foreach (var label in labels)
        {
            Restore(image, original, label);
            Draw(image, label);
        }
        return true;
    }

    // The handbook shares the original transparent canvas with its screenshots and folio.
    // Flow paragraphs around the protected rectangles before touching any pixels.
    private static bool DrawPage(GumpInfo image, Caption page)
    {
        var lines = new List<Caption>();
        var pictures = page.Illustrations;
        for (int em = page.Em; em >= 12; em--)
        {
            lines.Clear();
            int y = 29;
            bool fits = true;
            foreach (string block in page.Text.Split('|'))
            {
                // Contents rows use a common column independent of Latin letter widths.
                int column = block.IndexOf('>');
                if (column >= 0)
                {
                    lines.Add(page with { Text = block[..column], Box = new Rectangle(48, y, 320, em + 2), Em = em });
                    lines.Add(page with { Text = block[(column + 1)..], Box = new Rectangle(402, y, 40, em + 2), Em = em });
                    y += 30;
                    continue;
                }
                bool title = block.StartsWith('#');
                string text = title ? block[1..] : block;
                int size = title ? em + 5 : em;
                if (text.StartsWith("https", StringComparison.Ordinal))
                    size = Math.Min(size, 15);
                int spacing = size + (em >= 16 ? 6 : 4);
                while (text.Length > 0)
                {
                    int left = 48, right = 442, next = int.MaxValue;
                    foreach (var pic in pictures)
                    {
                        if (pic.Top >= y + size + 3 || pic.Bottom + 2 <= y)
                            continue;
                        next = Math.Min(next, pic.Bottom + 3);
                        if (pic.Left - left > right - pic.Right)
                            right = Math.Min(right, pic.Left - 8);
                        else
                            left = Math.Max(left, pic.Right + 8);
                    }
                    if (right - left < 6 * size)
                    {
                        y = next;
                        continue;
                    }
                    if (y + size + 2 > page.Box.Bottom)
                    {
                        fits = false;
                        break;
                    }
                    int count = 0;
                    float width = 0;
                    foreach (char c in text)
                    {
                        width += c < 128 ? (char.IsUpper(c) ? .76f : .59f) : 1;
                        if (width * size > right - left)
                            break;
                        count++;
                    }
                    if (count < text.Length)
                    {
                        int split = count;
                        while (split > 1 && ("，。！？、；：」）”".Contains(text[split]) ||
                            "「（“".Contains(text[split - 1]) ||
                            (char.IsAsciiLetterOrDigit(text[split]) && char.IsAsciiLetterOrDigit(text[split - 1]))))
                            split--;
                        if (split > 1)
                            count = split;
                    }
                    lines.Add(page with { Text = text[..count], Em = size,
                        Box = new Rectangle(left, y, right - left, size + 2) });
                    text = text[count..].TrimStart();
                    y += spacing;
                }
                if (!fits)
                    break;
                y += em >= 16 ? 7 : 3;
            }
            if (!fits)
                continue;

            var source = image.Pixels.ToArray();
            for (int row = page.Box.Top; row < page.Box.Bottom; row++)
                image.Pixels.Slice(row * image.Width + page.Box.Left, page.Box.Width).Clear();
            foreach (var pic in pictures)
                for (int row = pic.Top; row < pic.Bottom; row++)
                {
                    int start = row * image.Width + pic.Left;
                    source.AsSpan(start, pic.Width).CopyTo(image.Pixels.Slice(start, pic.Width));
                }
            foreach (var line in lines)
                Draw(image, line);
            return true;
        }
        return false;
    }

    // Select clean substrate by material, so shadows and highlights of the Latin glyphs
    // are removed together. Sample only from the immutable source, never another caption.
    private static bool IsInk(Color c, string style) => style switch
    {
        "Ivory" => c.R > 20 && c.G > 20 && c.B > 20,
        "Trade" => c.R > 50,
        "Gem" => c.B < c.R + 54 || c.R > 65,
        "Amber" => c.B > 92 || c.R < 113,
        "Jade" => c.G < c.R + 48,
        "Gold" or "Dim" or "Ochre" => c.R > c.B + 12 && c.G > c.B + 7,
        "Navy" => c.R < c.B + 52 || c.R < 140,
        "Note" => c.R < c.B + 53 || c.R < 185,
        "Brown" => c.R < 177,
        "Vellum" => c.R < 171,
        "Map" => c.R < 201,
        "Stone" => c.R < 96 || c.R > 175,
        _ => c.R < 133
    };

    private static void Restore(GumpInfo image, uint[] src, Caption label)
    {
        var b = label.Box;
        int width = image.Width;
        for (int y = b.Top; y < b.Bottom; y++)
        for (int x = b.Left; x < b.Right; x++)
        {
            int p = y * width + x;
            if (label.Style == "Tarot" && (src[p] & 255) > 199)
                continue;
            if (label.Style is "Banner" or "Tarot")
            {
                int sx = label.Style == "Banner" ? 64 + (x + y * 3) % 10 : -1;
                int sy = width == 250 ? 355 + (x + 7 * y) % 4 : 284 + (x + 5 * y) % 3;
                image.Pixels[p] = sx >= 0 ? src[y * width + sx] : src[sy * width + x];
                continue;
            }
            // Keep the sloping wooden edges and the pin above the bounty notice.
            if (label.Style == "Board" &&
                (b.Top == 20 && Math.Abs(y - 38 + (x - 277) / 14) > 11 ||
                 b.Top == 262 && Math.Abs(y - 275 + (x - 305) / 9) > 9))
                continue;
            if (label.Style is "Wanted" or "Poster" or "Board" or "Notice")
            {
                // Sample nearby unlettered paper in both axes. Repeating a single
                // vertical strip creates visible streaks above the portraits.
                int grain = (x * 1973 ^ y * 9277 ^ x * y * 101) & 255;
                int sx = Math.Clamp(x + grain % 23 - 11, b.Left, b.Right - 1);
                if (label.Style is "Wanted" or "Poster")
                {
                    int sy = 42 + grain % 4;
                    var patch = new Color { PackedValue = src[sy * width + sx] };
                    var nearby = new Color { PackedValue = src[(45 - grain % 4) * width + x] };
                    var paper = label.Style == "Wanted" ? new Color(82, 57, 36) : new Color(233, 209, 155);
                    var tone = Color.Lerp(patch, nearby, .5f);
                    image.Pixels[p] = Color.Lerp(paper, tone, label.Style == "Wanted" ? .35f : .48f).PackedValue;
                }
                else
                {
                    int baseRed = b.Top switch { 20 => 37, 58 => 65, 72 => 74, _ => 68 };
                    var paper = b.Top == 262 ? new Color(74, 32, 4) : new Color(baseRed, baseRed * 3 / 5, baseRed / 4);
                    var patch = new Color { PackedValue = src[y * width + sx] };
                    image.Pixels[p] = Color.Lerp(paper, patch, .23f).PackedValue;
                }
                continue;
            }
            if (label.Style is "Blue" or "Red" or "Sea" or "Silver" or "Green")
            {
                image.Pixels[p] = 0;
                continue;
            }

            // Embossed lettering on these narrow bands spans both highlights and shadows.
            // Repeat the clean grain directly above or below each column.
            // A rectangular replacement would cut through the bezel at the corners.
            if (label.Style is "Jade" or "Gem")
            {
                float edge = label.Style == "Jade" ? 17.5f + (x - 33) * .275f : 13.5f + (x - 33) * .065f;
                if (Math.Abs(edge - y) > (label.Style == "Jade" ? 6 : 5.5f))
                    continue;
            }
            if (label.Style == "Status")
            {
                image.Pixels[p] = src[y * width + 94 + x % 40];
                continue;
            }
            if (label.Style == "Scroll")
            {
                // Fade into the original grain before the first and after the last inked column.
                // Rows above and below the old lettering are already clean.
                if (y is < 10 or > 23)
                    continue;
                var current = new Color { PackedValue = src[p] };
                var grain = new Color { PackedValue = src[y * width + 54 + (x + y * 7) % 12] };
                float edge = Math.Min(x - b.Left, b.Right - 1 - x);
                float weight = Math.Min(1, edge / 5f);
                image.Pixels[p] = Color.Lerp(current, grain, weight).PackedValue;
                continue;
            }
            if (label.Style == "Paper")
            {
                // Preserve the edge shading by borrowing the same column from the blank scroll.
                float t = (y - 253) / 39f;
                var above = new Color { PackedValue = src[(248 + (x * 13 + y * 7) % 6) * width + x] };
                var below = new Color { PackedValue = src[(291 + (x * 7 + y * 13) % 5) * width + x] };
                float weight = Math.Clamp(Math.Min(Math.Min((x - b.Left) / 2f, (b.Right - x) / 8f),
                    Math.Min((y - 253) / 2f, (291 - y) / 3f)), 0, 1);
                var current = new Color { PackedValue = src[p] };
                image.Pixels[p] = Color.Lerp(current, Color.Lerp(above, below, t), weight).PackedValue;
                continue;
            }
            if (label.Style == "Note")
            {
                // The posted scrap is slanted. Follow the band between the two lines to avoid its flourishes.
                int localY = y - (image.Height == 410 ? 154 : 0);
                float along = localY - (x - 50) * .14f;
                if (along is > 33 and < 49 or > 58 and < 73)
                {
                    int cleanRow = (image.Height == 410 ? 154 : 0) + 51 + (x + y) % 4;
                    image.Pixels[p] = src[cleanRow * width + x];
                    continue;
                }
            }
            if (label.Style is "Ribbon" or "Rust" or "Teal")
            {
                if (y >= 2 && y < image.Height - 2)
                {
                    int sx = b.X + (x - b.X + 7 * y) % b.Width;
                    var top = new Color { PackedValue = src[width + sx] };
                    var bottom = new Color { PackedValue = src[(image.Height - 2) * width + sx] };
                    image.Pixels[p] = Color.Lerp(top, bottom, (y - 2f) / (image.Height - 4)).PackedValue;
                }
                continue;
            }
            if (label.Style == "Granite")
            {
                image.Pixels[p] = src[y * width + 8 + x % 19];
                continue;
            }
            int sample = label.Style switch
            {
                "Badge" => y < b.Center.Y ? b.Top - 1 : b.Bottom,
                "Brass" => 11,
                "Inset" => 13,
                "Slate" => 2,
                "Marble" => y < 8 ? 1 + y % 3 : 12 + y % 2,
                _ => -1
            };
            if (sample >= 0)
            {
                if (src[sample * width + x] != 0 && (src[p] != 0 || label.Style == "Slate"))
                    image.Pixels[p] = src[sample * width + (label.Style == "Slate" ? 14 : x)];
                continue;
            }

            if (label.Style == "Vellum" && width == 282 && b.Top > 40)
            {
                image.Pixels[p] = src[y * width + 96];
                continue;
            }
            if (label.Style == "Navy" && image.Width == 283 && b.Top == 169)
            {
                image.Pixels[p] = src[(186 + y % 5) * width + x];
                continue;
            }
            if (label.Style == "Navy" && image.Width == 283 && b.Top == 39)
            {
                image.Pixels[p] = src[(33 + (x + y) % 6) * width + x];
                continue;
            }
            if (src[p] != 0 && !IsInk(new Color { PackedValue = src[p] }, label.Style))
                continue;

            for (int d = 1; d <= 18; d++)
            {
                bool Clean(int pos) => src[pos] != 0 && !IsInk(new Color { PackedValue = src[pos] }, label.Style);
                int q = x - d >= b.Left && Clean(p - d) ? p - d :
                    x + d < b.Right && Clean(p + d) ? p + d :
                    y - d >= b.Top && Clean(p - width * d) ? p - width * d :
                    y + d < b.Bottom && Clean(p + width * d) ? p + width * d : -1;
                if (q < 0)
                    continue;
                image.Pixels[p] = src[q];
                break;
            }
        }
    }

    private static Color Ink(string style) => style switch
    {
        "Ivory" or "Slate" or "Gem" or "Amber" or "Jade" or "Badge" or "Trade" => new Color(248, 240, 220),
        "Manual" => new Color(255, 205, 32),
        "Banner" => new Color(9, 5, 26),
        "Board" or "Notice" => new Color(9, 3, 0),
        "Silver" => new Color(229, 225, 215),
        "Gold" => new Color(255, 218, 65),
        "Dim" => new Color(164, 135, 39),
        "Ochre" => new Color(204, 168, 48),
        "Scroll" or "Navy" or "Blue" or "Ribbon" or "Note" => new Color(23, 38, 85),
        "Rust" or "Red" => new Color(100, 30, 12),
        "Teal" or "Green" => new Color(20, 64, 44),
        "Sea" => new Color(71, 106, 155),
        "Brown" => new Color(96, 64, 39),
        _ => new Color(29, 21, 17)
    };

    // Render at 4x then integrate coverage in the native pixel grid. Rotation follows slanted plaques.
    private static void Draw(GumpInfo image, Caption label)
    {
        const int samples = 4;
        var font = Face.Value;
        var b = label.Box;
        float theta = label.Angle * MathF.PI / 180;
        float cos = MathF.Cos(theta), sin = MathF.Sin(theta);
        font.GetGlyphMetrics(font.GetGlyphId('国').Value, 64, out int cell, out _, out _, out _, out _);
        float size = label.Em * samples * 64f / cell;
        int pen = 0, top = int.MaxValue, bottom = int.MinValue;
        var glyphs = new List<(int Id, int X, int Y, int W, int H)>();
        foreach (char c in label.Text)
        {
            int id = font.GetGlyphId(c).Value;
            font.GetGlyphMetrics(id, size, out int advance, out int x, out int y, out int endX, out int endY);
            glyphs.Add((id, pen + x, y, endX - x, endY - y));
            top = Math.Min(top, y);
            bottom = Math.Max(bottom, endY);
            pen += advance;
        }
        int height = bottom - top;
        int left = Math.Min(0, glyphs.Min(g => g.X));
        int stride = Math.Max(pen, glyphs.Max(g => g.X + g.W)) - left;
        var mask = new byte[stride * height];
        foreach (var g in glyphs)
            if (g.W > 0 && g.H > 0)
                font.RasterizeGlyphBitmap(g.Id, size, mask, (g.Y - top) * stride + g.X - left, g.W, g.H, stride);

        float factor = Math.Max(samples, Math.Max((pen * cos + height * Math.Abs(sin)) / b.Width,
            (height * cos + pen * Math.Abs(sin)) / b.Height));
        Color ink = label.Style == "Manual" && label.Text.StartsWith("https", StringComparison.Ordinal)
            ? new Color(253, 133, 62) : Ink(label.Style);
        for (int y = 0; y < b.Height; y++)
        for (int x = 0; x < b.Width; x++)
        {
            int sum = 0;
            for (int j = 0; j < samples; j++)
            for (int i = 0; i < samples; i++)
            {
                float dx = x + (i + .5f) / samples - b.Width / 2f;
                float dy = y + (j + .5f) / samples - b.Height / 2f;
                int u = (int)MathF.Floor((dx * cos + dy * sin) * factor + (label.Style == "Manual" ? b.Width * factor / 2 : stride / 2f));
                int v = (int)MathF.Floor((dy * cos - dx * sin) * factor + height / 2f);
                if ((uint)u < stride && (uint)v < height)
                    sum += mask[v * stride + u];
            }
            if (sum == 0)
                continue;
            float alpha = Math.Min(1, sum * (label.Em < 17 ? 1.45f : 1.18f) / (255 * samples * samples));
            int p = (b.Y + y) * image.Width + b.X + x;
            if (label.Style is "Gem" or "Amber" or "Jade" or "Sea" or "Silver" or "Badge" or "Gold" or "Dim" or "Ochre"
                && x + 1 < b.Width && y + 1 < b.Height)
            {
                int shadow = p + image.Width + 1;
                var background = new Color { PackedValue = image.Pixels[shadow] };
                image.Pixels[shadow] = Color.Lerp(background, new Color(24, 15, 9), alpha * .67f).PackedValue;
            }
            image.Pixels[p] = Color.Lerp(new Color { PackedValue = image.Pixels[p] }, ink, alpha).PackedValue;
        }
    }
}
