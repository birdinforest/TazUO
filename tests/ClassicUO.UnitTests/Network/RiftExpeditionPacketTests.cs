// SPDX-License-Identifier: BSD-2-Clause

using ClassicUO.Game.Scenes;
using Xunit;

namespace ClassicUO.UnitTests.Network;

public class RiftExpeditionPacketTests
{
    [Fact]
    public void FormatRiftTraitsInline_CombinesAllActiveFlags()
    {
        ushort flags = (1 << 0) | (1 << 1) | (1 << 2); // SpellEater | SoulLinked | TerrainBound
        string formatted = GameScene.FormatRiftTraitsInline(flags);

        Assert.Contains("[SPELL-EATER]", formatted);
        Assert.Contains("[SOUL-LINKED]", formatted);
        Assert.Contains("[TERRAIN-BOUND]", formatted);
    }

    [Fact]
    public void FormatRiftMutationsInline_FormatsMultipleMutations()
    {
        ushort muts = (1 << 0) | (1 << 1) | (1 << 2); // RestlessDead | SilverResonance | DeepDark
        string formatted = GameScene.FormatRiftMutationsInline(muts);

        Assert.Equal("RESTLESS DEAD · SILVER RESONANCE · DEEP DARK", formatted);
    }

    [Fact]
    public void FormatRiftWeaknessInline_HidesUndiscoveredWeaknesses()
    {
        ushort all = (1 << 0) | (1 << 1);      // PullFromAnchor | SilverBane
        ushort unlocked = 1 << 0;              // Only PullFromAnchor discovered
        string formatted = GameScene.FormatRiftWeaknessInline(all, unlocked);

        Assert.Contains("[WEAK: PULL FROM LAVA/ANCHOR]", formatted);
        Assert.DoesNotContain("[???]", formatted);
        Assert.DoesNotContain("SILVER WEAPONS", formatted);
    }

    [Fact]
    public void ResolveRiftViewerRole_KeepsCombatOrdersOffSpectators()
    {
        Assert.Equal(GameScene.RiftViewerRole.Participant, GameScene.ResolveRiftViewerRole(true, true, true, false));
        Assert.Equal(GameScene.RiftViewerRole.SpectatorOpen, GameScene.ResolveRiftViewerRole(false, true, false, true));
        Assert.Equal(GameScene.RiftViewerRole.SpectatorLocked, GameScene.ResolveRiftViewerRole(false, true, true, false));
        Assert.False(GameScene.RiftShowsInterrupt(GameScene.RiftViewerRole.SpectatorLocked, true, 1.7f, 1.8f));
        Assert.False(GameScene.RiftShowsInterrupt(GameScene.RiftViewerRole.SpectatorOpen, true, 1.7f, 1.8f));
        Assert.True(GameScene.RiftShowsInterrupt(GameScene.RiftViewerRole.Participant, true, 1.7f, 1.8f));
    }
}
