// SPDX-License-Identifier: BSD-2-Clause

using ClassicUO.Game;
using ClassicUO.Renderer;
using Microsoft.Xna.Framework;
using Xunit;

namespace ClassicUO.UnitTests.Game;

public class HdStaticResamplingTests
{
    [Fact]
    public void AlbedoUsesCoverageWithoutBleedingTransparentRgb()
    {
        var clear = new Color(255, 0, 0, 0);
        Color[] input = [clear, Color.Blue, clear, clear, clear, clear, clear, clear];
        var pixels = SkaraHdMaterials.DownsampleStatic(input, 4, 2);
        Assert.Equal(2, pixels.Length);
        Assert.Equal(new Color(0, 0, 255, 64), pixels[0]);
        Assert.Equal(default(Color), pixels[1]);
    }

    [Fact]
    public void SurfaceUsesUnionOfNearAndFarCoverageAndDecodedNormals()
    {
        Color[] near = [Color.White, default, default, default];
        Color[] far = [Color.White, Color.White, default, default];
        Color[] maps = [new(191, 128, 30, 60), new(64, 128, 90, 220), Color.Black, Color.Black];
        var surface = Assert.Single(SkaraHdMaterials.DownsampleStatic(maps, 2, 2, near, far));
        Assert.InRange((int)surface.R, 127, 128);
        Assert.InRange((int)surface.G, 127, 129);
        Assert.Equal(60, (int)surface.B);
        Assert.Equal(140, (int)surface.A);
    }

    [Fact]
    public void HalfGeometryKeepsLogicalCornersAndPhysicalFarOffset()
    {
        const int w = 32, h = 24, stride = w + 2, size = stride * (h + 2);
        var data = new uint[size * 2];
        data[7 * stride + 9] = 0xff000000;
        data[size + 18 * stride + 24] = 0xff000000;
        var ink = SkaraHdMaterials.InkBounds(data, w, h, true, 2);
        Assert.Equal(new Rectangle(6, 4, 20, 16), ink);
        var quad = new StaticQuad(new Rectangle(1, 1, w, h), ink, 2048, 2048, 2);
        Assert.Equal(new Vector4(3, 2, 13, 10), quad.Corners);
        Assert.Equal(h, quad.SourceHeight);
    }
}
