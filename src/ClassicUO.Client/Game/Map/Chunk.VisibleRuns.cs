// SPDX-License-Identifier: BSD-2-Clause
namespace ClassicUO.Game.Map;

public sealed partial class Chunk
{
    // Accepted cells keep their original linked-list order. No object or
    // list references outlive the current map pass.
    private long _visibleFrame;
    private ulong _visibleRuns;

    internal ulong PreviousVisibleRuns(long previousFrame) =>
        previousFrame != 0 && _visibleFrame == previousFrame ? _visibleRuns & _opaqueCells : 0;

    internal void StoreVisibleRuns(long frame, ulong accepted)
    {
        _visibleFrame = frame;
        _visibleRuns = accepted & _opaqueCells;
    }
}
