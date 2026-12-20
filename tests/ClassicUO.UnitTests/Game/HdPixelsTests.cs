using System;
using ClassicUO.Game;
using Microsoft.Xna.Framework;
using Xunit;

namespace ClassicUO.UnitTests.Game;

public class HdPixelsTests
{
    [Theory]
    [InlineData(1, 1)]
    [InlineData(1, 256)]
    [InlineData(256, 1)]
    [InlineData(39, 71)]
    public void PackedFrameMatchesOriginalPremultiplicationAndGutter(int width, int height)
    {
        var pixels = new Color[width * height];
        for (int i = 0; i < pixels.Length; i++)
            pixels[i] = new Color((i * 31) & 255, 255, 123, i & 255);
        uint[] result = HdPixels.PackFrame(pixels, width, height);
        Assert.Equal((width + 2) * (height + 2), result.Length);
        for (int y = -1; y <= height; y++)
        for (int x = -1; x <= width; x++)
        {
            var c = pixels[Math.Clamp(y, 0, height - 1) * width + Math.Clamp(x, 0, width - 1)];
            var expected = Color.FromNonPremultiplied(c.R, c.G, c.B, c.A);
            Assert.Equal(expected.PackedValue, result[(y + 1) * (width + 2) + x + 1]);
        }
    }
}
