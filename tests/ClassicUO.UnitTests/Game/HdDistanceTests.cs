// SPDX-License-Identifier: BSD-2-Clause
using ClassicUO.Game;
using ClassicUO.Game.Scenes;
using Xunit;

namespace ClassicUO.UnitTests.Game;

public class HdDistanceTests
{
    [Fact]
    public void NewProfilesUsePerformanceAndExplicitQualityIsPreserved()
    {
        var profile = new ClassicUO.Configuration.Profile();
        Assert.Equal((int)HdDistanceQuality.Performance, profile.WorldHdQuality);
        profile.WorldHdQuality = (int)HdDistanceQuality.Ultra;
        Assert.Equal(0, profile.WorldHdQuality);
        profile.WorldHdQuality = (int)HdDistanceQuality.Native;
        Assert.Equal(3, profile.WorldHdQuality);
        Assert.False(HdDistance.HalfStatics(HdDistanceQuality.Native));
        Assert.True(HdDistance.HalfStatics(HdDistanceQuality.Performance));
        Assert.True(HdDistance.HalfStatics(HdDistanceQuality.Balanced));
        profile.WorldHdQuality = 42;
        Assert.Equal((int)HdDistanceQuality.Performance, profile.WorldHdQuality);
    }

    [Theory]
    [InlineData(0, 1.8f, true, 4147, 1728)]
    [InlineData(1, 1.8f, true, 3072, 1280)]
    [InlineData(2, 1.8f, true, 2304, 960)]
    [InlineData(2, 1.8f, false, 4147, 1728)]
    [InlineData(1, 1.5f, true, 3072, 1280)]
    [InlineData(2, 1.2f, true, 2764, 1152)]
    [InlineData(2, .5f, true, 2304, 960)]
    [InlineData(3, 1.8f, true, 2304, 960)]
    [InlineData(3, 1.8f, false, 4147, 1728)]
    [InlineData(3, 1.2f, true, 2764, 1152)]
    [InlineData(42, 1.8f, true, 4147, 1728)]
    public void FarSettingsOnlyChangeEligibleDistantWorldTargets(int mode, float zoom, bool eligible, int width, int height)
    {
        var quality = HdDistance.Resolve((HdDistanceQuality)mode, zoom, eligible);
        float raster = HdDistance.RasterScale(quality, zoom, true);
        Assert.Equal(width, GameScene.WorldCropSize(2304, zoom, raster, 1f));
        Assert.Equal(height, GameScene.WorldCropSize(960, zoom, raster, 1f));
        Assert.InRange(2304 * zoom * raster - width, -1f, 1f);
        Assert.InRange(960 * zoom * raster - height, -1f, 1f);
    }
}
