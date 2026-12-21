// SPDX-License-Identifier: BSD-2-Clause

using System;
using Microsoft.Xna.Framework;

namespace ClassicUO.Game;

internal sealed partial class SkaraHdMaterials
{
    // Box filter albedo in premultiplied space, returning straight values for Pack().
    // Decode octahedral normals before coverage-weighted averaging. A shared
    // surface covers both albedos. Invisible texels retain valid surface data.
    internal static Color[] DownsampleStatic(Color[] input, int width, int height, Color[] near = null, Color[] far = null)
    {
        var output = new Color[width * height / 4];
        int k = 0;
        for (int y = 0; y < height; y += 2)
        for (int x = 0; x < width; x += 2)
        {
            int start = y * width + x;
            int r = 0, g = 0, b = 0, a = 0, w = 0;
            Vector3 n = Vector3.Zero;
            for (int i = 0; i < 4; ++i)
            {
                int j = start + (i & 1) + (i >> 1) * width;
                var c = input[j];
                if (near == null)
                {
                    r += c.R * c.A;
                    g += c.G * c.A;
                    b += c.B * c.A;
                    a += c.A;
                }
                else
                {
                    int weight = far == null ? near[j].A : Math.Max(near[j].A, far[j].A);
                    if (weight == 0) continue;
                    float u = c.R / 127.5f - 1f, v = c.G / 127.5f - 1f;
                    float z = 1f - MathF.Abs(u) - MathF.Abs(v);
                    if (z < 0)
                    {
                        u += MathF.CopySign(-z, -u);
                        v += MathF.CopySign(-z, -v);
                    }
                    var normal = new Vector3(u, v, z);
                    n += normal * (weight / MathF.Sqrt(normal.LengthSquared()));
                    b += c.B * weight;
                    a += c.A * weight;
                    w += weight;
                }
            }
            if (near == null)
            {
                output[k++] = a == 0 ? default : new Color((r + a / 2) / a, (g + a / 2) / a,
                    (b + a / 2) / a, (a + 2) / 4);
            }
            else if (w == 0)
                output[k++] = input[start];
            else
            {
                var oct = EncodeNormal(n.LengthSquared() < .0001f ? Vector3.UnitZ : n);
                output[k++] = new Color(Encode(oct.X), Encode(oct.Y), (byte)((b + w / 2) / w), (byte)((a + w / 2) / w));
            }
        }
        return output;
    }
}
