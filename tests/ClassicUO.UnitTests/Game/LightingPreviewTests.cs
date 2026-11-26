using System;
using ClassicUO.Game;
using Microsoft.Xna.Framework;
using Xunit;

namespace ClassicUO.UnitTests.Game;

public class LightingPreviewTests
{
    [Fact]
    public void SplitTreeShadowsJoinAtTheirSharedHeightAndTheTrunkStartsAtTheRoot()
    {
        var direction = new Vector2(-1, -1);
        const float rootY = 200;
        var trunk = LightingPreview.ProjectStaticShadow(new Vector2(110, 120), 20, 80, rootY, direction);
        var crown = LightingPreview.ProjectStaticShadow(new Vector2(70, 62), 100, 64, rootY, direction);
        Assert.Equal(rootY, trunk.Origin.Y);
        Assert.InRange(crown.Origin.Y, trunk.Origin.Y + trunk.Top.Y, trunk.Origin.Y - 1);
    }

    [Theory]
    [InlineData(-52, -52)]
    [InlineData(52, 52)]
    [InlineData(-11, 45)]
    [InlineData(23, -48)]
    public void BuildingFootprintRemainsCoveredAlongTheWholeProjection(int x, int y)
    {
        var delta = new Vector2(x, y);
        Span<SunShadowQuad> quads = stackalloc SunShadowQuad[4];
        LightingPreview.ProjectBuildingColumn(Vector2.Zero, delta, quads);
        for (int step = 0; step <= 16; step++)
        for (int u = -2; u <= 2; u++)
        for (int v = -2; v <= 2; v++)
        {
            var point = delta * (step / 16f) + new Vector2((u - v) * 4, (u + v) * 4);
            bool covered = false;
            foreach (var quad in quads)
                covered |= Contains(quad, point);
            Assert.True(covered, $"Missing coverage at {point} with {delta}");
        }

        static bool Contains(SunShadowQuad q, Vector2 p)
        {
            float area = Cross(q.Right, q.Top);
            if (Math.Abs(area) < .001f) return false;
            float u = Cross(p - q.Origin, q.Top) / area;
            float v = Cross(q.Right, p - q.Origin) / area;
            return u is >= -.001f and <= 1.001f && v is >= -.001f and <= 1.001f;
        }

        static float Cross(Vector2 a, Vector2 b) => a.X * b.Y - a.Y * b.X;
    }

    [Fact]
    public void SunDirectionForMaterialsChangesFromEastToWest()
    {
        var preview = new LightingPreview { OverrideTime = true, Minute = 375 };
        preview.Update(1, null);
        Assert.True(preview.SunDirection.X > 0 && preview.SunDirection.Z > 0);
        preview.Minute = 1200;
        preview.Update(1, null);
        Assert.True(preview.SunDirection.X < 0 && preview.SunDirection.Z > 0);
    }

    [Fact]
    public void SunriseAndSunsetCastOppositeShadowsAndNoonShortensThem()
    {
        var preview = new LightingPreview { OverrideTime = true, Minute = 375 };
        preview.Update(1, null);
        var dawn = preview.GetShadowTop(48);
        Assert.True(dawn.X < 0 && dawn.Y < 0);

        preview.Minute = 1200;
        preview.Update(1, null);
        var dusk = preview.GetShadowTop(48);
        Assert.True(dusk.X > 0 && dusk.Y > 0);

        preview.Minute = 720;
        preview.Update(1, null);
        Assert.True(preview.GetShadowTop(48).Length() < dawn.Length());
    }

    [Fact]
    public void WeatherSoftensDirectLightAndMidnightRemainsCool()
    {
        var preview = new LightingPreview { OverrideTime = true };
        preview.Update(1, null);
        float sunnyOpacity = preview.ShadowOpacity;

        preview.Weather = PreviewWeather.Cloudy;
        preview.Update(1, null);
        Assert.InRange(preview.ShadowOpacity, .01f, sunnyOpacity - .01f);

        preview.Minute = 0;
        preview.Update(1, null);
        Assert.Equal(0f, preview.ShadowOpacity);
        Assert.True(preview.LightColor.Z > preview.LightColor.X);
    }

    [Fact]
    public void WarmPresetsKeepTheirColorAndDuskHasAVisibleShadow()
    {
        var preview = new LightingPreview { OverrideTime = true, Minute = 375 };
        preview.Update(1, null);
        var dawn = preview.LightColor;
        float dawnOpacity = preview.ShadowOpacity;
        Assert.True(dawn.X - dawn.Z > .18f);

        preview.Minute = 1200;
        preview.Update(1, null);
        Assert.True(preview.LightColor.X - preview.LightColor.Z > dawn.X - dawn.Z);
        Assert.True(preview.GetMobileShadowDirection().Y > 0);
        Assert.InRange(preview.ShadowOpacity, .12f, .28f);

        preview.Minute = 720;
        preview.Update(1, null);
        Assert.True(preview.LightColor.X - preview.LightColor.Z < .05f);
        Assert.True(preview.ShadowOpacity > dawnOpacity);
    }

    [Fact]
    public void DensityScalesProjectedAndNightContactShadowsWithoutChangingDirection()
    {
        var preview = new LightingPreview { OverrideTime = true, Minute = 375 };
        preview.Update(1, null);
        var direction = preview.GetMobileShadowDirection();
        float opacity = preview.ShadowOpacity;

        preview.ShadowDensity = .5f;
        preview.Update(1, null);
        Assert.Equal(opacity * .5f, preview.ShadowOpacity);
        Assert.Equal(direction, preview.GetMobileShadowDirection());

        preview.Minute = 1320;
        preview.Update(1, null);
        Assert.InRange(preview.MobileShadowOpacity, .02f, .035f);
        preview.ShadowDensity = 0f;
        preview.Update(1, null);
        Assert.Equal(0f, preview.MobileShadowOpacity);
        Assert.Equal(0f, preview.ShadowOpacity);
    }

    [Theory]
    [InlineData(375)]
    [InlineData(1200)]
    public void MountedShadowStaysOnTheDownLightSideEvenWhenWingsExtendBelowTheAnchor(int minute)
    {
        var preview = new LightingPreview { OverrideTime = true, Minute = minute };
        preview.Update(1, null);
        Vector2 direction = preview.GetMobileShadowDirection();
        var anchor = new Vector2(200, 180);
        var mount = LightingPreview.ProjectMountedShadow(anchor, new Vector2(100, 136), 240, 90, direction);
        var rider = LightingPreview.ProjectMountedShadow(anchor, new Vector2(190, 114), 32, 44, direction);

        foreach (var shadow in new[] { mount, rider })
        {
            Vector2 near = shadow.Bottom - anchor;
            Assert.InRange(Math.Abs(Vector2.Dot(shadow.Right, direction)), 0f, .001f);
            Assert.True(Vector2.Dot(near, direction) >= -.001f);
            Assert.True(Vector2.Dot(near + shadow.Right, direction) >= -.001f);
            Assert.True(Vector2.Dot(shadow.Top, direction) > 0);
        }
    }

    [Theory]
    [InlineData(329)]
    [InlineData(421)]
    [InlineData(1169)]
    [InlineData(1231)]
    public void WarmColorIsAbsentOutsideTheConfiguredDawnAndDuskWindows(int minute)
    {
        var preview = new LightingPreview { OverrideTime = true, Minute = minute };
        preview.Update(1, null);

        if (minute < LightingPreview.DawnStartMinute || minute > LightingPreview.DuskEndMinute)
            Assert.True(preview.LightColor.Z > preview.LightColor.X);
        else
            Assert.InRange(Math.Abs(preview.LightColor.X - preview.LightColor.Z), 0f, .08f);
    }

    [Fact]
    public void DawnAndDuskWarmthPeaksInsideTheirConfiguredWindows()
    {
        var preview = new LightingPreview { OverrideTime = true, Minute = 375 };
        preview.Update(1, null);
        Assert.True(preview.LightColor.X - preview.LightColor.Z > .18f);

        preview.Minute = 1200;
        preview.Update(1, null);
        Assert.True(preview.LightColor.X - preview.LightColor.Z > .3f);
    }
}
