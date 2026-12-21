// SPDX-License-Identifier: BSD-2-Clause
using Microsoft.Xna.Framework;

namespace ClassicUO.Game.Map;

public sealed partial class Chunk
{
    // A bit certifies the whole linked list for this atlas generation, never
    // just the layer that happened to face the leading edge on the last move.
    private ulong _residentCells;
    private object _residentGeneration;
    private int _lowestZ, _highestZ;

    internal void ResetResidency() => _residentCells = 0;
    internal void MarkResident(int index) => _residentCells |= 1UL << index;

    internal ulong PrefetchCandidates(object generation, int left, int top, Vector2 min, Vector2 max, int radius)
    {
        if (_residentGeneration != generation)
        {
            _residentGeneration = generation;
            ResetResidency();
        }
        if (_residentCells == ulong.MaxValue) return 0;

        // The interval grows on insertion. An old extreme after removal can
        // only add candidates, never hide a layer at a different elevation.
        int x = left - 154;
        ulong band = Clip(Columns, x, (int)min.X - radius, (int)max.X + radius) & ~_residentCells;
        if (band == 0) return 0;
        band &= Clip(Rows, top, (int)min.Y - radius + _lowestZ * 4, (int)max.Y + radius + _highestZ * 4);
        if (band == 0) return 0;
        ulong interior = Clip(Columns, x, (int)min.X, (int)max.X) &
            Clip(Rows, top, (int)min.Y + _highestZ * 4, (int)max.Y + _lowestZ * 4);
        return band & ~interior;
    }
}
