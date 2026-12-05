// SPDX-License-Identifier: BSD-2-Clause

using System;
using System.Collections.Generic;
using System.IO;
using ClassicUO.Configuration;
using ClassicUO.Game.GameObjects;
using ClassicUO.Game.Data;
using ClassicUO.Game.Managers;
using ClassicUO.Game.SkaraHybridLab;
using ClassicUO.Game.UI.Gumps;
using ClassicUO.Game.WorldModels;
using ClassicUO.Input;
using ClassicUO.IO;
using ClassicUO.Network;
using ClassicUO.Renderer;
using ClassicUO.Utility.Logging;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace ClassicUO.Game.Scenes;

public partial class GameScene
{
    private Dictionary<uint, DragonFlightState> _dragonStates = new();
    private Dictionary<uint, DragonFlightState> _incomingDragonStates = new();
    private int _dragonMap = -1;
    private long _dragonSnapshotAt;
    private uint _dragonSnapshotSequence;
    private bool _dragonGesturesSupported;
    private bool _dragonLoadAttempted;
    private DragonWorldModel _dragonModel;
    private DragonFlightGump _dragonGump;
    private uint _steeredDragon;
    private Direction _steeringDirection = Direction.NONE;
    private long _nextSteeringUpdate;
    private uint _framingDragon;
    private float _takeoffZ;

    internal void ReceiveDragonFlightSnapshot(ref StackDataReader reader, int version)
    {
        bool hasGestures = version >= DragonFlightPacket.ActionVersion;
        int recordSize = hasGestures ? 24 : 21;
        if (reader.Remaining < 6)
            return;
        int map = reader.ReadUInt8();
        uint sequence = reader.ReadUInt32BE();
        int count = reader.ReadUInt8();
        if (map != _world.MapIndex || count > 64 || reader.Remaining != count * recordSize ||
            (_dragonMap == map && unchecked((int)(sequence - _dragonSnapshotSequence)) <= 0))
            return;

        long now = Environment.TickCount64;
        if (_dragonMap != map)
            _dragonStates.Clear();
        _incomingDragonStates.Clear();
        bool selectionChanged = count != _dragonStates.Count;

        for (int i = 0; i < count; i++)
        {
            uint dragon = reader.ReadUInt32BE(), rider = reader.ReadUInt32BE(), mount = reader.ReadUInt32BE();
            var location = new Vector3(reader.ReadUInt16BE(), reader.ReadUInt16BE(), reader.ReadInt8());
            byte direction = reader.ReadUInt8();
            var phase = (DragonFlightPhase)reader.ReadUInt8();
            ushort age = reader.ReadUInt16BE();
            var gesture = hasGestures ? (DragonGesture)reader.ReadUInt8() : DragonGesture.None;
            int gestureAge = hasGestures ? reader.ReadUInt16BE() : 0;
            if (dragon == 0 || direction > 7 || phase > DragonFlightPhase.Landing || gesture > DragonGesture.FirePose)
                return;
            uint subject = rider == 0 ? dragon : rider;
            _dragonStates.TryGetValue(subject, out var previous);
            selectionChanged |= previous == null || previous.Dragon != dragon || previous.Mount != mount ||
                previous.Phase != phase || previous.Destination != location || previous.Direction != direction;
            _incomingDragonStates[subject] = new DragonFlightState(dragon, rider, mount, location, direction, phase, age, now, previous, gesture, gestureAge);
        }

        (_dragonStates, _incomingDragonStates) = (_incomingDragonStates, _dragonStates);
        _dragonMap = map;
        _dragonSnapshotSequence = sequence;
        _dragonSnapshotAt = now;
        _dragonGesturesSupported = hasGestures;
        _selectionDirty |= selectionChanged;
    }

    private DragonFlightState FlightState(Mobile mobile)
    {
        if (mobile != null && _dragonMap == _world.MapIndex && Environment.TickCount64 - _dragonSnapshotAt < 1000 &&
            _dragonStates.TryGetValue(mobile.Serial, out var state) && state.Matches(mobile))
            return state;
        return null;
    }

    internal bool MountedDragonInFlight => FlightState(_world.Player) is { IsFlightPose: true };
    internal bool IsFlyingDragon(GameObject obj) => obj is Mobile mobile && FlightState(mobile) is { IsFlightPose: true };
    internal bool HasFlyingDragonMount(Mobile mobile) => FlightState(mobile) is { Rider: not 0 };

    private void UpdateDragonFlight()
    {
        var state = FlightState(_world.Player);
        if (state is not { Rider: not 0 })
        {
            _dragonGump?.Dispose();
            _dragonGump = null;
            return;
        }

        if (_dragonGump == null)
        {
            _dragonGump = new DragonFlightGump(_world, OnFlightButton, OnDragonGesture);
            UIManager.Add(_dragonGump);
        }
        _dragonGump.SetState(state, _dragonGesturesSupported);
        _dragonGump.X = Camera.Bounds.X + 10;
        _dragonGump.Y = Camera.Bounds.Bottom - _dragonGump.Height - 12;
        if (state.IsFlightPose && _world.Player.Pathfinder.AutoWalking)
            _world.Player.Pathfinder.StopAutoWalk();
    }

    private void OnFlightButton(DragonFlightCommand command)
    {
        if (FlightState(_world.Player) is { } state && state.CanUseFlightControl(command))
        {
            StopDragonSteering();
            DragonFlightPacket.Send(command, state.Dragon);
        }
    }

    private void OnDragonGesture(DragonGesture gesture)
    {
        if (_dragonGesturesSupported && !_rightMousePressed &&
            FlightState(_world.Player) is { } state && state.CanPerform(gesture))
            DragonFlightPacket.Send(DragonFlightCommand.Perform, state.Dragon, (byte)gesture);
    }

    private void UpdateDragonSteering()
    {
        if (!_rightMousePressed || !Mouse.RButtonPressed || !Client.Game.IsActive || !Camera.Bounds.Contains(Mouse.Position) ||
            FlightState(_world.Player) is not { Phase: DragonFlightPhase.Hovering or DragonFlightPhase.Flying } state)
        {
            StopDragonSteering();
            return;
        }

        Point anchor = MouseWalkAnchor();
        if (Math.Abs(anchor.X - Mouse.Position.X) <= 8 && Math.Abs(anchor.Y - Mouse.Position.Y) <= 8)
        {
            StopDragonSteering();
            return;
        }

        Direction direction = MouseWalkDirection(anchor);
        if (direction == Direction.NONE)
        {
            StopDragonSteering();
            return;
        }

        long now = Environment.TickCount64;
        if (_steeredDragon != state.Dragon || direction != _steeringDirection || now >= _nextSteeringUpdate)
        {
            DragonFlightPacket.Send(DragonFlightCommand.Steer, state.Dragon, (byte)direction);
            _steeredDragon = state.Dragon;
            _steeringDirection = direction;
            _nextSteeringUpdate = now + 200;
        }
    }

    private void StopDragonSteering()
    {
        if (_steeredDragon == 0)
            return;
        DragonFlightPacket.Send(DragonFlightCommand.Steer, _steeredDragon, byte.MaxValue);
        _steeredDragon = 0;
        _steeringDirection = Direction.NONE;
    }

    private bool TrySendDragonDestination(GameObject selected)
    {
        if (FlightState(_world.Player) is not { IsAboveSurface: true, Rider: not 0 } state ||
            _rightMousePressed || Keyboard.Shift || Keyboard.Ctrl || Keyboard.Alt || _world.CustomHouseManager != null)
            return false;

        Point point;
        if (SkaraCameraRotated && selected is not (Static or Multi or Land))
        {
            if (selected is Mobile or Item || PickSkaraViewportGround() is not Vector3 hit)
                return false;
            point = new Point((int)MathF.Round(hit.X) + _skaraExhibitLayout.Origin[0],
                (int)MathF.Round(hit.Z) + _skaraExhibitLayout.Origin[1]);
        }
        else if (selected is Land or Static or Multi)
            point = new Point(selected.X, selected.Y);
        else
            return false;

        if (point.X < 0 || point.Y < 0 || point.X > ushort.MaxValue || point.Y > ushort.MaxValue ||
            _world.Map.GetTile(point.X, point.Y, load: false) == null)
            return false;

        DragonFlightPacket.Send(DragonFlightCommand.FlyTo, state.Dragon, point.X, point.Y);
        return true;
    }

    internal void ClearDragonFlightSnapshot()
    {
        _steeredDragon = 0;
        _steeringDirection = Direction.NONE;
        _dragonMap = -1;
        _framingDragon = 0;
        Camera.PresentationZoom = 1f;
        _dragonStates.Clear();
        _incomingDragonStates.Clear();
        _dragonGump?.Dispose();
        _dragonGump = null;
    }

    private void DisposeDragonFlight()
    {
        ClearDragonFlightSnapshot();
        _dragonModel?.Dispose();
        _dragonModel = null;
    }

    private bool UsesDragonFraming => FlightState(_world.Player) is { Rider: not 0 };

    private void UpdateDragonFraming()
    {
        if (FlightState(_world.Player) is not { Rider: not 0 } state)
        {
            Camera.PresentationZoom = 1f;
            _framingDragon = 0;
            return;
        }

        long now = Environment.TickCount64;
        if (_framingDragon != state.Dragon || !state.IsFlightPose)
        {
            _framingDragon = state.Dragon;
            _takeoffZ = state.Destination.Z;
            if (state.IsFlightPose && _world.Map != null)
            {
                _world.Map.GetMapZ((int)state.Destination.X, (int)state.Destination.Y, out sbyte groundZ, out _);
                _takeoffZ = groundZ;
            }
        }

        Camera.PresentationZoom = state.IsFlightPose
            ? ClassicDragonProjection.GroundZoom(state.Position(now).Z - _takeoffZ,
                state.Phase == DragonFlightPhase.Landing ? state.Age(now) / 1.8f : 0f)
            : 1f;
    }

    private float LocalDragonSize(GameObject mobile) =>
        ReferenceEquals(mobile, _world.Player) ? Camera.PresentationZoom : 1f;

    private Vector2 ClassicDragonAnchor(Mobile mobile)
    {
        Vector3 position = NativeDragonPosition(mobile);
        Vector2 delta = DragonFlightScreenDelta(mobile);
        return new Vector2((position.X - position.Y) * 22 - _offset.X,
            (position.X + position.Y) * 22 - position.Z * 4 - _offset.Y) + delta;
    }

    internal Point DragonSpriteSelectionPointer(Mobile mobile, Point mouse)
    {
        float size = LocalDragonSize(mobile);
        if (size == 1f || SkaraCameraRotated)
            return mouse;
        var anchor = ClassicDragonAnchor(mobile);
        var point = anchor + (new Vector2(mouse.X, mouse.Y) - anchor) / size;
        return new Point((int)MathF.Round(point.X), (int)MathF.Round(point.Y));
    }

    private static Vector3 NativeDragonPosition(Mobile mobile) =>
        new(mobile.X + (mobile.Offset.X + mobile.Offset.Y) / 44f,
            mobile.Y + (mobile.Offset.Y - mobile.Offset.X) / 44f,
            mobile.Z + mobile.Offset.Z / 4f);

    private Vector3 DragonPosition(Mobile mobile, DragonFlightState state) =>
        state.IsFlightPose ? state.Position(Environment.TickCount64) : NativeDragonPosition(mobile);

    internal Vector2 DragonFlightScreenDelta(Mobile mobile)
    {
        if (SkaraCameraRotated || FlightState(mobile) is not { IsFlightPose: true } state)
            return Vector2.Zero;
        var delta = DragonPosition(mobile, state) - NativeDragonPosition(mobile);
        return new Vector2((delta.X - delta.Y) * 22, (delta.X + delta.Y) * 22 - delta.Z * 4);
    }

    private Vector3 DragonLabPosition(Vector3 position) => new(
        position.X - _skaraExhibitLayout.Origin[0],
        (position.Z - _skaraExhibitLayout.Origin[2]) / LabLayout.HeightScale,
        position.Y - _skaraExhibitLayout.Origin[1]);

    private Vector3 DragonFlightLabDelta(Mobile mobile)
    {
        if (FlightState(mobile) is not { IsFlightPose: true } state)
            return Vector3.Zero;
        var delta = DragonPosition(mobile, state) - NativeDragonPosition(mobile);
        return new Vector3(delta.X, delta.Z / LabLayout.HeightScale, delta.Y);
    }

    internal bool TryDrawWorldDragon(UltimaBatcher2D batcher, Mobile mobile, Vector2 anchor, out Vector3 saddle)
    {
        saddle = default;
        var state = FlightState(mobile);
        if (!WorldModelsActive || state == null || mobile.IsDead || mobile.IsHidden ||
            (_world.Player.IsDead && ProfileManager.CurrentProfile.EnableBlackWhiteEffect))
            return false;

        var device = batcher.GraphicsDevice;
        if (!_dragonLoadAttempted)
        {
            _dragonLoadAttempted = true;
            try
            {
                string data = Path.Combine(AppContext.BaseDirectory, "Data");
                _dragonModel = new DragonWorldModel(device, Path.Combine(data, "WorldModels", DragonWorldModel.AssetFolder),
                    Path.Combine(data, "SkaraHybridLab"));
                _selectionDirty = true;
            }
            catch (Exception error)
            {
                Log.Warn($"Dragon world model unavailable, using sprites: {error.Message}");
            }
        }

        var position = DragonPosition(mobile, state);
        var viewport = device.Viewport;
        var placement = _dragonModel?.Placement(state.IsFlightPose ? state.Direction : (byte)mobile.Direction, !SkaraCameraRotated) ?? Matrix.Identity;
        Matrix camera;
        if (SkaraCameraRotated)
        {
            Vector3 feet = DragonLabPosition(position);
            placement *= Matrix.CreateTranslation(feet);
            camera = _skaraProjection.WithPivotScale(feet, LocalDragonSize(mobile));
        }
        else
        {
            camera = ClassicDragonProjection.At(anchor,
                RenderDepth.At(position.X + position.Y, position.Z) + RenderDepth.Mobile, LocalDragonSize(mobile)) *
                _worldRtMatrix * Matrix.CreateOrthographicOffCenter(0, viewport.Width, viewport.Height, 0, -RenderDepth.FarPlane, 0);
        }

        bool compensateMarker = !SkaraCameraRotated && LocalDragonSize(mobile) != 1f;
        if (compensateMarker)
            batcher.SetSpritePlane(Vector2.Zero, 0);
        DrawDragonGroundMarker(batcher, state, position, anchor, _dragonModel, LocalDragonSize(mobile));
        if (compensateMarker)
            batcher.SetSpritePlane(ClassicDragonAnchor(mobile), 0, LocalDragonSize(mobile));
        if (_dragonModel == null)
            return false;

        batcher.FlushBatch();
        var blend = device.BlendState;
        var depth = device.DepthStencilState;
        var rasterizer = device.RasterizerState;
        try
        {
            long now = Environment.TickCount64;
            var socket = _dragonModel.Draw(camera, placement, state.Phase, mobile.IsWalking,
                state.IsFlightPose ? state.Age(now) : (now % 80000) / 1000f, LightingPreview,
                state.Gesture, state.GestureAge(now));
            float gestureAge = state.GestureAge(now);
            if (_dragonModel.FireActive(state.Phase, state.Gesture, gestureAge, out float fireStart, out float fireEnd))
            {
                var origin = SkaraViewportCamera.TransformPoint(_dragonModel.FirePosition, camera);
                var tip = SkaraViewportCamera.TransformPoint(
                    _dragonModel.FirePosition + _dragonModel.FireDirection * .8f, camera);
                Vector2 Screen(Vector3 clip) => new((clip.X + 1) * viewport.Width / 2,
                    (1 - clip.Y) * viewport.Height / 2);
                Vector2 muzzle = Screen(origin), destination = Screen(tip);
                if (SkaraCameraRotated)
                {
                    muzzle /= _worldRasterScale;
                    destination /= _worldRasterScale;
                }
                else
                {
                    var inverse = Matrix.Invert(_worldRtMatrix);
                    var p = Vector3.Transform(new Vector3(muzzle, 0), inverse);
                    var q = Vector3.Transform(new Vector3(destination, 0), inverse);
                    muzzle = new Vector2(p.X, p.Y);
                    destination = new Vector2(q.X, q.Y);
                }
                batcher.SetSpritePlane(Vector2.Zero, 0);
                DragonFireParticles.Draw(batcher, muzzle, destination - muzzle, gestureAge,
                    fireStart, fireEnd, (1 - origin.Z) * RenderDepth.FarPlane);
                if (SkaraCameraRotated)
                {
                    var feet = DragonLabPosition(position);
                    var (scale, slope) = _skaraProjection.SpritePlane(feet, _skaraProjection.Project(feet));
                    batcher.SetSpritePlane(anchor, slope, scale * LocalDragonSize(mobile));
                }
                else if (compensateMarker)
                    batcher.SetSpritePlane(ClassicDragonAnchor(mobile), 0, LocalDragonSize(mobile));
            }
            if (state.Rider != 0)
            {
                var clip = SkaraViewportCamera.TransformPoint(socket, camera);
                Vector2 target = new((clip.X + 1) * viewport.Width / 2, (1 - clip.Y) * viewport.Height / 2);
                Vector2 saddleOffset;
                if (SkaraCameraRotated)
                {
                    var feet = DragonLabPosition(position);
                    var (scale, _) = _skaraProjection.SpritePlane(feet, _skaraProjection.Project(feet));
                    saddleOffset = (target / _worldRasterScale - anchor) / (scale * LocalDragonSize(mobile));
                }
                else
                {
                    var local = Vector3.Transform(new Vector3(target, 0), Matrix.Invert(_worldRtMatrix));
                    saddleOffset = (new Vector2(local.X, local.Y) - anchor) / LocalDragonSize(mobile);
                }

                saddle = new Vector3(saddleOffset, (1 - clip.Z) * RenderDepth.FarPlane);
            }
            return true;
        }
        catch (Exception error)
        {
            Log.Warn($"Dragon world model draw failed, using sprites: {error.Message}");
            _dragonModel.Dispose();
            _dragonModel = null;
            _selectionDirty = true;
            return false;
        }
        finally
        {
            device.BlendState = blend;
            device.DepthStencilState = depth;
            device.RasterizerState = rasterizer;
        }
    }

    private void DrawDragonGroundMarker(UltimaBatcher2D batcher, DragonFlightState state, Vector3 position,
        Vector2 anchor, DragonWorldModel model, float riderScale)
    {
        int x = (int)MathF.Round(position.X), y = (int)MathF.Round(position.Y);
        if (x < 0 || y < 0)
            return;
        GameObject tile = _world.Map.GetTile(x, y, load: false);
        while (tile != null && tile is not Land)
            tile = tile.TNext;
        if (tile is not Land land)
            return;

        float groundZ = state.IsAboveSurface ? (land.IsStretched ? land.AverageZ : land.Z) : position.Z;
        Vector2 ground = anchor + new Vector2(0, (position.Z - groundZ) * 4);
        float groundDepth = RenderDepth.At(position.X + position.Y, groundZ) + RenderDepth.SurfaceOverlay;
        if (SkaraCameraRotated)
        {
            var projection = _skaraProjection.Project(DragonLabPosition(new Vector3(position.X, position.Y, groundZ)));
            ground = new Vector2(projection.X, projection.Y) / _worldRasterScale;
            groundDepth = projection.Z + .02f;
        }

        if (SkaraCameraRotated)
            batcher.SetSpritePlane(Vector2.Zero, 0);
        if (model != null && model.CastsShadow && ProfileManager.CurrentProfile.ShadowsEnabled)
        {
            var size = model.ShadowSize(state.IsAboveSurface);
            batcher.Draw(model.GroundShadow, new Rectangle((int)(ground.X - size.X / 2),
                (int)(ground.Y - size.Y / 2), size.X, size.Y), new Vector3(0, 0, 1), groundDepth);
        }

        float height = ground.Y - anchor.Y;
        if (state.IsAboveSurface && height > 1)
        {
            var dash = SolidColorTextureCache.GetTexture(new Color(72, 230, 103, 255));
            for (int offset = 5; offset < height; offset += 10)
            {
                float fraction = offset / height;
                int dashX = (int)MathF.Round(MathHelper.Lerp(anchor.X, ground.X, fraction));
                batcher.Draw(dash, new Rectangle(dashX, (int)anchor.Y + offset, 2, Math.Min(5, (int)MathF.Ceiling(height - offset))),
                    new Vector3(0, 0, 1), RenderDepth.Top);
            }
        }

        if (SkaraCameraRotated)
        {
            var feet = DragonLabPosition(position);
            var (scale, slope) = _skaraProjection.SpritePlane(feet, _skaraProjection.Project(feet));
            batcher.SetSpritePlane(anchor, slope, scale * riderScale);
        }
    }

    internal bool HitWorldDragon(Mobile mobile, Point mouse)
    {
        if (_dragonModel == null || mobile.IsDead || mobile.IsHidden ||
            (_world.Player.IsDead && ProfileManager.CurrentProfile.EnableBlackWhiteEffect) ||
            FlightState(mobile) is not { } state)
            return false;
        var bounds = _dragonModel.Bounds(state.IsFlightPose);
        var placement = _dragonModel.Placement(state.IsFlightPose ? state.Direction : (byte)mobile.Direction, !SkaraCameraRotated);
        var position = DragonPosition(mobile, state);
        var anchor = new Vector2((position.X - position.Y) * 22 - _offset.X,
            (position.X + position.Y) * 22 - position.Z * 4 - _offset.Y);
        var classicProjection = ClassicDragonProjection.At(anchor, 0, LocalDragonSize(mobile));
        Vector2 min = new(float.PositiveInfinity), max = new(float.NegativeInfinity);
        foreach (var corner in bounds.GetCorners())
        {
            var world = Vector3.Transform(_dragonModel.ModelVector(corner), placement);
            Vector2 point;
            if (SkaraCameraRotated)
            {
                var feet = DragonLabPosition(position);
                var rotated = _skaraProjection.Project(world + feet);
                var pivot = _skaraProjection.Project(feet);
                point = new Vector2(
                    pivot.X + (rotated.X - pivot.X) * LocalDragonSize(mobile),
                    pivot.Y + (rotated.Y - pivot.Y) * LocalDragonSize(mobile)) / _worldRasterScale;
            }
            else
            {
                var projected = Vector3.Transform(world, classicProjection);
                point = new Vector2(projected.X, projected.Y);
            }
            min = Vector2.Min(min, point);
            max = Vector2.Max(max, point);
        }
        return mouse.X >= min.X && mouse.Y >= min.Y && mouse.X <= max.X && mouse.Y <= max.Y;
    }
}
