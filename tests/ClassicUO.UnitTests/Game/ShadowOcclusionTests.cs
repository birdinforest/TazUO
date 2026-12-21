// SPDX-License-Identifier: BSD-2-Clause
using System;
using ClassicUO.Game.Scenes;
using Microsoft.Xna.Framework;
using Xunit;

namespace ClassicUO.UnitTests.Game;

public sealed class ShadowOcclusionTests
{
    [Theory]
    [InlineData(80)]
    [InlineData(-80)]
    public void RejectOnlyStrictlyInteriorShadows(int delta)
    {
        var coverage = new ShadowCoverage[ShadowCoverage.Slots];
        Vector2 corner = new(24, 28);
        Vector2 sweep = new(delta, delta);
        var middle = corner + sweep * .5f;
        var start = middle + new Vector2(-11, 11);
        Assert.False(ShadowCoverage.Contains(coverage, start, Vector2.One, Vector2.One));
        ShadowCoverage.Record(coverage, corner, sweep);
        Assert.True(ShadowCoverage.Contains(coverage, start, new Vector2(4, 0), new Vector2(-2, -3)));
        Assert.False(ShadowCoverage.Contains(coverage, middle, Vector2.One, Vector2.One));
        Assert.False(ShadowCoverage.Contains(coverage, middle + new Vector2(-2, 2), Vector2.One, Vector2.One));
        Assert.False(ShadowCoverage.Contains(coverage, middle + new Vector2(-22, 22), Vector2.One, Vector2.One));
        Assert.False(ShadowCoverage.Contains(coverage, start, new Vector2(22, -22), Vector2.One));
        Assert.False(ShadowCoverage.Contains(coverage, start, Vector2.One, sweep));
        Array.Clear(coverage);
        Assert.False(ShadowCoverage.Contains(coverage, start, Vector2.One, Vector2.One));
    }

    [Fact]
    public void CollidingOpaqueFacesAreCheckedIndependently()
    {
        var coverage = new ShadowCoverage[ShadowCoverage.Slots];
        ShadowCoverage.Record(coverage, Vector2.Zero, new Vector2(40));
        ShadowCoverage.Record(coverage, new Vector2(50), new Vector2(40));
        Assert.True(ShadowCoverage.Contains(coverage, new Vector2(9, 31), Vector2.One, Vector2.One));
        Assert.True(ShadowCoverage.Contains(coverage, new Vector2(59, 81), Vector2.One, Vector2.One));
        Assert.False(ShadowCoverage.Contains(coverage, new Vector2(9, 31), new Vector2(50), Vector2.One));
    }

    [Fact]
    public void NeverJoinTouchingEdgesOrAssumeRotatedRectangles()
    {
        var coverage = new ShadowCoverage[ShadowCoverage.Slots];
        ShadowCoverage.Record(coverage, Vector2.Zero, new Vector2(80, 79));
        Assert.False(ShadowCoverage.Contains(coverage, new Vector2(29, 51), Vector2.One, Vector2.One));
        ShadowCoverage.Record(coverage, Vector2.Zero, new Vector2(80));
        ShadowCoverage.Record(coverage, new Vector2(-22, 22), new Vector2(80));
        Assert.False(ShadowCoverage.Contains(coverage, new Vector2(18, 62), new Vector2(22), new Vector2(80)));
    }
}
