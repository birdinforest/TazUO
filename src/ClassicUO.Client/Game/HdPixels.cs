using System;
using Microsoft.Xna.Framework;

namespace ClassicUO.Game;

internal static class HdPixels
{
    // Straight RGBA to the atlas format. Retain FNA's exact rounding at edges.
    internal static uint Premultiply(Color color) => color.A switch
    {
        0 => 0,
        255 => color.PackedValue,
        _ => Color.FromNonPremultiplied(color.R, color.G, color.B, color.A).PackedValue
    };

    internal static uint[] PackFrame(ReadOnlySpan<Color> pixels, int width, int height)
    {
        int stride = width + 2;
        var packed = new uint[stride * (height + 2)];
        for (int y = 0; y < height; y++)
        {
            var source = pixels.Slice(y * width, width);
            var row = packed.AsSpan((y + 1) * stride, stride);
            for (int x = 0; x < width; x++)
                row[x + 1] = Premultiply(source[x]);

            // Duplicate the outer texels for linear filtering, including corners.
            row[0] = row[1];
            row[^1] = row[^2];
        }
        Array.Copy(packed, stride, packed, 0, stride);
        Array.Copy(packed, height * stride, packed, (height + 1) * stride, stride);
        return packed;
    }
}
