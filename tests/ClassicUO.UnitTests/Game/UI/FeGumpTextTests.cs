// SPDX-License-Identifier: BSD-2-Clause

using System;
using System.IO;
using ClassicUO.Assets;
using ClassicUO.Game.UI.Controls;
using FontStashSharp;
using Microsoft.Xna.Framework;
using Xunit;

namespace ClassicUO.UnitTests.Game.UI;

public sealed class FeGumpTextTests
{
    [Fact]
    public void DecodesOnlyTheSupportedPanelMarkup()
    {
        const string html = "<FEUI role=note><BASEFONT COLOR=#302820>冷却 &amp; 体验<br>&lt;24 小时</BASEFONT>";
        Assert.True(FeGumpText.Parse(html, out var role, out var text, out var color));
        Assert.Equal("note", role);
        Assert.Equal("冷却 & 体验\n<24 小时", text);
        Assert.Equal(new Color(48, 40, 32), color);
        Assert.False(FeGumpText.Parse(html[16..], out _, out _, out _));
        Assert.False(FeGumpText.Parse(html.Replace("冷却", "<a href='x'>链接</a>"), out _, out _, out _));
        Assert.False(FeGumpText.Parse(html.Replace("note", "unknown"), out _, out _, out _));
    }

    [Fact]
    public void WrapsMixedTextUsingTheBundledFont()
    {
        using var source = typeof(TrueTypeLoader).Assembly.GetManifestResourceStream("ClassicUO.Assets.fonts.NotoSansCJKsc-Regular.otf");
        string samples = Environment.GetEnvironmentVariable("STILLHEART_LAYOUT_TSV");
        if (!string.IsNullOrEmpty(samples))
            Assert.NotNull(source);
        if (source == null)
            return; // The classic build does not ship the Expedition font.

        using var fonts = new FontSystem();
        using var bytes = new MemoryStream();
        source.CopyTo(bytes);
        fonts.AddFont(bytes.ToArray());
        FeGumpText Layout(string text, int width) => new("note", text, Color.White, width, size => fonts.GetFont(size));

        var panel = Layout("甲乙丙，丁\n戊己庚", 42);
        Assert.Equal(new[] { "甲乙", "丙，丁", "戊己庚" }, panel.Lines);
        Assert.Equal(63, panel.Height);
        Assert.Contains("24 小时", Layout("冷却剩余24 小时", 64).Lines);
        Assert.Contains("24:00", Layout("体验剩余24:00", 64).Lines);
        Assert.Contains("12–18", Layout("额外伤害12–18", 60).Lines);
        Assert.Contains("8耐", Layout("恢复8耐", 42).Lines);
        Assert.Contains("Resonance", Layout("First Resonance", 82).Lines);
        Assert.Equal("ABCDEFG", string.Concat(Layout("ABCDEFG", 12).Lines));

        // Optional integration with the isolated server's StillheartQA/LayoutProbe.
        if (string.IsNullOrEmpty(samples))
            return;
        var rows = File.ReadAllLines(samples);
        Assert.NotEmpty(rows);
        foreach (string row in rows)
        {
            string[] fields = row.Split('\t');
            Assert.Equal(9, fields.Length);
            Assert.True(FeGumpText.Parse(fields[8], out var role, out var text, out var color), row);
            bool scroll = fields[7] == "1";
            int width = int.Parse(fields[5]) - (scroll ? 32 : 0);
            var layout = new FeGumpText(role, text, color, width, size => fonts.GetFont(size));
            Assert.True(FeGumpText.Covers(fonts.GetFont(32), text), row);
            Assert.True(layout.Width <= width, row);
            Assert.True(scroll || layout.Height <= int.Parse(fields[6]), row);
            foreach (var line in layout.Lines)
                Assert.DoesNotMatch("^[，。！？、；：）】》]", line);
        }
    }
}
