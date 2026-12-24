// SPDX-License-Identifier: BSD-2-Clause
using ClassicUO.Configuration;
using ClassicUO.Game;
using ClassicUO.Game.Managers;
using Xunit;

namespace ClassicUO.UnitTests.Game;

public class SiegeAtmosphereTests
{
    [Fact]
    public void StormOnlyOverridesLateWavesAndFadesOnSettlement()
    {
        Assert.False(SiegeClimate.ForWave(0, 30, false).Visible);
        Assert.False(SiegeClimate.ForWave(1, 30, false).Visible);
        Assert.Equal(.15f, SiegeClimate.ForWave(2, 12, false).Rain);
        Assert.Equal(.65f, SiegeClimate.ForWave(3, 2, false).Cloud);
        Assert.Equal(.15f, SiegeClimate.ForWave(3, 6, false).Rain);
        var peak = SiegeClimate.ForWave(3, 12, false);
        Assert.Equal(.95f, peak.Cloud, 4);
        Assert.Equal(56, peak.Density);
        Assert.Equal(28, peak.ClearAfter(30).Density);
        Assert.False(peak.ClearAfter(60).Visible);
    }

    [Fact]
    public void FlashIsShortAndCanBeRemovedWithoutChangingRain()
    {
        var flash = SiegeClimate.ForWave(3, 4.1, false);
        Assert.Equal(1, flash.Lightning);
        Assert.Equal(0, SiegeClimate.ForWave(3, 4.3, false).Lightning);
        Assert.Equal(flash with { Lightning = 0 }, SiegeClimate.ForWave(3, 4.1, true));
        Assert.Equal(0, flash.ClearAfter(0).Lightning);
    }

    [Fact]
    public void EventMixHonorsFocusWeatherAndIndependentVolumeControls()
    {
        var settings = new GlobalSettingsSave { MusicVolume = 50, SoundVolume = 75 };
        var normal = SiegeAudio.Levels(settings, true, false, false);
        Assert.Equal(.3f, normal.Effects);
        Assert.Equal(.2f, normal.Music);
        Assert.True(SiegeAudio.Levels(settings, true, true, false).Storm < normal.Storm);
        Assert.Equal(0, SiegeAudio.Levels(settings, true, false, true).Storm);
        Assert.Equal((0f, 0f, 0f), SiegeAudio.Levels(settings, false, false, false));
        settings.ReproduceSoundsInBackground = true;
        Assert.Equal(normal, SiegeAudio.Levels(settings, false, false, false));
        settings.EnableRainSound = false;
        Assert.Equal((.3f, .2f, 0f), SiegeAudio.Levels(settings, true, false, false));
        settings.EnableSound = false;
        Assert.Equal((0f, .2f, 0f), SiegeAudio.Levels(settings, true, false, false));
        settings.EnableCombatMusic = false;
        Assert.Equal((0f, 0f, 0f), SiegeAudio.Levels(settings, true, false, false));
        settings.EnableCombatMusic = true;
        settings.EnableMusic = false;
        Assert.Equal((0f, 0f, 0f), SiegeAudio.Levels(settings, true, false, false));
    }
}
