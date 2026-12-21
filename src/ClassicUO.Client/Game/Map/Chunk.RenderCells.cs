// SPDX-License-Identifier: BSD-2-Clause
using ClassicUO.Game.Data;
using ClassicUO.Game.GameObjects;

namespace ClassicUO.Game.Map;

public sealed partial class Chunk
{
    // A bit represents an ordered, opaque run in the tile's own linked list.
    // Never hold a second set of references to the objects: RemoveFromTile
    // can splice a node out directly, without going through the chunk.
    private ulong _classifiedCells, _opaqueCells;

    private ulong _landFirstCells, _landOnlyCells, _culledLastFrame;
    private int _lowLand, _highLand;

    private void ResetRenderCells()
    {
        _visibleRuns = 0;
        _classifiedCells = _opaqueCells = _landFirstCells = _landOnlyCells = _culledLastFrame = 0;
        _lowLand = _highLand = _lowestZ = _highestZ = 0;
        ResetResidency();
    }

    internal void InvalidateRenderCell(int x, int y)
    {
        ulong keep = ~(1UL << (y * 8 + x));
        _visibleRuns &= keep;
        _residentCells &= keep;
        _classifiedCells &= keep;
        _opaqueCells &= keep;
        _landFirstCells &= keep;
        _landOnlyCells &= keep;
    }

    internal bool HasOpaqueRun(int index, GameObject first)
    {
        ulong bit = 1UL << index;
        if ((_classifiedCells & bit) == 0)
        {
            _classifiedCells |= bit;
            if (CanReplay(first))
            {
                _opaqueCells |= bit;
                // A static at the head may update a clicked name label even
                // when the first horizontal clip rejects the whole chain.
                if (first is Land) _landFirstCells |= bit;
                if (first is Land land && land.TNext == null)
                {
                    _landOnlyCells |= bit;
                    // An unchanged chunk can only grow its conservative height
                    // envelope. Replacing a cell never shrinks it prematurely.
                    _lowLand = System.Math.Min(_lowLand, land.IsStretched ? land.MinZ : land.Z);
                    _highLand = System.Math.Max(_highLand, land.Z);
                }
            }
        }
        return (_opaqueCells & bit) != 0;
    }

    private static bool CanReplay(GameObject obj)
    {
        for (; obj != null; obj = obj.TNext)
        {
            if (obj is Land) continue;
            if (obj is not Static s || s.IsVegetation || !s.AllowedToDraw) return false;
            ref var data = ref s.ItemData;
            if (data.IsInternal || data.IsFoliage || data.IsRoof || data.IsDoor ||
                data.IsTranslucent || data.IsAnimated || data.IsWet ||
                StaticFilters.IsTree(s.Graphic, out _) || StaticFilters.IsRock(s.Graphic))
                return false;

            // Upper bound on CalculateObjectHeight, including the zero-height fallback.
            if (s.PriorityZ + System.Math.Max(10, (int)data.Height) > 150) return false;
            s.OpaqueGraphic = s.Graphic;
            s.OpaquePriority = s.PriorityZ;
        }
        return true;
    }
}
