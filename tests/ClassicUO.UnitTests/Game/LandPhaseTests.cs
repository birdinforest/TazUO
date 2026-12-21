// SPDX-License-Identifier: BSD-2-Clause
using System.Collections.Generic;
using ClassicUO.Game;
using Xunit;

namespace ClassicUO.UnitTests.Game;

public sealed class LandPhaseTests
{
    [Fact]
    public void LandPhasesRepeatInWorldSpaceAcrossChunkBoundaries()
    {
        var phases = new HashSet<int>();
        for (int y = 1041; y < 1045; ++y)
        for (int x = 2997; x < 3001; ++x)
        {
            int id = SkaraHdMaterials.FlatPhase(x, y);
            Assert.InRange(id, 0, 15);
            Assert.True(phases.Add(id));
            Assert.Equal(id, SkaraHdMaterials.FlatPhase(x + 4, y));
            Assert.Equal(id, SkaraHdMaterials.FlatPhase(x, y - 4));
        }
    }
}
