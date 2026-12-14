// SPDX-License-Identifier: BSD-2-Clause

using System.Text.Json;
using ClassicUO.Assets;
using ClassicUO.Configuration;
using Xunit;

namespace ClassicUO.UnitTests.Configuration;

public sealed class GumpFontProfileTests
{
    [Fact]
    public void ExistingProfilesAndResetUseTheSameDefaults()
    {
        var profile = JsonSerializer.Deserialize("""{"info_bar_font_size":23}""", ProfileJsonContext.DefaultToUse.Profile);
        AssertDefaults(profile);
        profile.GumpFontMode = "Classic";
        profile.GumpFontSize = 20;
        profile.GumpEnglishFont = "Verdana";
        profile.GumpChineseFont = "SimHei";
        profile.GumpFontAntialias = false;
        profile.GumpFontAutoFit = false;
        profile.ResetGumpFonts();
        AssertDefaults(profile);
        Assert.Equal(23, profile.InfoBarFontSize);
    }

    private static void AssertDefaults(Profile profile)
    {
        Assert.Equal("Auto", profile.GumpFontMode);
        Assert.Equal(EmbeddedFontNames.NOTO_SANS_CJK_SC, profile.GumpChineseFont);
        Assert.Equal(EmbeddedFontNames.ROBOTO, profile.GumpEnglishFont);
        Assert.Equal(15, profile.GumpFontSize);
        Assert.True(profile.GumpFontAntialias);
        Assert.True(profile.GumpFontAutoFit);
    }

    [Fact]
    public void LoadsStoredChoicesAndBoundsInvalidValues()
    {
        var profile = JsonSerializer.Deserialize("""
            {"gump_font_mode":"Custom","gump_chinese_font":"SimHei","gump_english_font":"Arial",
             "gump_font_size":18,"gump_font_antialias":false,"gump_font_auto_fit":false}
            """, ProfileJsonContext.DefaultToUse.Profile);
        Assert.Equal("Custom", profile.GumpFontMode);
        Assert.Equal("SimHei", profile.GumpChineseFont);
        Assert.Equal("Arial", profile.GumpEnglishFont);
        Assert.Equal(18, profile.GumpFontSize);
        Assert.False(profile.GumpFontAntialias);
        Assert.False(profile.GumpFontAutoFit);
        profile.GumpFontSize = 100;
        Assert.Equal(20, profile.GumpFontSize);
        profile.GumpFontSize = -5;
        Assert.Equal(12, profile.GumpFontSize);
        profile.GumpFontMode = null;
        Assert.Equal("Auto", profile.GumpFontMode);
    }
}
