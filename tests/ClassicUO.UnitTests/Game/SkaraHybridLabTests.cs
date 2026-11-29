// SPDX-License-Identifier: BSD-2-Clause

using System;
using System.Collections.Generic;
using System.IO;
using ClassicUO.Assets;
using ClassicUO.Game.Scenes;
using ClassicUO.Game.SkaraHybridLab;
using Microsoft.Xna.Framework;
using Xunit;

namespace ClassicUO.UnitTests.Game;

public sealed class SkaraHybridLabTests
{
    [Theory]
    [InlineData(TileFlag.Surface, 0, true)]
    [InlineData(TileFlag.Wet, 0, true)]
    [InlineData(TileFlag.Surface | TileFlag.Bridge, 5, true)]
    [InlineData(TileFlag.Surface, 16, false)]
    [InlineData(TileFlag.Surface | TileFlag.Roof, 0, false)]
    [InlineData(TileFlag.Surface | TileFlag.Container, 0, false)]
    public void GroundOnlyKeepsFloorsWaterAndWalkableBridges(TileFlag flags, byte height, bool expected) =>
        Assert.Equal(expected, GameScene.IsSkaraFloor(new StaticTiles { Flags = flags, Height = height }));

    [Fact]
    public void CarpetTrimReceivesShadowsWithoutTheSurfaceFlag() =>
        Assert.True(GameScene.IsSkaraFloor(new StaticTiles { Name = "carpet", Flags = TileFlag.Background, Height = 1 }));

    [Theory]
    [InlineData(6911, 235, 0, (int)SkaraHouseView.Exterior, true, true)]
    [InlineData(6911, 234, 5, (int)SkaraHouseView.Exterior, true, true)]
    [InlineData(6911, 229, 0, (int)SkaraHouseView.Exterior, true, true)]
    [InlineData(6911, 229, 45, (int)SkaraHouseView.Exterior, true, true)]
    [InlineData(6911, 229, 5, (int)SkaraHouseView.GroundFloor, false, false)]
    [InlineData(6916, 225, 15, (int)SkaraHouseView.GroundFloor, false, false)]
    [InlineData(6911, 229, 25, (int)SkaraHouseView.UpperFloor, true, false)]
    public void HouseOnlyCutsAwayFloorsAfterPlayerEnters(int x, int y, int z, int expected,
        bool upperFloor, bool roof)
    {
        var view = SkaraHouseModel.ViewForPlayer(0, x, y, z);
        Assert.Equal((SkaraHouseView)expected, view);
        Assert.Equal(upperFloor, SkaraHouseModel.ShowsSpriteAtZ(view, 25));
        Assert.Equal(roof, SkaraHouseModel.ShowsSpriteAtZ(view, 46));
    }

    [Theory]
    [InlineData(0, 6901, 202, true)]
    [InlineData(0, 6930, 240, true)]
    [InlineData(0, 6944, 261, true)]
    [InlineData(0, 6850, 170, false)]
    [InlineData(1, 6944, 261, false)]
    public void ExperimentBoundsCoverTheHdAreaBookshopConnectorAndLakeside(int map, int x, int y, bool expected)
    {
        string folder = Path.Combine(AppContext.BaseDirectory, "Data", "SkaraHybridLab");
        Assert.Equal(expected, LabLayout.Read(folder).ContainsExperiment(map, x, y));
    }

    [Fact]
    public void HouseFloorPickingRespectsTheVisibleStorey()
    {
        using var physics = new LabPhysics(Vector3.Zero);
        physics.AddBox(new Vector3(0, .60f, 0), new Vector3(.98f, .05f, .98f), exhibitSurface: true);
        physics.AddBox(new Vector3(0, 3.10f, 0), new Vector3(.98f, .05f, .98f), exhibitSurface: true);
        var start = new Vector3(0, 6, 0);
        Assert.InRange(physics.FindViewportGround(start, -Vector3.Up, 10)?.Y ?? -1, 3.12f, 3.13f);
        Assert.InRange(physics.FindViewportGround(start, -Vector3.Up, 10, 2.8f)?.Y ?? -1, .62f, .63f);
    }

    [Fact]
    public void CharacterLampOrbitsTheMovingPlayerAtAConstantHeight()
    {
        var feet = new Vector3(4, .75f, -2);
        Vector3 first = SkaraOrbitLight.OrbitPosition(feet, 0) - feet;
        Vector3 quarter = SkaraOrbitLight.OrbitPosition(feet, 4) - feet;
        Vector3 opposite = SkaraOrbitLight.OrbitPosition(feet, 8) - feet;
        Vector3 returned = SkaraOrbitLight.OrbitPosition(feet, 16) - feet;

        Assert.Equal(first, returned);
        Assert.Equal(first.Y, quarter.Y);
        Assert.Equal(first.Y, opposite.Y);
        Assert.Equal(first.X, quarter.Z, 4);
        Assert.Equal(-first.X, opposite.X, 4);
        Vector3 adjusted = SkaraOrbitLight.OrbitPosition(feet, 0, 4.2f, 5.1f) - feet;
        Assert.Equal(4.2f, adjusted.X, 4);
        Assert.Equal(5.1f, adjusted.Y, 4);
    }

    [Theory]
    [InlineData(0, -1, 0)]
    [InlineData(1, 0, 2)]
    [InlineData(0, 1, 4)]
    [InlineData(-1, 0, 6)]
    public void CharacterShadowFacesTheLamp(int x, int z, byte expected) =>
        Assert.Equal(expected, SkaraOrbitLight.FacingForLamp(Vector3.Zero, new Vector3(x, 3, z)));

    [Theory]
    [InlineData(0, 1, 1, 0)]
    [InlineData(2, 1, 1, 2)]
    [InlineData(0, -1, -1, 4)]
    [InlineData(0, -1, 1, 6)]
    [InlineData(7, 1, -1, 1)]
    public void ShadowFrameShowsTheActorsFacingSeenFromTheLamp(byte facing, int lampX, int lampZ, byte expected)
    {
        var feet = new Vector3(10, 4, -5);
        var lamp = feet + new Vector3(lampX, 3.1f, lampZ);
        Assert.Equal(expected, SkaraOrbitLight.ShadowFrameFacing(facing, feet, lamp));
    }

    [Fact]
    public void CameraDragTurnsTheViewInTheMouseDirection()
    {
        var left = SkaraViewportCamera.DragAngles(0, .8f, new Point(-20, 0));
        var up = SkaraViewportCamera.DragAngles(0, .8f, new Point(0, -20));
        Assert.True(left.X > 0); // Looking from the orbit position toward the pivot turns left.
        Assert.True(up.Y < .8f); // Lower orbit pitch aims the view upward.
    }

    [Theory]
    [InlineData(0f, 8, 0)]
    [InlineData(.5f, 8, 4)]
    [InlineData(.99f, 7, 6)]
    [InlineData(1f, 7, 6)]
    public void CharacterEquipmentSamplesTheSharedActionPhase(float phase, int frames, int expected) =>
        Assert.Equal(expected, SkaraOrbitLight.FrameAtPhase(phase, frames));

    [Theory]
    [InlineData("x")]
    [InlineData("z")]
    [InlineData("corner")]
    [InlineData("horizontal")]
    [InlineData(null)]
    public void SpriteDepthPlanesRetainOriginalPixelProjection(string axis)
    {
        var anchor = new Vector3(2, .7f, -1);
        var pixel = new Vector2(14, -58);
        var projected = LabLayout.Project(LabLayout.OnSpritePlane(anchor, pixel, axis)) - LabLayout.Project(anchor);
        Assert.InRange(projected.X, pixel.X - .0001f, pixel.X + .0001f);
        Assert.InRange(projected.Y, pixel.Y - .0001f, pixel.Y + .0001f);
    }

    [Fact]
    public void WorldProjectionMatchesTilePositionAndNativeDepth()
    {
        var layout = new LabLayout { Map = 0, Origin = new[] { 6941, 257, 0 }, Bounds = new[] { 6937, 252, 6951, 265 } };
        Assert.True(layout.Contains(0, 6941, 257));
        Assert.False(layout.Contains(1, 6941, 257));
        Assert.False(layout.Contains(0, 6936, 257));

        var offset = new Point((6941 - 257) * 22 - 320, (6941 + 257) * 22 - 240);
        var transform = layout.GameProjection(offset);
        var projected = Vector3.Transform(layout.Local(6942, 258, 8), transform);
        Assert.Equal(320, projected.X);
        Assert.Equal(252, projected.Y);
        Assert.InRange(projected.Z, 7201.87f, 7201.89f);
    }

    [Fact]
    public void TerrainDepthDoesNotClipAnAboveGroundMeshAtTheBackOfATile()
    {
        var layout = new LabLayout { Origin = new[] { 6941, 257, 0 } };
        var projection = layout.GameProjection(Point.Zero);
        var ground = new Vector3(-.25f, 0, -.25f);
        var samePixel = new Vector3(LabLayout.PixelsPerHeight / (2 * LabLayout.PixelsPerTile), 1,
            LabLayout.PixelsPerHeight / (2 * LabLayout.PixelsPerTile));
        var above = Vector3.Transform(ground + samePixel * .1f, projection);
        var below = Vector3.Transform(ground - samePixel * .1f, projection);
        var depths = LabLayout.TerrainCornerDepths(6941, 257, 0, 0, 0, 0);
        float terrain = (depths.X + depths.Y) / 2;

        Assert.Equal(above.Y, below.Y);
        Assert.True(above.Z < depths.Y); // The old constant tile depth incorrectly hid this pixel.
        Assert.True(above.Z > terrain);
        Assert.True(below.Z < terrain);
    }

    [Fact]
    public void SlopedTerrainAndTheNeighborShareDepthAtTheirCommonEdge()
    {
        var left = LabLayout.TerrainCornerDepths(6941, 257, 0, 3, 2, 6);
        var right = LabLayout.TerrainCornerDepths(6942, 257, 3, 1, 6, 4);
        Assert.Equal(left.Y, right.X);
        Assert.Equal(left.W, right.Z);
    }

    [Theory]
    [InlineData(.78f, .62f, 1f, false)]
    [InlineData(2.2f, .94f, 1.5f, false)]
    [InlineData(-2.4f, .25f, 2f, false)]
    [InlineData(.78f, .62f, 1f, true)]
    [InlineData(2.2f, .94f, 1.5f, true)]
    [InlineData(-2.4f, .25f, 2f, true)]
    public void RotatedViewportGroundRayAndUprightSpriteDepthMatchProjection(float yaw, float pitch, float rasterScale,
        bool perspective)
    {
        var camera = new SkaraViewportCamera(new Vector3(3, .6f, -1), yaw, pitch, 1024, 640, rasterScale, perspective);
        var foot = new Vector3(1.8f, .12f, 1.2f);
        var top = foot + Vector3.Up * 1.4f;
        var projectedFoot = camera.Project(foot);
        var projectedTop = camera.Project(top);
        var ray = camera.Ray(new Vector2(projectedFoot.X, projectedFoot.Y));
        var pick = ray.Start + ray.Direction * ((foot.Y - ray.Start.Y) / ray.Direction.Y);
        Assert.InRange(Vector3.Distance(pick, foot), 0f, .001f);
        Assert.InRange(Math.Abs(projectedTop.Z - projectedFoot.Z -
            (projectedTop.Y - projectedFoot.Y) * camera.SpritePlane(foot, projectedFoot).DepthSlope / rasterScale), 0, .02f);
    }

    [Fact]
    public void WeakPerspectiveKeepsPivotFramingAndScalesSpritesWithCameraDistance()
    {
        var focus = new Vector3(3, 2, -1);
        const float pitch = 1.02f;
        var ortho = new SkaraViewportCamera(focus, 0, pitch, 1024, 640, 1.5f);
        var perspective = new SkaraViewportCamera(focus, 0, pitch, 1024, 640, 1.5f, perspective: true);
        var towardsCamera = new Vector3(0, MathF.Sin(pitch), MathF.Cos(pitch));
        var near = focus + 7 * towardsCamera;
        var far = focus - 7 * towardsCamera;
        Assert.Equal(ortho.Project(focus).X, perspective.Project(focus).X, 3);
        Assert.Equal(ortho.Project(focus + Vector3.UnitX).X, perspective.Project(focus + Vector3.UnitX).X, 3);
        Assert.Equal(1f, ortho.SpritePlane(near, ortho.Project(near)).Scale);
        Assert.Equal(1f, perspective.SpritePlane(focus, perspective.Project(focus)).Scale, 4);
        float nearScale = perspective.SpritePlane(near, perspective.Project(near)).Scale;
        float farScale = perspective.SpritePlane(far, perspective.Project(far)).Scale;
        Assert.InRange(nearScale, 1.15f, 1.25f);
        Assert.InRange(farScale, .82f, .9f);
    }

    [Fact]
    public void RaisedExhibitSurfacesDoNotChangeTheVerifiedWorldStep()
    {
        using var physics = new LabPhysics(new Vector3(-1, 0, 0));
        Floor(physics);
        physics.AddBox(new Vector3(0, .12f, 0), new Vector3(1, .24f, 1), exhibitSurface: true);
        physics.AddBox(new Vector3(0, 2.5f, 0), new Vector3(1, .12f, 1), walkable: false);
        Assert.InRange(physics.ExhibitLift(Vector3.Zero), .239f, .241f);
        Assert.Equal(0, physics.ExhibitLift(new Vector3(-1, 0, 0)));
        Assert.False(physics.BlocksWorldStep(new Vector3(-1, 0, 0), Vector3.Zero));
    }

    [Fact]
    public void NativeWorldStepsRespectTheArchJambsAndPillar()
    {
        using var physics = new LabPhysics(new Vector3(0, 0, 1));
        Floor(physics);
        physics.AddBox(new Vector3(-.95f, 1, 0), new Vector3(.9f, 2, .12f), walkable: false);
        physics.AddBox(new Vector3(.95f, 1, 0), new Vector3(.9f, 2, .12f), walkable: false);
        physics.AddBox(new Vector3(0, 2, 0), new Vector3(1.2f, .3f, .12f), walkable: false);
        physics.AddCylinder(new Vector3(-1, 1, 2), new Vector3(.5f, 2, .5f));
        Assert.False(physics.BlocksWorldStep(Vector3.UnitZ, -Vector3.UnitZ));
        Assert.True(physics.BlocksWorldStep(new Vector3(.8f, 0, 1), new Vector3(.8f, 0, -1)));
        Assert.True(physics.BlocksWorldStep(new Vector3(-2, 0, 2), new Vector3(-1, 0, 2)));
    }

    [Fact]
    public void WorldPlayerMotionPushesABarrelIntoASecondBarrel()
    {
        using var physics = new LabPhysics(new Vector3(-1.1f, 0, 0));
        Floor(physics);
        physics.AddBarrel("a", new Vector3(-.45f, .26f, 0), new Vector3(.5f, .6f, .5f));
        physics.AddBarrel("b", new Vector3(.48f, .26f, 0), new Vector3(.5f, .6f, .5f));
        var initial = physics.Transform("b").Translation;
        float peak = 0;
        for (int i = 0; i < 120; ++i)
        {
            physics.FollowWorldPlayer(new Vector3(Math.Min(-1.1f + .035f * i, .35f), 0, 0));
            peak = Math.Max(peak, physics.Velocity("b").X);
        }
        Assert.True(peak > .45f, $"Second barrel peaked at {peak} tiles/s");
        Assert.True(physics.Transform("b").Translation.X > initial.X + .3f);
    }

    [Fact]
    public void AWorldPositionCorrectionAndAClimbCannotLaunchABarrel()
    {
        using var physics = new LabPhysics(new Vector3(-1, 0, 0));
        Floor(physics);
        physics.AddBarrel("barrel", new Vector3(.08f, .29f, 0), new Vector3(.58f, .72f, .58f));
        for (int i = 0; i < 25; i++)
            physics.FollowWorldPlayer(new Vector3(-1, 0, 0));
        var initial = physics.Transform("barrel").Translation;
        physics.FollowWorldPlayer(new Vector3(-.27f, .24f, 0));
        float rise = 0;
        for (int step = 0; step < 90; step++)
        {
            physics.FollowWorldPlayer(new Vector3(Math.Min(.45f, -.27f + .04f * step), .24f, 0));
            var velocity = physics.Velocity("barrel");
            Assert.InRange(new Vector2(velocity.X, velocity.Z).Length(), 0, 3.21f);
            rise = Math.Max(rise, physics.Transform("barrel").Translation.Y - initial.Y);
        }
        Assert.InRange(rise, 0, .17f);
        Assert.True(physics.Transform("barrel").Translation.X > initial.X + .13f);
    }

    [Fact]
    public void BarrelFloatsWithinTheMappedLakeAndFallsOutsideIt()
    {
        var lake = new LabLake(-.625f, new HashSet<Point> { Point.Zero });
        var swimmer = new Vector3(0, .3f, 0);
        var dry = new Vector3(3, .3f, 0);
        using var physics = new LabPhysics(new Vector3(-5, 0, 0)) { Lake = lake };
        physics.AddBarrel("floating", swimmer, new Vector3(.58f, .72f, .58f));
        physics.AddBarrel("dry", dry, new Vector3(.58f, .72f, .58f));
        for (int step = 0; step < 300; step++)
            physics.FollowWorldPlayer(new Vector3(-5, 0, 0));

        Assert.InRange(physics.Transform("floating").Translation.Y, lake.Level - .14f, lake.Level + .24f);
        Assert.True(physics.Transform("dry").Translation.Y < lake.Level - 2);
        Assert.True(lake.TryHeight(0, 0, physics.Seconds, out float height));
        Assert.InRange(height, lake.Level - .05f, lake.Level + .05f);
        Assert.False(lake.TryHeight(.51f, 0, physics.Seconds, out _));
    }

    [Fact]
    public void PublishedRampCarriesPushedBarrelIntoWater()
    {
        string folder = Path.Combine(AppContext.BaseDirectory, "Data", "SkaraHybridLab");
        var layout = LabLayout.Read(folder);
        var meshes = LabMesh.Load(folder);
        var wet = new HashSet<Point>();
        for (int z = -9; z <= -1; z++)
        for (int x = 1; x <= 6; x++)
            wet.Add(new Point(x, z));
        var lake = new LabLake(layout.LakeZ / LabLayout.HeightScale, wet);
        using var physics = new LabPhysics(new Vector3(3, 0, 3)) { Lake = lake };
        foreach (var item in layout.Objects)
        {
            var yaw = MathHelper.ToRadians(item.Yaw);
            if (item.Dynamic)
                physics.AddBarrel(item.Id, item.Anchor, item.Dimensions, yaw);
            else if (item.Id == "ramp")
            {
                var ramp = meshes[item.Mesh];
                var model = Matrix.CreateRotationY(yaw) * Matrix.CreateTranslation(item.Anchor);
                physics.AddTerrain(ramp.WalkSurfaceTriangles(ramp.Build(item.Dimensions), model), exhibitSurface: true);
            }
            else if (item.Mesh == "box")
                physics.AddBox(item.Anchor, item.Dimensions, exhibitSurface: true);
        }

        var feet = new Vector3(3, 0, 3);
        for (int step = 0; step < 510; step++)
        {
            feet.Z = Math.Max(-.12f, 3 - .033f * step);
            physics.FollowWorldPlayer(feet + Vector3.Up * physics.ExhibitLift(feet));
        }
        var barrel = physics.Transform("barrel-a").Translation;
        Assert.InRange(barrel.Z, -8.2f, -3.65f);
        Assert.InRange(barrel.Y, lake.Level - .16f, lake.Level + .22f);
        Assert.InRange(physics.Transform("barrel-b").Translation.Y, lake.Level - .16f, lake.Level + .22f);
    }

    [Fact]
    public void ReleaseAssetsContainValidSceneAndMeshIndices()
    {
        string folder = Path.Combine(AppContext.BaseDirectory, "Data", "SkaraHybridLab");
        LabLayout layout = LabLayout.Read(folder);
        var meshes = LabMesh.Load(folder);
        Assert.Equal(new[] { 6941, 257, 0 }, layout.Origin);
        foreach (LabObject item in layout.Objects)
        {
            if (item.Mesh == null)
                continue;
            var mesh = meshes[item.Mesh];
            Assert.Equal(0, mesh.Indices.Length % 3);
            Assert.All(mesh.Indices, index => Assert.InRange(index, 0, mesh.Vertices.Length - 1));
        }
        Assert.True(new FileInfo(Path.Combine(folder, "HybridWorld.fxc")).Length > 0);
    }

    private static void Floor(LabPhysics physics)
    {
        physics.AddTerrain(new[]
        {
            new Vector3(-4,0,-4), new Vector3(4,0,-4), new Vector3(4,0,4),
            new Vector3(-4,0,-4), new Vector3(4,0,4), new Vector3(-4,0,4)
        });
    }
}
