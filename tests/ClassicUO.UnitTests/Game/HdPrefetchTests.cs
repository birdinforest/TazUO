// SPDX-License-Identifier: BSD-2-Clause
using ClassicUO.Game;
using Xunit;

namespace ClassicUO.UnitTests.Game;

public class HdPrefetchTests
{
    [Theory]
    [InlineData(0, 0, 1, 1, -1)]       // Visible material stays on the demand path.
    [InlineData(0, 132, 0, 0, 132)]
    [InlineData(0, 133, 0, 0, -1)]
    [InlineData(22, 0, 1, 1, 22)]
    [InlineData(-22, 0, 1, 1, 88)]     // Near the trailing edge, keep a turn buffer.
    [InlineData(0, -100, 1, -1, 100)]
    [InlineData(0, -100, 1, 1, -1)]
    [InlineData(110, -100, 1, -1, 110)]
    [InlineData(110, -100, 1, 1, -1)]
    [InlineData(133, 0, 1, 0, -1)]
    public void PrioritizesApproachingEdges(int x, int y, int dx, int dy, int expected)
        => Assert.Equal(expected, SkaraHdMaterials.EdgePriority(x, y, dx, dy, 6));
}
