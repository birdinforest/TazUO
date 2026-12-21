// SPDX-License-Identifier: BSD-2-Clause
using System;
using ClassicUO.Renderer;
using Xunit;
using Quad = ClassicUO.Renderer.UltimaBatcher2D.PositionNormalTextureColor4;

namespace ClassicUO.UnitTests.Game;

public class StaticVertexPageTests
{
    [Fact]
    public void ReuseRequiresExactFinalVertexStream()
    {
        var page = new Quad[2];
        var next = new Quad[2];
        Assert.True(UltimaBatcher2D.SameVertices(page, next));
        Assert.False(UltimaBatcher2D.SameVertices(page, next.AsSpan(0, 1)));
        next[1].Page3 = 1;
        Assert.False(UltimaBatcher2D.SameVertices(page, next));
        next[1] = default;
        next[0].PointLight2.W = .1f;
        Assert.False(UltimaBatcher2D.SameVertices(page, next));
        next[0] = default;
        next[1].Position0.X = -22;
        Assert.False(UltimaBatcher2D.SameVertices(page, next));
    }
}
