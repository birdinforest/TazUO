// SPDX-License-Identifier: BSD-2-Clause

using ClassicUO.Game.WorldModels;
using Microsoft.Xna.Framework;
using Xunit;

namespace ClassicUO.UnitTests.Game;

public sealed class DragonFlightStateTests
{
    [Fact]
    public void HoverSnapshotsDoNotRestartAnInProgressHorizontalInterpolation()
    {
        var first = Snapshot(DragonFlightPhase.Hovering, new Vector3(10, 20, 30), 1000);
        var step = Snapshot(DragonFlightPhase.Flying, new Vector3(11, 20, 30), 1120, first);
        var repeated = Snapshot(DragonFlightPhase.Flying, step.Destination, 1240, step);

        Assert.Equal(new Vector3(10.5f, 20, 30), repeated.Position(1240));
        Assert.Equal(step.Destination, repeated.Position(1360));
    }

    [Fact]
    public void VerticalFlightKeepsTheMapTileFixed()
    {
        var first = Snapshot(DragonFlightPhase.Hovering, new Vector3(10, 20, 119), 1000);
        var step = Snapshot(DragonFlightPhase.Ascending, new Vector3(10, 20, 120), 1120, first);

        Assert.Equal(new Vector3(10, 20, 119.5f), step.Position(1180));
        Assert.Equal(new Vector3(10, 20, 120), step.Position(1400));
    }

    [Fact]
    public void LandingKeepsTheAnimationWithoutAnAirborneMarker()
    {
        var landing = Snapshot(DragonFlightPhase.Landing, new Vector3(10, 20, 25), 1000);
        Assert.True(landing.IsFlightPose);
        Assert.False(landing.IsAboveSurface);
    }

    [Fact]
    public void AServerRelocationDoesNotInterpolateAcrossTheMap()
    {
        var hovering = Snapshot(DragonFlightPhase.Hovering, new Vector3(10, 20, 120), 1000);
        var moved = Snapshot(DragonFlightPhase.Hovering, new Vector3(700, 800, 120), 1120, hovering);
        Assert.Equal(moved.Destination, moved.Position(1120));
    }

    [Theory]
    [InlineData((byte)DragonFlightPhase.Ground, 0, true, false)]
    [InlineData((byte)DragonFlightPhase.Ground, 119, true, false)]
    [InlineData((byte)DragonFlightPhase.Ground, 120, false, false)]
    [InlineData((byte)DragonFlightPhase.TakingOff, 2, false, true)]
    [InlineData((byte)DragonFlightPhase.Hovering, 120, false, true)]
    [InlineData((byte)DragonFlightPhase.Landing, 25, false, false)]
    public void TakeoffAndLandFollowTheRiddenDragonsFlightPhase(byte phase, int height, bool takeoff, bool land)
    {
        var state = Snapshot((DragonFlightPhase)phase, new Vector3(10, 20, height), 1000);

        Assert.Equal(takeoff, state.CanUseFlightControl(DragonFlightCommand.Takeoff));
        Assert.Equal(land, state.CanUseFlightControl(DragonFlightCommand.Land));
    }

    private static DragonFlightState Snapshot(DragonFlightPhase phase, Vector3 position, long received,
        DragonFlightState previous = null) => new(1, 2, 3, position, 0, phase, 0, received, previous);
}
