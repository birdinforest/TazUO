// SPDX-License-Identifier: BSD-2-Clause
using System.IO;
using ClassicUO.Assets;
using ClassicUO.Game.UI.Controls;
using FontStashSharp;
using Microsoft.Xna.Framework;
using Xunit;

namespace ClassicUO.UnitTests.Game.UI;

public sealed class GumpFontPolicyTests
{
    [Theory]
    [InlineData("Classic", "中文 +50", true, false)]
    [InlineData("Auto", "中文 +50", false, true)]
    [InlineData("Auto", "World Map", false, false)]
    [InlineData("Auto", "Rewards", true, true)]
    [InlineData("Auto", "𠀀", false, true)]
    [InlineData("Custom", "World Map", false, true)]
    [InlineData("Modern", "World Map", false, true)]
    public void ChoosesOneRendererForTheField(string mode, string text, bool styled, bool expected)
        => Assert.Equal(expected, FeGumpText.UseTrueType(mode, FeGumpText.HasCjk(text), styled));

    [Fact]
    public void HandlesHelpGumpWrappersAndEntityEscapes()
    {
        var color = Color.White;
        var align = TEXT_ALIGN_TYPE.TS_LEFT;
        Assert.True(FeGumpText.SimpleHtml("<BODY><BASEFONT Color=#ddbc4b><CENTER>设置 &amp; 帮助<BR/>24 小时</CENTER></BASEFONT></BODY>",
            out string text, ref color, ref align));
        Assert.Equal("设置 & 帮助\n24 小时", text);
        Assert.Equal(new Color(221, 188, 75), color);
        Assert.Equal(TEXT_ALIGN_TYPE.TS_CENTER, align);
    }

    [Theory]
    [InlineData("<a href='local'>链接</a>")]
    [InlineData("<center>未闭合")]
    [InlineData("<basefont color=#abcdef>甲</basefont>乙")]
    [InlineData("<BODY>前缀<B>强调</B></BODY>")]
    public void PreservesClassicMarkup(string html)
    {
        var color = Color.White;
        var align = TEXT_ALIGN_TYPE.TS_LEFT;
        Assert.False(FeGumpText.SimpleHtml(html, out _, ref color, ref align));
    }

    [Fact]
    public void LatinFaceDoesNotClaimChineseCoverage()
    {
        using var source = typeof(TrueTypeLoader).Assembly.GetManifestResourceStream("ClassicUO.Assets.fonts.Roboto-Regular.ttf");
        using var fonts = new FontSystem();
        using var bytes = new MemoryStream();
        source.CopyTo(bytes);
        fonts.AddFont(bytes.ToArray());
        Assert.False(FeGumpText.Covers(fonts.GetFont(32), "角色 +50"));
        Assert.True(FeGumpText.Covers(fonts.GetFont(32), "Role +50\n24:00"));
        var layout = new FeGumpText("menu", "Character", Color.White, 100, s => fonts.GetFont(s), maxHeight: 18);
        Assert.InRange(layout.Width, 40, 100);
        Assert.Equal(18, layout.Height);
        var narrow = FeGumpText.Fit("menu", "Legion Script", Color.Black, 104, 22, s => fonts.GetFont(s),
            20, false, TEXT_ALIGN_TYPE.TS_CENTER, false, false);
        Assert.NotNull(narrow);
        Assert.Equal("Legion Script", Assert.Single(narrow.Lines));
        Assert.InRange(narrow.Width, 40, 96);
    }
}
