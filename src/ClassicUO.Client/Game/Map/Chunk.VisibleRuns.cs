// SPDX-License-Identifier: BSD-2-Clause
using System;
using Microsoft.Xna.Framework;

namespace ClassicUO.Game.Map;

public sealed partial class Chunk
{
    // Accepted cells keep their original linked-list order. No object or
    // list references outlive the current map pass.
    private long _visibleFrame;
    private ulong _visibleRuns;

    internal ulong PreviousVisibleRuns(long previousFrame) =>
        previousFrame != 0 && _visibleFrame == previousFrame ? _visibleRuns & _opaqueCells : 0;

    // Keep only cells whose entire height range remains inside the new
    // clip. A slope's MinZ can only increase Y after the bottom check.
    // Round inwards for fractional viewport limits.
    internal ulong InteriorCells(Point offset, Vector2 min, Vector2 max)
    {
        int left = (X - Y) * 176 - offset.X - 22 - 154;
        int top = (X + Y) * 176 - offset.Y - 22;
        return Clip(Columns, left, (int)MathF.Ceiling(min.X), (int)MathF.Floor(max.X)) &
            Clip(Rows, top, (int)MathF.Ceiling(min.Y) + _highestZ * 4, (int)MathF.Floor(max.Y) + _lowestZ * 4);
    }

    internal void StoreVisibleRuns(long frame, ulong accepted)
    {
        _visibleFrame = frame;
        _visibleRuns = accepted & _opaqueCells;
    }
}
