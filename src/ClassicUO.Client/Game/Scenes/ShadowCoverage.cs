// SPDX-License-Identifier: BSD-2-Clause
using System;
using Microsoft.Xna.Framework;

namespace ClassicUO.Game.Scenes;

// The current sun sweeps along (1,1). In u=x+y, v=y-x the white building
// sides are rectangles. Keep individual faces, never a union that might
// bridge a raster seam. Replacing a slot can only miss an optimization.
internal readonly record struct ShadowCoverage(float U0, float U1, float V0, float V1)
{
    // Keep a second overlapping opaque face per bucket. A lookup must
    // still fit strictly within one face, even at a shared footprint.
    private const int Buckets = 1024;
    internal const int Slots = 2 * Buckets;
    private static int Slot(float u, float v) => (((int)u >> 8) * 37 + ((int)v >> 6)) & (Buckets - 1);

    internal static void Record(Span<ShadowCoverage> cover, Vector2 position, Vector2 delta)
    {
        if (delta.X != delta.Y || Math.Abs(delta.X) < 4) return;
        float first = position.X + position.Y;
        float last = first + delta.X * 2;
        float v = position.Y - position.X;
        var rect = new ShadowCoverage(Math.Min(first, last), Math.Max(first, last), v, v + 44);
        int slot = Slot((first + last) * .5f, v + 22);
        cover[slot + Buckets] = cover[slot];
        cover[slot] = rect;
    }

    internal static bool Contains(ReadOnlySpan<ShadowCoverage> cover, Vector2 origin, Vector2 right, Vector2 top)
    {
        float u = origin.X + origin.Y, v = origin.Y - origin.X;
        float du = right.X + right.Y, dv = right.Y - right.X;
        float tu = top.X + top.Y, tv = top.Y - top.X;
        float width = Math.Abs(du) + Math.Abs(tu), height = Math.Abs(dv) + Math.Abs(tv);
        if (height >= 36) return false;
        u += (du + tu) * .5f;
        v += (dv + tv) * .5f;
        int slot = Slot(u, v);
        return cover[slot].Covers(u, v, width, height) ||
            cover[slot + Buckets].Covers(u, v, width, height);
    }

    private bool Covers(float u, float v, float width, float height)
    {
        // Four diagonal units of inset on all sides. A touching edge is
        // never proof of coverage, even if two map cells are adjacent.
        return u - width * .5f > U0 + 4 && u + width * .5f < U1 - 4 &&
            v - height * .5f > V0 + 4 && v + height * .5f < V1 - 4;
    }
}
