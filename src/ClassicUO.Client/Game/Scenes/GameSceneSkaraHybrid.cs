// SPDX-License-Identifier: BSD-2-Clause

using System;
using System.IO;
using System.Collections.Generic;
using ClassicUO.Assets;
using ClassicUO.Game.Data;
using ClassicUO.Configuration;
using ClassicUO.Game.GameObjects;
using ClassicUO.Game.SkaraHybridLab;
using ClassicUO.Game.Managers;
using ClassicUO.Input;
using ClassicUO.Renderer;
using ClassicUO.Utility;
using MathHelper = Microsoft.Xna.Framework.MathHelper;
using ClassicUO.Utility.Logging;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace ClassicUO.Game.Scenes;

public partial class GameScene
{
    private static readonly string SkaraExhibitFolder = Path.Combine(AppContext.BaseDirectory, "Data", "SkaraHybridLab");
    private LabLayout _skaraExhibitLayout;
    private SkaraHybridExhibit _skaraExhibit;
    private SkaraHouseModel _skaraHouse;
    private bool _skaraHouseUnavailable;
    private bool _skaraExhibitUnavailable;
    private SkaraCameraGump _skaraCamera;
    private SkaraHouseToggleGump _skaraHouseToggle;
    private SkaraOrbitLight _skaraLamp;
    private double? _skaraSwingStarted;
    private const int SkaraSwingMilliseconds = 850;
    private float _skaraOrbitDistance = 2.2f, _skaraOrbitHeight = 3.1f;
    private bool _skaraOrbitLight = true, _skaraGroundOnly;
    private Vector4 _skaraSpriteLamp;
    private Vector2 _skaraLampTile;
    private bool _useRotatedSkaraCamera;
    private bool _skaraWeakPerspective;
    private bool _skaraProjectionReady;
    private float _skaraYaw = SkaraCameraGump.DefaultYaw, _skaraPitch = SkaraCameraGump.DefaultPitch;
    private SkaraViewportCamera _skaraProjection;
    private bool _skaraOrbitPressed;
    private Point _skaraOrbitMouse;
    private Vector3 _skaraOrbitPivot, _skaraFocusOffset;
    internal bool SkaraCameraRotated => _useRotatedSkaraCamera && _skaraExhibit != null;
    internal int SkaraCameraDirectionOffset => SkaraCameraRotated
        ? (int)MathF.Round(MathHelper.WrapAngle(_skaraYaw - SkaraCameraGump.DefaultYaw) / MathHelper.PiOver4)
        : 0;

    private void PrepareSkaraExhibit(UltimaBatcher2D batcher)
    {
        var profile = ProfileManager.CurrentProfile;
        if (!WorldModelsActive && !Bootstrap.EnableSkaraHybridExhibit)
        {
            if (_skaraExhibit != null)
            {
                DisposeSkaraExhibit();
                _selectionDirty = true;
            }
            return;
        }

        if (Bootstrap.EnableSkaraHybridExhibit)
            UpdateSkaraHouseToggle();
        if (_skaraExhibitUnavailable)
            return;

        try
        {
            if (_world.MapIndex != 0)
            {
                DisposeSkaraExhibit();
                return;
            }

            _skaraExhibitLayout ??= LabLayout.Read(SkaraExhibitFolder);
            if (!InSkaraHybridArea(_world.ClientViewRange))
            {
                if (_skaraExhibit != null)
                {
                    DisposeSkaraExhibit();
                    _selectionDirty = true;
                }
                return;
            }

            if (_skaraExhibit == null)
            {
                _skaraExhibit = new SkaraHybridExhibit(_world, _skaraExhibitLayout);
                _skaraExhibit.Load(batcher, SkaraExhibitFolder, SkaraSample.Hd);
                Log.Info("Skara hybrid exhibit loaded in the game world.");
            }
            bool houseNear = SkaraHouseModel.Near(_world.MapIndex, _world.Player.X, _world.Player.Y,
                _world.ClientViewRange);
            if (houseNear && (WorldModelsActive || profile.SkaraHouseThreeD) &&
                _skaraHouse == null && !_skaraHouseUnavailable)
            {
                try
                {
                    _skaraHouse = new SkaraHouseModel(batcher.GraphicsDevice, _skaraExhibitLayout, SkaraExhibitFolder);
                    Log.Info("Skara 3D house loaded at its original map location.");
                }
                catch (Exception houseError)
                {
                    _skaraHouseUnavailable = true;
                    ProfileManager.CurrentProfile.SkaraHouseThreeD = false;
                    _skaraHouseToggle?.SetThreeD(false);
                    Log.Error($"Skara 3D house unavailable; using original sprites: {houseError}");
                }
            }
            else if (!houseNear && _skaraHouse != null)
            {
                _skaraHouse.Dispose();
                _skaraHouse = null;
            }
            _skaraExhibit.PrepareShadows(LightingPreview, ProfileManager.CurrentProfile.ShadowsEnabled, !_noDrawRoofs);
            if (_skaraHouse != null && ActiveSkaraHouseMode != SkaraHouseView.Inactive)
                _skaraHouse.PrepareShadows(LightingPreview, ProfileManager.CurrentProfile.ShadowsEnabled,
                    ActiveSkaraHouseMode);
            if (Bootstrap.EnableSkaraHybridExhibit) UpdateSkaraCamera();
        }
        catch (Exception error)
        {
            DisableSkaraExhibit(error);
        }
    }

    private void UpdateSkaraHouseToggle()
    {
        if (_skaraHouseToggle is null or { IsDisposed: true })
        {
            _skaraHouseToggle = new SkaraHouseToggleGump(_world, () =>
            {
                var profile = ProfileManager.CurrentProfile;
                profile.SkaraHouseThreeD = !profile.SkaraHouseThreeD;
                if (!profile.SkaraHouseThreeD)
                {
                    _skaraHouse?.Dispose();
                    _skaraHouse = null;
                }
                _selectionDirty = true;
                _skaraHouseToggle?.SetThreeD(profile.SkaraHouseThreeD);
            });
            UIManager.Add(_skaraHouseToggle);
        }
        _skaraHouseToggle.SetThreeD(ProfileManager.CurrentProfile.SkaraHouseThreeD);
        _skaraHouseToggle.X = Math.Max(Camera.Bounds.Left, Camera.Bounds.Right - SkaraHouseToggleGump.ButtonWidth - 10);
        _skaraHouseToggle.Y = Camera.Bounds.Top + 10;
    }

    private void DisposeSkaraHouseToggle()
    {
        _skaraHouseToggle?.Dispose();
        _skaraHouseToggle = null;
    }

    private void UpdateSkaraCamera()
    {
        if (!InSkaraHybridArea())
        {
            DisposeSkaraCamera();
            return;
        }

        if (_skaraCamera is null or { IsDisposed: true })
        {
            _skaraCamera = new SkaraCameraGump(_world, ChangeSkaraCamera);
            _skaraCamera.SetWorldToggles(_skaraOrbitLight, _skaraGroundOnly);
            UIManager.Add(_skaraCamera);
        }
        _skaraCamera.X = Math.Max(Camera.Bounds.Left, Camera.Bounds.Right - SkaraCameraGump.ToolbarWidth - 10);
        _skaraCamera.Y = Camera.Bounds.Top + 40;
    }

    private void ChangeSkaraCamera(int command)
    {
        if (command is SkaraCameraGump.OrbitLightButton or SkaraCameraGump.GroundOnlyButton)
        {
            if (command == SkaraCameraGump.OrbitLightButton)
                _skaraOrbitLight = !_skaraOrbitLight;
            else
            {
                _skaraGroundOnly = !_skaraGroundOnly;
                ClearSkaraCameraSelection();
            }
            _skaraCamera.SetWorldToggles(_skaraOrbitLight, _skaraGroundOnly);
            return;
        }
        if (command >= SkaraCameraGump.OrbitHeightBase)
        {
            _skaraOrbitHeight = Math.Clamp((command - SkaraCameraGump.OrbitHeightBase) / 10f, 1f, 7f);
            return;
        }
        if (command >= SkaraCameraGump.OrbitDistanceBase)
        {
            _skaraOrbitDistance = Math.Clamp((command - SkaraCameraGump.OrbitDistanceBase) / 10f, .8f, 5f);
            return;
        }
        if (command == SkaraCameraGump.SwingButton)
        {
            _skaraSwingStarted = Time.Ticks;
            return;
        }
        if (command == SkaraCameraGump.ProjectionButton)
        {
            if (!SkaraCameraRotated)
            {
                Vector3 focus = _skaraExhibit.CameraFocus;
                _skaraFocusOffset = ClassicSkaraPivot(focus) - focus;
                _useRotatedSkaraCamera = true;
            }
            _skaraWeakPerspective = !_skaraWeakPerspective;
            _skaraCamera?.SetProjection(_skaraWeakPerspective);
            _skaraProjectionReady = false;
            ClearSkaraCameraSelection();
            return;
        }
        _useRotatedSkaraCamera = _skaraProjectionReady = _skaraOrbitPressed = false;
        _skaraFocusOffset = Vector3.Zero;
        _skaraYaw = SkaraCameraGump.DefaultYaw;
        _skaraPitch = SkaraCameraGump.DefaultPitch;
        ClearSkaraCameraSelection();
    }

    internal bool WantsSkaraOrbit => _skaraCamera is { IsDisposed: false } && UIManager.IsMouseOverWorld &&
        OrbitModifierHeld && !Client.Game.UO.GameCursor.ItemHold.Enabled && !_world.TargetManager.IsTargeting &&
        _world.CustomHouseManager == null;

    private static bool OrbitModifierHeld => (SDL3.SDL.SDL_GetModState() & SDL3.SDL.SDL_Keymod.SDL_KMOD_ALT) != 0;

    private bool BeginSkaraOrbit()
    {
        if (!WantsSkaraOrbit)
            return false;
        Vector3 focus = _skaraExhibit.CameraFocus;
        _skaraOrbitPivot = SkaraCameraRotated ? focus + _skaraFocusOffset : ClassicSkaraPivot(focus);
        _skaraOrbitMouse = Mouse.Position;
        _skaraOrbitPressed = true;
        Mouse.CancelDoubleClick = true;
        UIManager.RestoreSystemChatFocus();
        return true;
    }

    private Vector3 ClassicSkaraPivot(Vector3 fallback)
    {
        if (_worldRenderTarget == null || _worldSrcRect.IsEmpty)
            return fallback;
        // Find the world point on the player's ground plane that projects to the
        // center of the viewport. Inverting a screen-depth ray here is unstable:
        // UO depth spans many orders more than a tile and can put the pivot far
        // outside Skara after a small mouse drag.
        var projection = _skaraExhibitLayout.GameProjection(_offset) * _worldRtMatrix;
        var projected = Vector3.Transform(fallback, projection);
        var xAxis = Vector3.Transform(fallback + Vector3.UnitX, projection) - projected;
        var zAxis = Vector3.Transform(fallback + Vector3.UnitZ, projection) - projected;
        float determinant = xAxis.X * zAxis.Y - xAxis.Y * zAxis.X;
        if (Math.Abs(determinant) < .001f)
            return fallback;
        Point center = _worldSrcRect.Center;
        float dx = center.X - projected.X, dy = center.Y - projected.Y;
        float x = (dx * zAxis.Y - dy * zAxis.X) / determinant;
        float z = (xAxis.X * dy - xAxis.Y * dx) / determinant;
        return float.IsFinite(x) && float.IsFinite(z) && Math.Abs(x) < 32 && Math.Abs(z) < 32
            ? fallback + new Vector3(x, 0, z)
            : fallback;
    }

    private bool DragSkaraOrbit()
    {
        if (!_skaraOrbitPressed)
            return false;
        Point position = Mouse.Position;
        Point delta = position - _skaraOrbitMouse;
        _skaraOrbitMouse = position;
        if (OrbitModifierHeld && delta != Point.Zero)
        {
            if (!SkaraCameraRotated)
                ClearSkaraCameraSelection();
            _useRotatedSkaraCamera = true;
            var angles = SkaraViewportCamera.DragAngles(_skaraYaw, _skaraPitch, delta);
            _skaraYaw = angles.X;
            _skaraPitch = angles.Y;
            _skaraFocusOffset = _skaraOrbitPivot - _skaraExhibit.CameraFocus;
        }
        return true;
    }

    private void ClearSkaraCameraSelection()
    {
        SelectedObject.Object = null;
        SelectedObject.LastLeftDownObject = null;
        _skaraLamp?.BeginWorldFrame();
        _isSelectionActive = false;
        _selectionDirty = true;
    }

    internal void CaptureSkaraOrbitShadow(Mobile player, byte facing, byte nativeGroup, byte nativeFrame)
    {
        if (player != _world.Player || _skaraLamp == null || !ProfileManager.CurrentProfile.ShadowsEnabled)
            return;

        float phase = SkaraSwingPhase(player);
        _skaraLamp.CaptureOrbitShadow(player, facing, phase >= 0
            ? (byte)PeopleAnimationGroup.AttackOnehanded : nativeGroup, nativeFrame, phase);
    }

    private void PrepareSkaraOrbitLight(UltimaBatcher2D batcher, Matrix worldMatrix, bool rotated)
    {
        if (!_skaraOrbitLight || _skaraCamera == null || _world.Player.IsDead || _world.Player.IsHidden)
            return;

        try
        {
            _skaraLamp ??= new SkaraOrbitLight(batcher.GraphicsDevice);
            _skaraLamp.SetOrbit(_skaraOrbitDistance, _skaraOrbitHeight);
            var viewport = batcher.GraphicsDevice.Viewport;
            Matrix classicProjection = _skaraExhibitLayout.GameProjection(_offset);
            Matrix clip = rotated ? _skaraProjection.Projection : classicProjection * worldMatrix *
                Matrix.CreateOrthographicOffCenter(0, viewport.Width, viewport.Height, 0, -RenderDepth.FarPlane, 0);
            if (!_skaraLamp.PrepareOrbitLight(_skaraExhibit.SpriteFeet(_world.Player), clip, out var lamp))
                return;

            Vector3 pixels = rotated ? _skaraProjection.Project(lamp) / _worldRasterScale
                : Vector3.Transform(lamp, classicProjection);
            _skaraSpriteLamp = new Vector4(pixels.X, pixels.Y,
                lamp.Y * LabLayout.PixelsPerHeight + _skaraExhibitLayout.Origin[2] * 4, -2.4f);
            _skaraLampTile = new Vector2(lamp.X + _skaraExhibitLayout.Origin[0], lamp.Z + _skaraExhibitLayout.Origin[1]);
        }
        catch (Exception error)
        {
            Log.Error($"Skara orbit light unavailable: {error}");
            _skaraLamp?.DisableOrbitLight();
        }
    }

    private bool HasSkaraSpriteLight(GameObject obj) => _skaraSpriteLamp.W != 0 &&
        Vector2.DistanceSquared(new Vector2(obj.X, obj.Y), _skaraLampTile) <= 144;

    private Vector4 SkaraSpriteLight(GameObject obj)
    {
        if (!SkaraCameraRotated)
            return _skaraSpriteLamp;

        // The 2D material shader takes isometric XY offsets even in a rotated view.
        // Rebase those offsets at the projected origin of each sprite.
        Vector3 feet = _skaraExhibit.SpriteFeet(obj);
        Vector3 anchor = _skaraProjection.Project(feet) / _worldRasterScale;
        float dx = _skaraLampTile.X - _skaraExhibitLayout.Origin[0] - feet.X;
        float dy = _skaraLampTile.Y - _skaraExhibitLayout.Origin[1] - feet.Z;
        float height = _skaraSpriteLamp.Z - obj.Z * 4f;
        return new Vector4(anchor.X + (dx - dy) * LabLayout.PixelsPerTile,
            anchor.Y + (dx + dy) * LabLayout.PixelsPerTile - height, _skaraSpriteLamp.Z, _skaraSpriteLamp.W);
    }

    private float SkaraSwingPhase(Mobile player)
    {
        if (_skaraCamera == null || player != _world.Player || player.IsDead || !_skaraSwingStarted.HasValue)
            return -1f;
        double elapsed = Time.Ticks - _skaraSwingStarted.Value;
        if (elapsed < 0 || elapsed >= SkaraSwingMilliseconds)
        {
            _skaraSwingStarted = null;
            return -1f;
        }
        return (float)(elapsed / SkaraSwingMilliseconds);
    }

    internal bool TryGetSkaraSwingAnimation(Mobile player, ushort graphic, byte direction,
        out byte group, out byte frame)
    {
        group = frame = 0;
        float phase = SkaraSwingPhase(player);
        if (phase < 0)
            return false;
        group = (byte)PeopleAnimationGroup.AttackOnehanded;
        var frames = Client.Game.UO.Animations.GetAnimationFrames(graphic, group, direction, out _, out _);
        if (frames.IsEmpty)
            return false;
        frame = SkaraOrbitLight.FrameAtPhase(phase, frames.Length);
        return true;
    }

    private void DrawSkaraCharacterLight(UltimaBatcher2D batcher)
    {
        if (_skaraExhibit == null || _skaraLamp == null || _skaraSpriteLamp.W == 0)
            return;

        try
        {
            _skaraLamp.DrawOrbitLight(batcher, _skaraExhibit, _skaraHouse,
                ActiveSkaraHouseMode, !_noDrawRoofs, ProfileManager.CurrentProfile.ShadowsEnabled);
        }
        catch (Exception error)
        {
            Log.Error($"Skara character light disabled: {error}");
            _skaraLamp.DisableOrbitLight();
        }
    }

    internal bool HasSkaraPlayerShadow(Mobile owner) =>
        owner == _world.Player && ProfileManager.CurrentProfile.ShadowsEnabled && _skaraLamp?.HasOrbitShadow == true;

    internal void AddSkaraEquipmentShadow(Mobile owner, ushort graphic, byte action)
    {
        if (owner == _world.Player && ProfileManager.CurrentProfile.ShadowsEnabled)
            _skaraLamp?.AddEquipmentShadow(graphic, action);
    }

    private void DrawRotatedSkaraWorld(UltimaBatcher2D batcher)
    {
        var viewport = batcher.GraphicsDevice.Viewport;
        Vector3 focus = _skaraOrbitPressed ? _skaraOrbitPivot : _skaraExhibit.CameraFocus + _skaraFocusOffset;
        if (!_skaraOrbitPressed)
            focus += DragonFlightLabDelta(_world.Player);
        _skaraProjection = new SkaraViewportCamera(focus, _skaraYaw, _skaraPitch,
            viewport.Width, viewport.Height, _worldRasterScale, _skaraWeakPerspective);
        _skaraProjectionReady = true;
        PrepareSkaraOrbitLight(batcher, Matrix.Identity, rotated: true);
        _skaraExhibit.DrawRotated(_skaraProjection.Projection, !_noDrawRoofs);
        if (_skaraHouse != null && ActiveSkaraHouseMode != SkaraHouseView.Inactive)
            _skaraHouse.DrawRotated(_skaraProjection.Projection, ActiveSkaraHouseMode);

        var oldMouse = SelectedObject.TranslatedMousePositionByViewport;
        var mouse = SkaraViewportPixel(Mouse.Position) / _worldRasterScale;
        GameObject selected = null;
        float selectedDepth = float.MinValue;
        try
        {
            DrawSprites(_renderListStatics, DepthStencilState.Default);
            DrawSprites(_renderListAnimations, DepthStencilState.Default);
            DrawSprites(_renderListEffects, DepthStencilState.Default);
            DrawSprites(_renderListTransparentObjects, DepthStencilState.DepthRead);
            DrawSkaraNativeOrbitShadow(batcher);
        }
        finally
        {
            SelectedObject.TranslatedMousePositionByViewport = oldMouse;
            batcher.SetSpritePlane(Vector2.Zero, 0);
        }
        SelectedObject.Object = selected;

        void DrawSprites(List<GameObject> list, DepthStencilState stencil)
        {
            batcher.SetStencil(stencil);
            var currentStencil = stencil;
            bool markOrbit = MarkSkaraShadowReceivers;
            foreach (var obj in list)
            {
                if (obj is Land || (obj.Z > _maxGroundZ && !ForceSkaraHouseSprite(obj) && !IsFlyingDragon(obj)) ||
                    !obj.AllowedToDraw || _skaraExhibit.IsLakeUnderlay(obj) ||
                    HideSkaraWorldSprite(obj))
                    continue;
                var feet = _skaraExhibit.SpriteFeet(obj);
                if (obj is Mobile mobile)
                    feet += DragonFlightLabDelta(mobile);
                var location = _skaraProjection.Project(feet);
                if ((_skaraProjection.Perspective && !(location.Z > 0 && location.Z < RenderDepth.FarPlane)) ||
                    location.X < -200 || location.X > viewport.Width + 200 ||
                    location.Y < -170 || location.Y > viewport.Height + 280)
                    continue;
                var anchor = new Vector2(location.X, location.Y) / _worldRasterScale;
                int x = (int)(anchor.X - obj.Offset.X) - 22;
                int y = (int)(anchor.Y - obj.Offset.Y + obj.Offset.Z) - 22;
                if (obj == _world.Player)
                    y += SkaraExhibitVisualLift;

                var (scale, depthSlope) = _skaraProjection.SpritePlane(feet, location);
                scale *= LocalDragonSize(obj);
                if (markOrbit)
                    SetSkaraReceiverStencil(batcher, stencil, obj, ref currentStencil);
                batcher.SetSpritePlane(anchor, depthSlope, scale);
                if (obj.Draw(batcher, x, y, location.Z))
                    RenderedObjectsCount++;

                float mouseDepth = location.Z + (mouse.Y - anchor.Y) * depthSlope;
                if (UIManager.IsMouseOverWorld && mouseDepth > selectedDepth &&
                    obj is Static or Multi or Mobile or Item)
                {
                    var spriteMouse = anchor + (mouse - anchor) / scale;
                    SelectedObject.TranslatedMousePositionByViewport = new Point(
                        (int)spriteMouse.X + obj.RealScreenPosition.X - x, (int)spriteMouse.Y + obj.RealScreenPosition.Y - y);
                    if ((obj is Mobile candidate && HitWorldDragon(candidate, new Point((int)mouse.X, (int)mouse.Y))) ||
                        obj.CheckMouseSelection())
                    {
                        selected = obj;
                        selectedDepth = mouseDepth;
                    }
                }
            }
        }
    }

    private Vector2 SkaraViewportPixel(Point mouse) => new(
        _worldSrcRect.X + (mouse.X - Camera.Bounds.X) * _worldSrcRect.Width / (float)Math.Max(Camera.Bounds.Width, 1),
        _worldSrcRect.Y + (mouse.Y - Camera.Bounds.Y) * _worldSrcRect.Height / (float)Math.Max(Camera.Bounds.Height, 1));

    private Vector3? PickSkaraViewportGround(float maxHeight = float.PositiveInfinity)
    {
        if (!_skaraProjectionReady)
            return null;
        var ray = _skaraProjection.Ray(SkaraViewportPixel(Mouse.Position));
        return _skaraExhibit.FindVisibleGround(ray.Start, ray.Direction, ray.Length, maxHeight);
    }

    private Direction? SkaraMouseWalkDirection()
    {
        if (!SkaraCameraRotated || !_skaraProjectionReady)
            return null;
        var ray = _skaraProjection.Ray(SkaraViewportPixel(Mouse.Position));
        var feet = _skaraExhibit.SpriteFeet(_world.Player);
        var delta = ray.Start + ray.Direction * ((feet.Y - ray.Start.Y) / ray.Direction.Y) - feet;
        if (delta.X * delta.X + delta.Z * delta.Z < .025f)
            return Direction.NONE;
        return (Direction)(((int)MathF.Round(MathF.Atan2(delta.X, -delta.Z) * 4 / MathF.PI) + 8) % 8);
    }

    private void DrawSkaraExhibit(UltimaBatcher2D batcher, Matrix worldMatrix)
    {
        if (_skaraExhibit == null)
            return;

        batcher.FlushBatch();
        try
        {
            _skaraExhibit.Draw(_offset, worldMatrix, !_noDrawRoofs);
            if (_skaraHouse != null && ActiveSkaraHouseMode != SkaraHouseView.Inactive)
                _skaraHouse.Draw(_offset, worldMatrix, ActiveSkaraHouseMode);
        }
        catch (Exception error)
        {
            DisableSkaraExhibit(error);
        }
    }

    private void QueueSkaraExhibitGroundShadow()
    {
        if (_skaraExhibit == null || LightingPreview.ShadowOpacity <= 0 ||
            !ProfileManager.CurrentProfile.ShadowsStatics)
            return;

        var pillar = _skaraExhibitLayout.Pillar;
        if (pillar == null)
            return;

        var anchor = pillar.Anchor;
        var foot = anchor - Vector3.Up * (pillar.Dimensions.Y / 2);
        var tile = new LightCell(_skaraExhibitLayout.Origin[0] + (int)MathF.Round(foot.X),
            _skaraExhibitLayout.Origin[1] + (int)MathF.Round(foot.Z));
        int baseZ = _skaraExhibitLayout.Origin[2] + (int)MathF.Round(foot.Y * LabLayout.HeightScale);
        int topZ = baseZ + (int)MathF.Round(pillar.Dimensions.Y * LabLayout.HeightScale);
        var projected = Vector3.Transform(foot, _skaraExhibitLayout.GameProjection(_offset));

        if (!_buildingShadowColumns.TryGetValue(tile, out var column) || column.TopZ < topZ)
            _buildingShadowColumns[tile] = new BuildingColumn(new Vector2(projected.X, projected.Y), baseZ, topZ);
    }

    private void UpdateSkaraExhibit()
    {
        if (_skaraExhibit == null)
            return;

        if (!InSkaraHybridArea(_world.ClientViewRange))
        {
            DisposeSkaraExhibit();
            return;
        }

        try
        {
            _skaraExhibit.Update(Time.Delta);
        }
        catch (Exception error)
        {
            DisableSkaraExhibit(error);
        }
    }

    private bool TryWalkToSkaraGround(Land land)
    {
        if (_skaraExhibit == null || !InSkaraHybridArea() ||
            _rightMousePressed || _world.CustomHouseManager != null || Keyboard.Shift || Keyboard.Ctrl || Keyboard.Alt)
            return false;

        var mouse = SelectedObject.TranslatedMousePositionByViewport;
        var projected = new Vector2(mouse.X, mouse.Y);
        bool groundFloor = _world.Player.Z < 25;
        float maxHeight = groundFloor ? 2.8f : float.PositiveInfinity;
        var ground = SkaraCameraRotated ? PickSkaraViewportGround(maxHeight) :
            _skaraExhibit.PickWalkableSurface(projected, _offset, maxHeight);
        if (ground is Vector3 hit)
        {
            var surface = new Point((int)MathF.Round(hit.X) + _skaraExhibitLayout.Origin[0],
                (int)MathF.Round(hit.Z) + _skaraExhibitLayout.Origin[1]);
            if (_skaraExhibitLayout.ContainsExperiment(_world.MapIndex, surface.X, surface.Y) &&
                !_skaraExhibit.CoversLakeTile(surface.X, surface.Y))
            {
                _world.Map.GetMapZ(surface.X, surface.Y, out sbyte mapZ, out _);
                int z = SkaraHouseModel.Near(_world.MapIndex, surface.X, surface.Y)
                    ? (int)MathF.Round(hit.Y * LabLayout.HeightScale) + _skaraExhibitLayout.Origin[2]
                    : mapZ;
                _world.Player.Pathfinder.WalkTo(surface.X, surface.Y, z, 0, run: false);
                return true;
            }
        }

        if (SkaraCameraRotated || land == null || land.TileData.IsWet || land.TileData.IsImpassable || _skaraExhibit.CoversLakeTile(land.X, land.Y) ||
            !_skaraExhibitLayout.ContainsExperiment(_world.MapIndex, land.X, land.Y))
            return false;

        _world.Player.Pathfinder.WalkTo(land.X, land.Y, land.Z, 0, run: false);
        return true;
    }

    internal bool SkaraExhibitBlocksStep(int fromX, int fromY, int fromZ, int toX, int toY, int toZ) =>
        _skaraExhibit != null && _skaraExhibitLayout.Contains(_world.MapIndex, toX, toY) &&
        !_world.Player.IsDead && !_world.Player.IsFlying && _world.Player.Graphic != 0x03DB &&
        _skaraExhibit.BlocksStep(fromX, fromY, fromZ, toX, toY, toZ);

    internal int SkaraExhibitVisualLift => _skaraExhibit?.VisualLift ?? 0;

    internal bool UsesSkaraTerrainDepth(Land land) => _skaraExhibit != null && !land.TileData.IsWet &&
        _skaraExhibitLayout.Contains(_world.MapIndex, land.X, land.Y, margin: 1) &&
        !_skaraExhibit.CoversLakeTile(land.X, land.Y);

    private void DisableSkaraExhibit(Exception error)
    {
        _skaraExhibitUnavailable = true;
        ProfileManager.CurrentProfile.SkaraHouseThreeD = false;
        _skaraHouseToggle?.SetThreeD(false);
        DisposeSkaraExhibit();
        Log.Error($"Skara hybrid exhibit disabled for this session: {error}");
    }

    private void DisposeSkaraExhibit()
    {
        DisposeSkaraCamera();
        _skaraHouse?.Dispose();
        _skaraHouse = null;
        _skaraExhibit?.Dispose();
        _skaraExhibit = null;
    }

    private bool InSkaraHybridArea(int margin = 0) =>
        _skaraExhibitLayout.ContainsExperiment(_world.MapIndex, _world.Player.X, _world.Player.Y, margin);

    private SkaraHouseView SkaraHouseViewForPlayer =>
        SkaraHouseModel.ViewForPlayer(_world.MapIndex, _world.Player.X, _world.Player.Y, _world.Player.Z);

    private SkaraHouseView ActiveSkaraHouseMode => _skaraHouse != null &&
        (WorldModelsActive || ProfileManager.CurrentProfile.SkaraHouseThreeD)
            ? SkaraHouseViewForPlayer : SkaraHouseView.Inactive;

    private bool HideSkaraHouseSprite(GameObject obj)
    {
        if (!SkaraHouseModel.Replaces(obj) ||
            !SkaraHouseModel.Near(_world.MapIndex, _world.Player.X, _world.Player.Y, _world.ClientViewRange))
            return false;

        return ActiveSkaraHouseMode != SkaraHouseView.Inactive ||
            !SkaraHouseModel.ShowsSpriteAtZ(SkaraHouseViewForPlayer, obj.Z);
    }

    internal bool SkaraGroundOnly => _skaraGroundOnly && _skaraCamera is { IsDisposed: false };

    private bool HideSkaraWorldSprite(GameObject obj) =>
        HideSkaraHouseSprite(obj) || SkaraGroundOnly && !IsSkaraGroundSprite(obj);

    private static bool IsSkaraGroundSprite(GameObject obj) => obj switch
    {
        Land => true,
        Static tile => IsSkaraFloor(tile.ItemData),
        Multi tile => IsSkaraFloor(tile.ItemData),
        Item { IsMovable: false, IsCorpse: false } tile => IsSkaraFloor(tile.ItemData),
        _ => false
    };

    internal static bool IsSkaraFloor(in StaticTiles tile) =>
        !tile.IsRoof && !tile.IsWall && !tile.IsFoliage && !tile.IsContainer && !tile.IsDoor && !tile.IsLight &&
        (tile.IsWet || !tile.IsImpassable && (tile.IsBridge && tile.IsSurface ||
            tile.Height <= 1 && (tile.IsSurface || string.Equals(tile.Name, "carpet", StringComparison.OrdinalIgnoreCase))));

    private bool ForceSkaraHouseSprite(GameObject obj) =>
        ActiveSkaraHouseMode == SkaraHouseView.Inactive &&
        SkaraHouseModel.Near(_world.MapIndex, _world.Player.X, _world.Player.Y, _world.ClientViewRange) &&
        SkaraHouseModel.Replaces(obj) && !HideSkaraHouseSprite(obj);

    private void DisposeSkaraCamera()
    {
        DisposeSkaraLamp();
        _skaraCamera?.Dispose();
        _skaraCamera = null;
        _useRotatedSkaraCamera = _skaraProjectionReady = false;
        _skaraWeakPerspective = false;
        _skaraOrbitPressed = false;
        _skaraFocusOffset = Vector3.Zero;
        _skaraYaw = SkaraCameraGump.DefaultYaw;
        _skaraPitch = SkaraCameraGump.DefaultPitch;
    }

    private void DisposeSkaraLamp()
    {
        _skaraLamp?.Dispose();
        _skaraLamp = null;
        _skaraSwingStarted = null;
    }
}
