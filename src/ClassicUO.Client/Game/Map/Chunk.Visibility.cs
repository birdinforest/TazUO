// SPDX-License-Identifier: BSD-2-Clause
using System;
using Microsoft.Xna.Framework;

namespace ClassicUO.Game.Map;

public sealed partial class Chunk
{
    // Every cell in an 8x8 chunk belongs to one of 15 screen columns
    // (x-y+7) and 15 rows (x+y). Intersect prefix masks without walking
    // the linked lists of offscreen cells during camera movement.
    private static readonly ulong[] Columns = MakePrefixes(true);
    private static readonly ulong[] Rows = MakePrefixes(false);

    private static ulong[] MakePrefixes(bool columns)
    {
        var masks = new ulong[16];
        for (int y = 0; y < 8; ++y)
        for (int x = 0; x < 8; ++x)
            masks[1 + (columns ? x - y + 7 : x + y)] |= 1UL << (y * 8 + x);
        for (int i = 1; i < masks.Length; ++i) masks[i] |= masks[i - 1];
        return masks;
    }

    private static ulong Clip(ulong[] masks, int start, int min, int max)
    {
        if (start > max || start + 308 < min) return 0;
        int first = min <= start ? 0 : (min - start + 21) / 22;
        int end = max >= start + 308 ? 15 : (max - start) / 22 + 1;
        return masks[end] & ~masks[first];
    }

    internal ulong VisibleCells(bool enabled, Point offset, Vector2 min, Vector2 max, out ulong returning)
    {
        ulong hidden = 0;
        if (enabled && _landFirstCells != 0)
        {
            int left = (X - Y) * 176 - offset.X - 22 - 154;
            int top = (X + Y) * 176 - offset.Y - 22;
            ulong columns = Clip(Columns, left, (int)min.X, (int)max.X);
            // Complex cells still run their alpha, foliage, light and handle logic.
            // Only bare land has no per-frame work before the Y clip.
            hidden = _landFirstCells & ~columns;
            if (_landOnlyCells != 0)
            {
                ulong rows = Clip(Rows, top, (int)min.Y + _lowLand * 4, (int)max.Y + _highLand * 4);
                hidden |= _landOnlyCells & ~rows;
            }
        }
        returning = _culledLastFrame & ~hidden;
        _culledLastFrame = hidden;
        return ~hidden;
    }
}
