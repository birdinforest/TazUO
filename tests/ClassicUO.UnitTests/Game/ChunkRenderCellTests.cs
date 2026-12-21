// SPDX-License-Identifier: BSD-2-Clause
using System.Runtime.CompilerServices;
using ClassicUO.Game.GameObjects;
using ClassicUO.Game.Map;
using Xunit;

namespace ClassicUO.UnitTests.Game;

public class ChunkRenderCellTests
{
    [Fact]
    public void ReclassifyLastCellAfterDynamicInsertionAndRemoval()
    {
        var chunk = new Chunk(null);
        var land = (Land)RuntimeHelpers.GetUninitializedObject(typeof(Land));
        var actor = (Mobile)RuntimeHelpers.GetUninitializedObject(typeof(Mobile));
        chunk.AddGameObject(land, 7, 7);
        Assert.True(chunk.HasOpaqueRun(63, chunk.GetHeadObject(7, 7)));
        chunk.AddGameObject(actor, 7, 7);
        Assert.False(chunk.HasOpaqueRun(63, chunk.GetHeadObject(7, 7)));
        chunk.RemoveGameObject(actor, 7, 7);
        Assert.True(chunk.HasOpaqueRun(63, chunk.GetHeadObject(7, 7)));
    }
}
