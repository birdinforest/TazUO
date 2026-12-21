// SPDX-License-Identifier: BSD-2-Clause
using ClassicUO.Game;
using ClassicUO.Game.Scenes;
using Microsoft.Xna.Framework;
using Xunit;

namespace ClassicUO.UnitTests.Game;

public sealed class IncrementalShadowTests
{
    [Theory]
    [InlineData(31.7f, -5.4f)]
    [InlineData(-75f, 40.1f)]
    [InlineData(0, 0)]
    [InlineData(8, 8)]
    [InlineData(-8, -8)]
    public void ColumnTranslatesExactlyAndRefreshesForNewSun(float x, float y)
    {
        var cache = new GameScene.ColumnShape();
        var delta = new Vector2(x, y);
        var expected = new SunShadowQuad[4];
        cache.Get(delta, out bool first);
        Assert.False(first);
        foreach (var ground in new[] { new Vector2(-201.5f, 60), new Vector2(1968, -162.75f) })
        {
            LightingPreview.ProjectBuildingColumn(ground, delta, expected);
            var local = cache.Get(delta, out bool reused);
            Assert.True(reused);
            var corner = ground - new Vector2(0, 22);
            for (int i = 0; i < expected.Length; i++)
                Assert.Equal(expected[i], local[i] with { Origin = corner + local[i].Origin });
        }
        var next = cache.Get(delta + Vector2.One, out bool hit);
        Assert.False(hit);
        Assert.Equal(delta + Vector2.One, next[1].Origin);
    }

    [Fact]
    public void CasterFollowsCameraCropGroundAndSun()
    {
        var cache = new GameScene.CasterShape("oak tree");
        var dir = new Vector2(-1.03f, .16f);
        Check(200, 25, 51, 8, dir, false);
        Check(-11.25f, 25, 51, 8, dir, true);
        Check(-11.25f, 25, 51, 0, dir, false);
        Check(-11.25f, 26, 51, 0, dir, false);
        Check(-11.25f, 26, 49, 0, dir, false);
        Check(-11.25f, 26, 49, 0, -dir, false);
        Check(272.5f, 26, 49, 0, -dir, true);

        void Check(float camera, int width, int height, float lift, Vector2 direction, bool expectedHit)
        {
            var corner = new Vector2(camera, camera - 10);
            float root = corner.Y + height + lift;
            var actual = cache.Project(corner, width, height, root, direction, out bool hit);
            Assert.Equal(expectedHit, hit);
            Assert.Equal(LightingPreview.ProjectStaticShadow(corner, width, height, root, direction), actual);
            Assert.Equal(new Vector2(camera, root) + direction * lift, actual.Origin);
            Assert.Equal(direction * height, actual.Top);
        }
    }

    [Fact]
    public void NameChangeDoesNotReuseTrunkClassification()
    {
        var cache = new GameScene.CasterShape("oak tree");
        Assert.True(cache.IsTrunk("oak tree"));
        Assert.False(cache.IsTrunk("chair"));
        Assert.False(cache.IsTrunk(null));
        Assert.True(cache.IsTrunk("Oak TrUnK"));
    }
}
