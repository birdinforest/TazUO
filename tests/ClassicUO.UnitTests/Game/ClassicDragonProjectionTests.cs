// SPDX-License-Identifier: BSD-2-Clause

using ClassicUO.Game.Scenes;
using ClassicUO.Game.SkaraHybridLab;
using ClassicUO.Game.WorldModels;
using ClassicUO.Renderer;
using Microsoft.Xna.Framework;
using Xunit;

namespace ClassicUO.UnitTests.Game;

public sealed class ClassicDragonProjectionTests
{
    [Fact]
    public void ModelProjectionUsesOrthogonalImageAxesWithEqualScale()
    {
        Matrix projection = ClassicDragonProjection.At(new Vector2(140, 120), 250f, 1f);
        var horizontal = new Vector3(projection.M11, projection.M21, projection.M31);
        var vertical = new Vector3(projection.M12, projection.M22, projection.M32);

        Assert.Equal(0f, Vector3.Dot(horizontal, vertical), 4);
        Assert.Equal(horizontal.Length(), vertical.Length(), 4);
        Assert.Equal(new Vector3(140, 120, 250), Vector3.Transform(Vector3.Zero, projection));
    }

    [Fact]
    public void ClimbShrinksTheWorldAndTheDragonCompensationCancelsThatScale()
    {
        const float ceiling = DragonFlightState.MaxAltitude;
        float zoom = ClassicDragonProjection.GroundZoom(ceiling);
        var draw = ClassicDragonProjection.At(Vector2.Zero, 100, zoom);
        var ground = ClassicDragonProjection.At(Vector2.Zero, 100, 1);

        Assert.True(zoom > ClassicDragonProjection.GroundZoom(ceiling / 2));
        Assert.Equal(ClassicDragonProjection.MaxGroundZoom, zoom, 4);
        Assert.Equal(ground.M11, draw.M11 / zoom, 4);
        Assert.Equal(ground.M22, draw.M22 / zoom, 4);
        Assert.Equal(ground.M33, draw.M33);
        Assert.Equal(1f, ClassicDragonProjection.GroundZoom(ceiling, 1f));
    }

    [Theory]
    [InlineData(1f, 1f)]
    [InlineData(.5f, 2f)]
    [InlineData(1.5f, 1f)]
    public void WorldCompositeCropShrinksTerrainAndSpritesAtTheFirstClimb(float zoom, float rasterScale)
    {
        const int viewport = 800;
        float flightZoom = ClassicDragonProjection.GroundZoom(10f);
        int groundCrop = GameScene.WorldCropSize(viewport, zoom, rasterScale, 1f);
        int airborneCrop = GameScene.WorldCropSize(viewport, zoom, rasterScale, flightZoom);
        float sceneScale = (float)groundCrop / airborneCrop;

        Assert.InRange(sceneScale, .93f, .94f);
        Assert.InRange(sceneScale * flightZoom, .999f, 1.002f);
    }

    [Theory]
    [InlineData(false)]
    [InlineData(true)]
    public void RotatedProjectionCompensatesOnlyTheLocalDragonAroundItsProjectedFeet(bool perspective)
    {
        var camera = new SkaraViewportCamera(new Vector3(6, 8, 10), .8f, .6f, 800, 600, 1, perspective);
        var feet = new Vector3(7, 8, 10);
        var head = feet + new Vector3(.5f, 2f, .2f);
        const float factor = 1.3f;
        var localProjection = camera.WithPivotScale(feet, factor);
        var originalPivot = SkaraViewportCamera.TransformPoint(feet, camera.Projection);
        var originalHead = SkaraViewportCamera.TransformPoint(head, camera.Projection);
        var compensatedPivot = SkaraViewportCamera.TransformPoint(feet, localProjection);
        var compensatedHead = SkaraViewportCamera.TransformPoint(head, localProjection);

        Assert.InRange(Vector3.Distance(originalPivot, compensatedPivot), 0, .00001f);
        Assert.Equal(originalHead.Z, compensatedHead.Z, 5);
        Assert.Equal((originalHead.X - originalPivot.X) * factor, compensatedHead.X - compensatedPivot.X, 5);
        Assert.Equal((originalHead.Y - originalPivot.Y) * factor, compensatedHead.Y - compensatedPivot.Y, 5);
    }

    [Fact]
    public void PresentationZoomChangesPickingWithoutChangingSavedZoom()
    {
        var camera = new Camera(.3f, 3f) { Bounds = new Rectangle(0, 0, 600, 480), Zoom = 1f };
        var cursor = new Point(400, 240);
        var before = camera.ScreenToWorld(cursor);

        camera.PresentationZoom = ClassicDragonProjection.MaxGroundZoom;
        Assert.True(camera.ScreenToWorld(cursor).X > before.X);
        Assert.Equal(1f, camera.Zoom);

        camera.PresentationZoom = 1f;
        Assert.Equal(before, camera.ScreenToWorld(cursor));
    }

    [Fact]
    public void GroundGesturesAndHoverFireHaveSeparateAvailability()
    {
        var ground = new DragonFlightState(1, 2, 3, Vector3.Zero, 0, DragonFlightPhase.Ground, 0, 0, null);
        var hover = new DragonFlightState(1, 2, 3, Vector3.Zero, 0, DragonFlightPhase.Hovering, 0, 0, null);
        var flying = new DragonFlightState(1, 2, 3, Vector3.Zero, 0, DragonFlightPhase.Flying, 0, 0, null);
        var roaring = new DragonFlightState(1, 2, 3, Vector3.Zero, 0, DragonFlightPhase.Ground, 0, 0, null, DragonGesture.Roar, 200);

        Assert.True(ground.CanPerform(DragonGesture.Roar));
        Assert.True(hover.CanPerform(DragonGesture.FirePose));
        Assert.False(hover.CanPerform(DragonGesture.Roar));
        Assert.False(flying.CanPerform(DragonGesture.FirePose));
        Assert.False(roaring.CanPerform(DragonGesture.Stretch));
        Assert.Equal(.5f, roaring.GestureAge(300), 4);
    }
}
