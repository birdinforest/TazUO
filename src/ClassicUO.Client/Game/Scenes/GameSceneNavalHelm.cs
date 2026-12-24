// SPDX-License-Identifier: BSD-2-Clause

using System;
using System.Collections.Generic;
using System.Diagnostics;
using ClassicUO.Configuration;
using ClassicUO.Game.GameObjects;
using ClassicUO.Game.Managers;
using ClassicUO.Game.Managers.Hotkeys;
using ClassicUO.Game.WorldModels;
using ClassicUO.Input;
using ClassicUO.Network;
using ClassicUO.Renderer;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using SDL3;

namespace ClassicUO.Game.Scenes;

internal enum NavalFireSector : byte
{
    Port = 0,
    Starboard = 1,
    Bow = 2,
    Stern = 3
}

internal enum NavalActiveReloadResult : byte
{
    MissJam = 0,
    Good = 1,
    Perfect = 2
}

/// <summary>
/// Pure math helpers for Naval Helm Mode weapon-sector classification, Left-Click hold
/// convergence scatter, Right-Click Active Reload sweet-spot evaluation, and wind modifier.
/// </summary>
internal static class NavalHelmMath
{
    internal const float ShortClickThresholdSec = 0.20f;
    internal const float FullConvergeSec = 0.48f;

    internal static void GetActiveReloadZones(int qualityTier, out float goodStart, out float goodEnd, out float perfStart, out float perfEnd)
    {
        int tier = Math.Clamp(qualityTier, 1, 4);
        float bonus = (tier - 1) * 0.015f; // T1: 0, T2: +1.5%, T3: +3.0%, T4: +4.5%
        goodStart = Math.Clamp(0.54f - bonus, 0.42f, 0.56f);
        goodEnd = Math.Clamp(0.74f + bonus, 0.72f, 0.86f);
        perfStart = Math.Clamp(0.61f - bonus * 0.55f, 0.54f, 0.62f);
        perfEnd = Math.Clamp(0.67f + bonus * 0.55f, 0.66f, 0.75f);
    }

    internal static NavalActiveReloadResult EvaluateActiveReload(float progress01, int qualityTier)
    {
        GetActiveReloadZones(qualityTier, out float g0, out float g1, out float p0, out float p1);
        if (progress01 >= p0 && progress01 <= p1)
            return NavalActiveReloadResult.Perfect;
        if (progress01 >= g0 && progress01 <= g1)
            return NavalActiveReloadResult.Good;
        return NavalActiveReloadResult.MissJam;
    }

    internal static Vector2 Heading8ToWorldDir(int heading8) => (heading8 & 7) switch
    {
        0 => new Vector2(0f, -1f),
        1 => Vector2.Normalize(new Vector2(1f, -1f)),
        2 => new Vector2(1f, 0f),
        3 => Vector2.Normalize(new Vector2(1f, 1f)),
        4 => new Vector2(0f, 1f),
        5 => Vector2.Normalize(new Vector2(-1f, 1f)),
        6 => new Vector2(-1f, 0f),
        7 => Vector2.Normalize(new Vector2(-1f, -1f)),
        _ => new Vector2(0f, -1f)
    };

    /// <summary>
    /// Classifies a world-space aim delta (dx, dy) relative to the ship's 8-way heading:
    /// Bow = +/-35 deg ahead, Stern = +/-35 deg astern, Port / Starboard = 110 deg each side.
    /// Note: in UO coordinates (+X=East, +Y=South), right-hand starboard normal is (-fwd.Y, +fwd.X).
    /// </summary>
    internal static NavalFireSector ClassifySector(int heading8, float dx, float dy)
    {
        if (dx * dx + dy * dy < 0.01f)
            return NavalFireSector.Starboard;

        Vector2 fwd = Heading8ToWorldDir(heading8);
        Vector2 stbd = new(-fwd.Y, fwd.X); // 90 deg clockwise in UO (+X East, +Y South)
        Vector2 aim = Vector2.Normalize(new Vector2(dx, dy));

        float fDot = Vector2.Dot(aim, fwd);
        float sDot = Vector2.Dot(aim, stbd);
        float angleFromBow = MathF.Acos(Math.Clamp(fDot, -1f, 1f)); // 0=bow, PI=stern

        const float bowHalfRad = 35f * (MathF.PI / 180f);
        if (angleFromBow <= bowHalfRad)
            return NavalFireSector.Bow;
        if (angleFromBow >= MathF.PI - bowHalfRad)
            return NavalFireSector.Stern;

        return sDot >= 0f ? NavalFireSector.Starboard : NavalFireSector.Port;
    }

    internal static float ComputeWindBonusPct(int heading8, int windDir8)
    {
        Vector2 shipFwd = Heading8ToWorldDir(heading8);
        Vector2 windVec = Heading8ToWorldDir(windDir8);
        float align = Vector2.Dot(shipFwd, windVec); // +1 tailwind, -1 headwind
        if (align >= 0.45f) return 18f;
        if (align >= 0.05f) return 8f;
        if (align <= -0.65f) return -15f;
        if (align <= -0.20f) return -6f;
        return 0f;
    }

    internal static float ComputeHoldConvergence01(float holdSec)
    {
        if (holdSec <= ShortClickThresholdSec)
            return 0f;
        return Math.Clamp((holdSec - ShortClickThresholdSec) / FullConvergeSec, 0f, 1f);
    }

    internal static float ComputeAimScatter(float autoScatter, float manualScatter, float convergence01)
    {
        return MathHelper.Lerp(Math.Max(autoScatter, manualScatter), manualScatter, Math.Clamp(convergence01, 0f, 1f));
    }
}

public partial class GameScene
{
    private const byte HELM_ACT_STEER_THROTTLE = 1;
    private const byte HELM_ACT_ATTACK = 2;
    private const byte HELM_ACT_ACTIVE_RELOAD = 3;
    private const byte HELM_ACT_SET_AMMO = 4;
    private const byte HELM_ACT_SET_AUTO_RANGE = 5;
    private const byte HELM_ACT_UTILITY = 6;

    private struct NavalHelmState
    {
        public bool Active;
        public bool Anchored;
        public bool HasCannons;
        public bool ShowRangeOverlay;
        public bool PortPerfectReady;
        public bool StarboardPerfectReady;
        public uint BoatSerial;
        public byte QualityTier;
        public byte Heading8;
        public byte Throttle; // 0=Stop, 1=Reverse, 2=Half, 3=Full
        public byte SelectedAmmo; // 0=Iron, 1=Grape, 2=Fire
        public byte AutoRange;
        public byte MinRange;
        public byte MaxRange;
        public ushort Hull;
        public ushort MaxHull;
        public ushort AmmoIron;
        public ushort AmmoGrape;
        public ushort AmmoFire;
        public float PortCdSec;
        public float PortTotalCdSec;
        public float StarCdSec;
        public float StarTotalCdSec;
        public float AutoScatter;
        public float ManualScatter;
        public byte WindDir;
        public float WindStrength;
    }

    private readonly struct NavalHudButton
    {
        public readonly Rectangle Bounds;
        public readonly byte Kind; // 1=Ammo, 2=RangeDelta, 3=Utility, 4=Throttle
        public readonly int Arg;

        public NavalHudButton(Rectangle bounds, byte kind, int arg)
        {
            Bounds = bounds;
            Kind = kind;
            Arg = arg;
        }
    }

    private NavalHelmState _navalHelm;
    private bool _navalLeftDown;
    private float _navalLeftHoldSec;
    private bool _portReloadAttempted;
    private bool _starReloadAttempted;
    private string _navalReloadToast;
    private Color _navalReloadToastColor;
    private float _navalReloadToastSec;
    private NavalFireSector _navalLastBroadsideSector = NavalFireSector.Starboard;
    private Rectangle _navalStatusHudRect;
    private bool _draggingNavalStatusHud;
    private Point _navalStatusDragGrabOffset;
    private float _navalReloadShakeSec;
    private float _navalSteerRepeatSec;
    private float _navalRangeAdjustFadeSec;
    private long _lastNavalHelmUpdateTs;

    private readonly List<NavalHudButton> _navalHudButtons = new();
    private readonly Dictionary<string, RenderedText> _navalHudLabelCache = new(StringComparer.Ordinal);

    internal bool NavalHelmActive => _navalHelm.Active;

    internal void SetNavalHelmState(
        bool active,
        bool anchored,
        bool hasCannons,
        bool showRangeOverlay,
        bool portPerfectReady,
        bool starboardPerfectReady,
        uint boatSerial,
        byte qualityTier,
        byte heading8,
        byte throttle,
        byte selectedAmmo,
        byte autoRange,
        byte minRange,
        byte maxRange,
        ushort hull,
        ushort maxHull,
        ushort ammoIron,
        ushort ammoGrape,
        ushort ammoFire,
        ushort portCdMs,
        ushort portTotalCdMs,
        ushort starCdMs,
        ushort starTotalCdMs,
        float autoScatter,
        float manualScatter,
        byte windDir,
        float windStrength)
    {
        bool wasActive = _navalHelm.Active;
        float prevPortCd = _navalHelm.PortCdSec;
        float prevStarCd = _navalHelm.StarCdSec;

        float newPortCd = portCdMs * 0.001f;
        float newPortTotal = Math.Max(portTotalCdMs * 0.001f, newPortCd);
        float newStarCd = starCdMs * 0.001f;
        float newStarTotal = Math.Max(starTotalCdMs * 0.001f, newStarCd);

        // Reset single-attempt active reload lock when a fresh reload begins or finishes
        if (newPortCd <= 0.05f || newPortCd > prevPortCd + 0.65f)
            _portReloadAttempted = false;
        if (newStarCd <= 0.05f || newStarCd > prevStarCd + 0.65f)
            _starReloadAttempted = false;

        _navalHelm = new NavalHelmState
        {
            Active = active,
            Anchored = anchored,
            HasCannons = hasCannons,
            ShowRangeOverlay = showRangeOverlay,
            PortPerfectReady = portPerfectReady,
            StarboardPerfectReady = starboardPerfectReady,
            BoatSerial = boatSerial,
            QualityTier = (byte)Math.Clamp((int)qualityTier, 1, 4),
            Heading8 = (byte)(heading8 & 7),
            Throttle = (byte)Math.Clamp((int)throttle, 0, 3),
            SelectedAmmo = (byte)Math.Clamp((int)selectedAmmo, 0, 2),
            AutoRange = Math.Clamp(autoRange, (byte)4, (byte)24),
            MinRange = Math.Max((byte)1, minRange),
            MaxRange = Math.Max((byte)(minRange + 2), maxRange),
            Hull = hull,
            MaxHull = Math.Max((ushort)1, maxHull),
            AmmoIron = ammoIron,
            AmmoGrape = ammoGrape,
            AmmoFire = ammoFire,
            PortCdSec = newPortCd,
            PortTotalCdSec = newPortTotal,
            StarCdSec = newStarCd,
            StarTotalCdSec = newStarTotal,
            AutoScatter = Math.Clamp(autoScatter, 0.3f, 5.0f),
            ManualScatter = Math.Clamp(manualScatter, 0.25f, 4.0f),
            WindDir = (byte)(windDir & 7),
            WindStrength = Math.Clamp(windStrength, 0.15f, 1.0f)
        };

        if (!active && wasActive)
        {
            _navalLeftDown = false;
            _navalLeftHoldSec = 0f;
            _portReloadAttempted = false;
            _starReloadAttempted = false;
        }
    }

    private void UpdateNavalHelm()
    {
        long nowTs = Stopwatch.GetTimestamp();
        if (_lastNavalHelmUpdateTs == 0)
            _lastNavalHelmUpdateTs = nowTs;

        float dt = (float)((nowTs - _lastNavalHelmUpdateTs) / (double)Stopwatch.Frequency);
        _lastNavalHelmUpdateTs = nowTs;
        dt = Math.Clamp(dt, 0.001f, 0.10f);

        if (!_navalHelm.Active)
            return;

        // Smooth local countdown of reload sliders at full frame rate
        if (_navalHelm.PortCdSec > 0f)
        {
            _navalHelm.PortCdSec = Math.Max(0f, _navalHelm.PortCdSec - dt);
            if (_navalHelm.PortCdSec <= 0.01f)
                _portReloadAttempted = false;
        }

        if (_navalHelm.StarCdSec > 0f)
        {
            _navalHelm.StarCdSec = Math.Max(0f, _navalHelm.StarCdSec - dt);
            if (_navalHelm.StarCdSec <= 0.01f)
                _starReloadAttempted = false;
        }

        if (_navalLeftDown)
            _navalLeftHoldSec += dt;

        if (_navalReloadToastSec > 0f)
            _navalReloadToastSec = Math.Max(0f, _navalReloadToastSec - dt);

        if (_navalReloadShakeSec > 0f)
            _navalReloadShakeSec = Math.Max(0f, _navalReloadShakeSec - dt);

        if (_navalSteerRepeatSec > 0f)
            _navalSteerRepeatSec = Math.Max(0f, _navalSteerRepeatSec - dt);

        if (_navalRangeAdjustFadeSec > 0f)
            _navalRangeAdjustFadeSec = Math.Max(0f, _navalRangeAdjustFadeSec - dt);

        // Live drag of Ship Status HUD panel
        if (_draggingNavalStatusHud)
        {
            if (Mouse.LButtonPressed && Camera.Bounds.Width > 0 && Camera.Bounds.Height > 0)
            {
                Rectangle vp = Camera.Bounds;
                int maxX = Math.Max(0, vp.Width - _navalStatusHudRect.Width);
                int maxY = Math.Max(0, vp.Height - _navalStatusHudRect.Height);
                int relX = Math.Clamp(Mouse.Position.X - _navalStatusDragGrabOffset.X - vp.X, 0, maxX);
                int relY = Math.Clamp(Mouse.Position.Y - _navalStatusDragGrabOffset.Y - vp.Y, 0, maxY);
                if (ProfileManager.CurrentProfile != null)
                {
                    ProfileManager.CurrentProfile.NavalStatusHudX = relX;
                    ProfileManager.CurrentProfile.NavalStatusHudY = relY;
                }
                _navalStatusHudRect.X = vp.X + relX;
                _navalStatusHudRect.Y = vp.Y + relY;
            }
            else
            {
                _draggingNavalStatusHud = false;
            }
        }

        // Safety exit if player left boat or disconnected
        if (_world?.Player == null || _world.Items.Get(_navalHelm.BoatSerial) == null)
        {
            _navalHelm.Active = false;
            _navalLeftDown = false;
            _draggingNavalStatusHud = false;
        }
    }

    private bool IsChatCapturingKeysForHelm()
    {
        if (UIManager.KeyboardFocusControl != UIManager.SystemChat.TextBoxControl)
            return true;

        if (ProfileManager.CurrentProfile != null &&
            ProfileManager.CurrentProfile.ActivateChatAfterEnter &&
            UIManager.SystemChat.IsActive)
        {
            return true;
        }

        return !string.IsNullOrEmpty(UIManager.SystemChat.TextBoxControl?.Text);
    }

    private bool TryGetHelmBoatOrigin(out float cx, out float cy, out float cz)
    {
        if (_world != null && _navalHelm.BoatSerial != 0 &&
            _world.BoatMovingManager.TryGetBoatWorldCenter(_navalHelm.BoatSerial, out cx, out cy, out cz))
        {
            return true;
        }

        if (_world?.Player != null)
        {
            cx = _world.Player.X;
            cy = _world.Player.Y;
            cz = _world.Player.Z;
            return true;
        }

        cx = cy = cz = 0f;
        return false;
    }

    private bool TryGetCursorWorldPoint(out float wx, out float wy, out float wz)
    {
        if (SelectedObject.Object is GameObject obj)
        {
            wx = obj.X;
            wy = obj.Y;
            wz = obj.Z;
            return true;
        }

        // Exact mathematical inverse of WorldToNavalScreen when hovering open water/void
        if (_world != null && Camera.Bounds.Width > 0 && Camera.Bounds.Height > 0)
        {
            Vector2 localMouse = new(Mouse.Position.X - Camera.Bounds.X, Mouse.Position.Y - Camera.Bounds.Y);
            Matrix inv = Matrix.Invert(Camera.ViewTransformMatrix);
            Vector2 worldScreen = Vector2.Transform(localMouse, inv);
            float sx = worldScreen.X + _offset.X;
            float sy = worldScreen.Y + _offset.Y;
            float sum = sy / 22f;
            float diff = sx / 22f;
            wx = (sum + diff) * 0.5f;
            wy = (sum - diff) * 0.5f;
            wz = _world.Player != null ? _world.Player.Z - 5 : -5f;
            return true;
        }

        wx = wy = wz = 0f;
        return false;
    }

    private NavalFireSector GetCurrentCursorSector(out float aimX, out float aimY, out float aimZ)
    {
        aimX = aimY = aimZ = 0f;
        if (!TryGetHelmBoatOrigin(out float cx, out float cy, out float cz))
            return NavalFireSector.Starboard;

        if (!TryGetCursorWorldPoint(out aimX, out aimY, out aimZ))
            return NavalFireSector.Starboard;

        return NavalHelmMath.ClassifySector(_navalHelm.Heading8, aimX - cx, aimY - cy);
    }

    private void ShowNavalReloadToast(string text, Color color, bool shake = false)
    {
        _navalReloadToast = text;
        _navalReloadToastColor = color;
        _navalReloadToastSec = 1.35f;
        if (shake)
            _navalReloadShakeSec = 0.42f;
    }

    private void SendHelmSteerThrottle(byte heading8, byte throttle)
    {
        _navalHelm.Heading8 = (byte)(heading8 & 7);
        _navalHelm.Throttle = (byte)Math.Clamp((int)throttle, 0, 3);
        if (_navalHelm.Throttle > 0)
            _navalHelm.Anchored = false;
        AsyncNetClient.Socket.Send_NavalHelmCommand(HELM_ACT_STEER_THROTTLE, _navalHelm.Heading8, _navalHelm.Throttle);
    }

    private void SendHelmAmmo(byte ammo)
    {
        _navalHelm.SelectedAmmo = (byte)Math.Clamp((int)ammo, 0, 2);
        AsyncNetClient.Socket.Send_NavalHelmCommand(HELM_ACT_SET_AMMO, _navalHelm.SelectedAmmo);
    }

    private void AdjustHelmAutoRange(int delta)
    {
        int next = Math.Clamp(_navalHelm.AutoRange + delta, _navalHelm.MinRange, _navalHelm.MaxRange);
        if (next == _navalHelm.AutoRange)
            return;
        _navalHelm.AutoRange = (byte)next;
        _navalRangeAdjustFadeSec = 2.2f;
        AsyncNetClient.Socket.Send_NavalHelmCommand(HELM_ACT_SET_AUTO_RANGE, _navalHelm.AutoRange);
    }

    private void SendHelmUtility(byte utilKind)
    {
        // utilKind 0 = Exit Sailing Mode; utilKind 5 = Switch to Free Deck Mode + Open Ship Panel
        if (utilKind == 0 || utilKind == 5)
        {
            _navalHelm.Active = false;
            _navalLeftDown = false;
            _navalLeftHoldSec = 0f;
        }
        AsyncNetClient.Socket.Send_NavalHelmCommand(HELM_ACT_UTILITY, utilKind);
    }

    internal bool TryHandleNavalHelmKeyDown(SDL.SDL_KeyboardEvent e)
    {
        if (!_navalHelm.Active)
            return false;

        var key = (SDL.SDL_Keycode)e.key;

        if (key == SDL.SDL_Keycode.SDLK_ESCAPE)
        {
            if (_navalLeftDown)
            {
                _navalLeftDown = false;
                _navalLeftHoldSec = 0f;
                return true;
            }
            SendHelmUtility(0); // Exit Helm Mode
            return true;
        }

        if (IsChatCapturingKeysForHelm())
            return false;

        switch (key)
        {
            case SDL.SDL_Keycode.SDLK_W:
            case SDL.SDL_Keycode.SDLK_UP:
            {
                if (e.repeat) return true;
                byte next = _navalHelm.Throttle switch
                {
                    1 => 0, // Reverse -> Stop
                    0 => 2, // Stop -> Half Sail
                    2 => 3, // Half -> Full Sail
                    _ => 3
                };
                SendHelmSteerThrottle(_navalHelm.Heading8, next);
                return true;
            }

            case SDL.SDL_Keycode.SDLK_S:
            case SDL.SDL_Keycode.SDLK_DOWN:
            {
                if (e.repeat) return true;
                byte next = _navalHelm.Throttle switch
                {
                    3 => 2, // Full -> Half
                    2 => 0, // Half -> Stop
                    0 => 1, // Stop -> Reverse
                    _ => 1
                };
                SendHelmSteerThrottle(_navalHelm.Heading8, next);
                return true;
            }

            case SDL.SDL_Keycode.SDLK_A:
            case SDL.SDL_Keycode.SDLK_LEFT:
            {
                if (e.repeat && _navalSteerRepeatSec > 0f) return true;
                _navalSteerRepeatSec = 0.24f;
                byte nextH = (byte)((_navalHelm.Heading8 + 7) & 7);
                SendHelmSteerThrottle(nextH, _navalHelm.Throttle);
                return true;
            }

            case SDL.SDL_Keycode.SDLK_D:
            case SDL.SDL_Keycode.SDLK_RIGHT:
            {
                if (e.repeat && _navalSteerRepeatSec > 0f) return true;
                _navalSteerRepeatSec = 0.24f;
                byte nextH = (byte)((_navalHelm.Heading8 + 1) & 7);
                SendHelmSteerThrottle(nextH, _navalHelm.Throttle);
                return true;
            }

            case SDL.SDL_Keycode.SDLK_1:
                if (!e.repeat) SendHelmAmmo(0);
                return true;

            case SDL.SDL_Keycode.SDLK_2:
                if (!e.repeat) SendHelmAmmo(1);
                return true;

            case SDL.SDL_Keycode.SDLK_3:
                if (!e.repeat) SendHelmAmmo(2);
                return true;

            case SDL.SDL_Keycode.SDLK_LEFTBRACKET:
            case SDL.SDL_Keycode.SDLK_MINUS:
                AdjustHelmAutoRange(-1);
                return true;

            case SDL.SDL_Keycode.SDLK_RIGHTBRACKET:
            case SDL.SDL_Keycode.SDLK_EQUALS:
                AdjustHelmAutoRange(+1);
                return true;

            case SDL.SDL_Keycode.SDLK_Q:
                if (!e.repeat) SendHelmUtility(2); // Emergency Repair
                return true;

            case SDL.SDL_Keycode.SDLK_E:
                if (!e.repeat) SendHelmUtility(3); // Load Ammo
                return true;

            case SDL.SDL_Keycode.SDLK_X:
                if (!e.repeat) SendHelmUtility(1); // Toggle Anchor
                return true;

            case SDL.SDL_Keycode.SDLK_TAB:
                if (!e.repeat) SendHelmUtility(4); // Toggle Range Overlay
                return true;

            case SDL.SDL_Keycode.SDLK_G:
                if (!e.repeat) SendHelmUtility(5); // Switch to Free Deck Mode + Ship Panel
                return true;
        }

        return false;
    }

    internal bool TryHandleNavalHelmMouseWheel(bool up)
    {
        if (!_navalHelm.Active || !UIManager.IsMouseOverWorld)
            return false;

        // Plain mouse wheel (when zoom-scroll modifier is not held) adjusts auto-fire broadside range smoothly!
        bool zoomModifierHeld = ProfileManager.CurrentProfile != null &&
            ProfileManager.CurrentProfile.EnableMousewheelScaleZoom &&
            HotKeys.IsPressed(HotKeyRegistrar.ZoomScrollId);
        if (!zoomModifierHeld)
        {
            AdjustHelmAutoRange(up ? +1 : -1);
            return true;
        }

        return false;
    }

    internal bool TryHandleNavalHelmLeftDown()
    {
        if (!_navalHelm.Active)
            return false;

        // 1. Check clickable HUD action buttons first
        Point mp = Mouse.Position;
        for (int i = 0; i < _navalHudButtons.Count; i++)
        {
            var btn = _navalHudButtons[i];
            if (btn.Bounds.Contains(mp))
            {
                switch (btn.Kind)
                {
                    case 1: SendHelmAmmo((byte)btn.Arg); break;
                    case 2: AdjustHelmAutoRange(btn.Arg); break;
                    case 3: SendHelmUtility((byte)btn.Arg); break;
                    case 4: SendHelmSteerThrottle(_navalHelm.Heading8, (byte)btn.Arg); break;
                    case 5:
                        if (ProfileManager.CurrentProfile != null)
                            ProfileManager.CurrentProfile.MinimalNavalGuidance = !ProfileManager.CurrentProfile.MinimalNavalGuidance;
                        break;
                }
                return true;
            }
        }

        // 2. Allow dragging the Ship Status HUD panel without firing cannons
        if (_navalStatusHudRect.Width > 0 && _navalStatusHudRect.Contains(mp))
        {
            _draggingNavalStatusHud = true;
            _navalStatusDragGrabOffset = new Point(mp.X - _navalStatusHudRect.X, mp.Y - _navalStatusHudRect.Y);
            return true;
        }

        if (!UIManager.IsMouseOverWorld || Client.Game.UO.GameCursor.ItemHold.Enabled || _world.TargetManager.IsTargeting)
            return false;

        // Left-Click = ATTACK (press to begin short-click or hold-to-converge precision manual aim!)
        _navalLeftDown = true;
        _navalLeftHoldSec = 0f;
        return true;
    }

    internal bool TryHandleNavalHelmLeftUp()
    {
        if (_draggingNavalStatusHud)
        {
            _draggingNavalStatusHud = false;
            return true;
        }

        if (!_navalLeftDown)
            return false;

        float holdSec = _navalLeftHoldSec;
        _navalLeftDown = false;
        _navalLeftHoldSec = 0f;

        if (!_navalHelm.Active)
            return true;

        NavalFireSector sector = GetCurrentCursorSector(out float aimX, out float aimY, out float aimZ);
        ushort tx = (ushort)Math.Clamp((int)MathF.Round(aimX), 0, 65535);
        ushort ty = (ushort)Math.Clamp((int)MathF.Round(aimY), 0, 65535);
        sbyte tz = (sbyte)Math.Clamp((int)MathF.Round(aimZ), -127, 127);

        if (holdSec < NavalHelmMath.ShortClickThresholdSec)
        {
            // Short Left-Click -> Sector-aware instant attack!
            switch (sector)
            {
                case NavalFireSector.Port:
                    AsyncNetClient.Socket.Send_NavalHelmCommand(HELM_ACT_ATTACK, 0, 0, tx, ty, tz, 0);
                    break;
                case NavalFireSector.Starboard:
                    AsyncNetClient.Socket.Send_NavalHelmCommand(HELM_ACT_ATTACK, 1, 1, tx, ty, tz, 0);
                    break;
                case NavalFireSector.Bow:
                    AsyncNetClient.Socket.Send_NavalHelmCommand(HELM_ACT_ATTACK, 3, 2, tx, ty, tz, 100);
                    break;
                case NavalFireSector.Stern:
                    AsyncNetClient.Socket.Send_NavalHelmCommand(HELM_ACT_ATTACK, 4, 2, tx, ty, tz, 0);
                    break;
            }
        }
        else
        {
            // Hold Left-Click & Release -> Precision Manual Aimed Shot!
            float conv = NavalHelmMath.ComputeHoldConvergence01(holdSec);
            byte convPct = (byte)Math.Clamp((int)MathF.Round(conv * 100f), 0, 100);
            byte sideHint = sector == NavalFireSector.Port ? (byte)0
                : sector == NavalFireSector.Starboard ? (byte)1 : (byte)2;
            AsyncNetClient.Socket.Send_NavalHelmCommand(HELM_ACT_ATTACK, 2, sideHint, tx, ty, tz, convPct);
        }

        return true;
    }

    private bool TryPickActiveReloadSide(out bool isStarboard, out float progress01)
    {
        isStarboard = false;
        progress01 = 0f;

        NavalFireSector sector = GetCurrentCursorSector(out _, out _, out _);
        bool portReloading = _navalHelm.PortCdSec > 0.08f && _navalHelm.PortTotalCdSec > 0.35f;
        bool starReloading = _navalHelm.StarCdSec > 0.08f && _navalHelm.StarTotalCdSec > 0.35f;

        if (sector == NavalFireSector.Port && portReloading)
        {
            isStarboard = false;
            progress01 = 1f - Math.Clamp(_navalHelm.PortCdSec / _navalHelm.PortTotalCdSec, 0f, 1f);
            return true;
        }

        if (sector == NavalFireSector.Starboard && starReloading)
        {
            isStarboard = true;
            progress01 = 1f - Math.Clamp(_navalHelm.StarCdSec / _navalHelm.StarTotalCdSec, 0f, 1f);
            return true;
        }

        // If cursor is on Bow/Stern or ready side, fall back to whichever broadside IS reloading!
        if (portReloading && !_portReloadAttempted)
        {
            isStarboard = false;
            progress01 = 1f - Math.Clamp(_navalHelm.PortCdSec / _navalHelm.PortTotalCdSec, 0f, 1f);
            return true;
        }

        if (starReloading && !_starReloadAttempted)
        {
            isStarboard = true;
            progress01 = 1f - Math.Clamp(_navalHelm.StarCdSec / _navalHelm.StarTotalCdSec, 0f, 1f);
            return true;
        }

        if (portReloading)
        {
            isStarboard = false;
            progress01 = 1f - Math.Clamp(_navalHelm.PortCdSec / _navalHelm.PortTotalCdSec, 0f, 1f);
            return true;
        }

        if (starReloading)
        {
            isStarboard = true;
            progress01 = 1f - Math.Clamp(_navalHelm.StarCdSec / _navalHelm.StarTotalCdSec, 0f, 1f);
            return true;
        }

        return false;
    }

    internal bool TryHandleNavalHelmRightDown()
    {
        if (!_navalHelm.Active || !UIManager.IsMouseOverWorld)
            return false;

        // Right-Click = ACTIVE RELOAD!
        if (TryPickActiveReloadSide(out bool isStarboard, out float progress01))
        {
            bool attempted = isStarboard ? _starReloadAttempted : _portReloadAttempted;
            if (!attempted)
            {
                if (isStarboard) _starReloadAttempted = true;
                else _portReloadAttempted = true;

                NavalActiveReloadResult res = NavalHelmMath.EvaluateActiveReload(progress01, _navalHelm.QualityTier);
                AsyncNetClient.Socket.Send_NavalHelmCommand(
                    HELM_ACT_ACTIVE_RELOAD,
                    isStarboard ? (byte)1 : (byte)0,
                    (byte)res);

                switch (res)
                {
                    case NavalActiveReloadResult.Perfect:
                        if (isStarboard) { _navalHelm.StarCdSec = 0f; _navalHelm.StarboardPerfectReady = true; }
                        else { _navalHelm.PortCdSec = 0f; _navalHelm.PortPerfectReady = true; }
                        ShowNavalReloadToast("★ 完美装填! 下轮 +15% 伤害", new Color(255, 224, 96, 255));
                        break;

                    case NavalActiveReloadResult.Good:
                        if (isStarboard) _navalHelm.StarCdSec *= 0.75f;
                        else _navalHelm.PortCdSec *= 0.75f;
                        ShowNavalReloadToast("快速装填 -25%", new Color(135, 255, 175, 255));
                        break;

                    default:
                        if (isStarboard) _navalHelm.StarCdSec *= 1.35f;
                        else _navalHelm.PortCdSec *= 1.35f;
                        ShowNavalReloadToast("卡弹! 装填变慢 +35%", new Color(255, 96, 86, 255), shake: true);
                        break;
                }
            }
        }

        // Consume world Right-Click in Helm Mode so the player doesn't accidentally walk off the deck
        return true;
    }

    internal bool TryHandleNavalHelmRightUp()
    {
        return _navalHelm.Active && UIManager.IsMouseOverWorld;
    }

    // World-space Sailing Mode guidance overlay (1A default: contextual single-side water-light arc + reticle; 1B minimal: reticle only)
    private void DrawNavalHelmWorldOverlay(UltimaBatcher2D batcher)
    {
        if (!_navalHelm.Active || _world == null)
            return;

        if (!TryGetHelmBoatOrigin(out float cx, out float cy, out float cz))
            return;

        EnsureNavalTextures(batcher.GraphicsDevice);

        bool minimal = IsMinimalNavalGuidanceEnabled();
        NavalFireSector sector;
        float aimX = cx, aimY = cy, aimZ = cz;
        if (UIManager.IsMouseOverWorld)
        {
            sector = GetCurrentCursorSector(out aimX, out aimY, out aimZ);
            if (sector == NavalFireSector.Port || sector == NavalFireSector.Starboard)
                _navalLastBroadsideSector = sector;
        }
        else
        {
            sector = _navalLastBroadsideSector;
        }
        float depth = RenderDepth.At((int)(cx + cy) + _navalHelm.MaxRange + 1, (int)cz + 10);

        if (_navalLeftDown && UIManager.IsMouseOverWorld && _navalLeftHoldSec >= NavalHelmMath.ShortClickThresholdSec)
        {
            // Precision Hold-to-Aim: converging soft water reticle + contextual [Min..Max] brackets (1A) + light dotted arc
            float conv = NavalHelmMath.ComputeHoldConvergence01(_navalLeftHoldSec);
            float scatter = NavalHelmMath.ComputeAimScatter(_navalHelm.AutoScatter, _navalHelm.ManualScatter, conv);
            float dx = aimX - cx;
            float dy = aimY - cy;
            float dist = MathF.Sqrt(dx * dx + dy * dy);
            bool tooClose = dist < _navalHelm.MinRange;
            bool tooFar = dist > _navalHelm.MaxRange;
            bool inRange = !tooClose && !tooFar;

            Color aimCol = inRange
                ? (conv >= 0.98f
                    ? new Color(255, 224, 92, 240)
                    : Color.Lerp(new Color(246, 222, 146, 220), new Color(118, 245, 168, 235), conv))
                : new Color(255, 82, 76, 235);

            // Contextual Min/Max directional brackets (1A only) — silent crimson highlight only on violation
            if (!minimal && dist > 0.1f)
            {
                float aimAng = MathF.Atan2(dy, dx);
                Color minCol = tooClose ? new Color(255, 82, 76, 225) : new Color(235, 214, 168, 72);
                Color maxCol = tooFar ? new Color(255, 82, 76, 225) : new Color(235, 214, 168, 86);
                DrawNavalTaperedArc(batcher, cx, cy, cz + 1f, _navalHelm.MinRange, aimAng, 0.30f, 14, tooClose ? 2.4f : 1.5f, minCol, depth + 0.02f, withEndTicks: true);
                DrawNavalTaperedArc(batcher, cx, cy, cz + 1f, _navalHelm.MaxRange, aimAng, 0.24f, 16, tooFar ? 2.4f : 1.5f, maxCol, depth + 0.02f, withEndTicks: true);
            }

            DrawNavalWaterReticle(batcher, aimX, aimY, aimZ + 1f, Math.Max(0.45f, scatter), aimCol, depth + 0.06f, conv, !inRange);

            // Subtle spaced trajectory beads from ship to landing spot
            const int beads = 8;
            for (int i = 1; i < beads; i++)
            {
                float t = i / (float)beads;
                float px = MathHelper.Lerp(cx, aimX, t);
                float py = MathHelper.Lerp(cy, aimY, t);
                float pz = MathHelper.Lerp(cz + 6f, aimZ + 1f, t);
                float arc = 4f * Math.Clamp(dist * 3.8f, 24f, 88f) * t * (1f - t);
                Vector2 pt = WorldToNavalScreen(px, py, pz) - new Vector2(0f, arc);
                byte ba = (byte)(MathF.Sin(MathF.PI * t) * 160f);
                DrawNavalCentered(batcher, _navalSoftCircleTex, null, pt, new Color(aimCol.R, aimCol.G, aimCol.B, ba), 0f, new Vector2(0.24f), depth + 0.05f);
            }
        }
        else if (_navalHelm.ShowRangeOverlay)
        {
            Vector2 fwd = NavalHelmMath.Heading8ToWorldDir(_navalHelm.Heading8);
            Vector2 stbd = new(-fwd.Y, fwd.X);

            if (sector == NavalFireSector.Bow)
            {
                // Bow chaser subtle directional sight dots + forward focus mark
                float bowReach = Math.Min(24f, _navalHelm.MaxRange + 2f);
                if (!minimal)
                {
                    for (int i = 1; i <= 5; i++)
                    {
                        float t = i / 6f;
                        float r = MathHelper.Lerp(4.5f, bowReach, t);
                        Vector2 pt = WorldToNavalScreen(cx + fwd.X * r, cy + fwd.Y * r, cz + 2f);
                        byte ba = (byte)(140f * (1f - t * 0.45f));
                        DrawNavalCentered(batcher, _navalSoftCircleTex, null, pt, new Color(160, 228, 255, ba), 0f, new Vector2(0.26f), depth + 0.04f);
                    }
                }
                DrawNavalWaterReticle(batcher, cx + fwd.X * _navalHelm.AutoRange, cy + fwd.Y * _navalHelm.AutoRange, cz + 1f, 0.70f, new Color(148, 224, 255, 195), depth + 0.05f);
            }
            else if (sector == NavalFireSector.Stern)
            {
                // Stern sea-mine soft amber water drop indicator
                float mx = cx - fwd.X * 4.5f;
                float my = cy - fwd.Y * 4.5f;
                DrawNavalWaterReticle(batcher, mx, my, cz + 1f, 1.45f, new Color(255, 152, 76, 195), depth + 0.05f);
            }
            else
            {
                // Single active broadside (Port OR Starboard): color directly reflects live cannon readiness!
                bool isStbd = sector == NavalFireSector.Starboard;
                Vector2 sideVec = isStbd ? stbd : -stbd;
                float sideAng = MathF.Atan2(sideVec.Y, sideVec.X);
                float cd = isStbd ? _navalHelm.StarCdSec : _navalHelm.PortCdSec;
                bool perf = isStbd ? _navalHelm.StarboardPerfectReady : _navalHelm.PortPerfectReady;

                Color arcCol = cd > 0.08f
                    ? new Color(132, 192, 232, 156)       // Reloading: muted slate-blue
                    : (perf
                        ? new Color(255, 218, 82, 232)    // Perfect +15%: amber gold
                        : new Color(252, 230, 158, 198)); // Ready: soft ivory-gold

                Color spotCol = cd > 0.08f
                    ? new Color(148, 202, 238, 190)
                    : (perf
                        ? new Color(255, 224, 92, 245)
                        : new Color(252, 226, 146, 238));

                if (!minimal)
                {
                    // Single feathered water-light arc at AutoRange on the active side only
                    DrawNavalTaperedArc(batcher, cx, cy, cz + 1f, _navalHelm.AutoRange, sideAng, 0.42f, 22, perf ? 3.8f : 3.2f, arcCol, depth + 0.03f, withEndTicks: true);

                    // Brief [Min..Max] compass brackets only while actively adjusting AutoRange (auto-fades in 2.2s)
                    if (_navalRangeAdjustFadeSec > 0.01f)
                    {
                        float fade = Math.Clamp(_navalRangeAdjustFadeSec / 0.65f, 0f, 1f);
                        var brCol = new Color(236, 216, 168, (byte)(136f * fade));
                        DrawNavalTaperedArc(batcher, cx, cy, cz + 1f, _navalHelm.MinRange, sideAng, 0.34f, 14, 1.8f, brCol, depth + 0.02f, withEndTicks: true);
                        DrawNavalTaperedArc(batcher, cx, cy, cz + 1f, _navalHelm.MaxRange, sideAng, 0.28f, 16, 1.8f, brCol, depth + 0.02f, withEndTicks: true);
                    }
                }

                float bx = cx + sideVec.X * _navalHelm.AutoRange;
                float by = cy + sideVec.Y * _navalHelm.AutoRange;
                DrawNavalWaterReticle(batcher, bx, by, cz + 1f, Math.Max(0.65f, _navalHelm.AutoScatter), spotCol, depth + 0.06f, perf ? 0.9f : 0f);
            }
        }
    }

    // Screen-space Minimal Non-Blocking Naval Helm HUD (drawn in ScreenDecorations pass)
    private void DrawNavalHelmHud(UltimaBatcher2D batcher)
    {
        _navalHudButtons.Clear();
        if (!_navalHelm.Active || _world == null)
            return;

        Rectangle vp = Camera.Bounds;
        if (vp.Width < 360 || vp.Height < 260)
            return;

        batcher.Begin();
        Vector3 whiteHue = ShaderHueTranslator.GetHueVector(0);

        // ============================================================
        // 1. CURSOR-ATTACHED ACTIVE RELOAD SLIDER (Right-Click to QTE!)
        // ============================================================
        if (UIManager.IsMouseOverWorld && TryPickActiveReloadSide(out bool relStbd, out float relProg))
        {
            bool attempted = relStbd ? _starReloadAttempted : _portReloadAttempted;
            int barW = 148;
            int barH = 14;
            int shakeX = _navalReloadShakeSec > 0f
                ? (int)MathF.Round(MathF.Sin(_navalReloadShakeSec * 58f) * 5f)
                : 0;
            int bx = Math.Clamp(Mouse.Position.X - barW / 2 + shakeX, vp.X + 8, vp.Right - barW - 8);
            int by = Math.Clamp(Mouse.Position.Y + 26, vp.Y + 8, vp.Bottom - 110);

            NavalHelmMath.GetActiveReloadZones(_navalHelm.QualityTier, out float g0, out float g1, out float p0, out float p1);

            // Outer frame
            Color frameCol = attempted ? new Color(175, 76, 68, 225) : new Color(214, 178, 98, 235);
            DrawHudRect(batcher, bx - 2, by - 2, barW + 4, barH + 4, new Color(14, 18, 26, 220), frameCol, whiteHue);

            // Base reload progress fill
            int fillW = (int)MathF.Round(barW * Math.Clamp(relProg, 0f, 1f));
            if (fillW > 0)
            {
                Color fillCol = attempted ? new Color(140, 62, 56, 175) : new Color(64, 128, 178, 175);
                batcher.Draw(SolidColorTextureCache.GetTexture(fillCol), new Rectangle(bx, by, fillW, barH), whiteHue);
            }

            // Sweet-spot Good (white) & Perfect (gold) bands when not yet attempted
            if (!attempted)
            {
                int gx0 = bx + (int)MathF.Round(barW * g0);
                int gw = Math.Max(4, (int)MathF.Round(barW * (g1 - g0)));
                batcher.Draw(SolidColorTextureCache.GetTexture(new Color(235, 240, 248, 175)), new Rectangle(gx0, by + 1, gw, barH - 2), whiteHue);

                int px0 = bx + (int)MathF.Round(barW * p0);
                int pw = Math.Max(3, (int)MathF.Round(barW * (p1 - p0)));
                batcher.Draw(SolidColorTextureCache.GetTexture(new Color(255, 214, 68, 235)), new Rectangle(px0, by, pw, barH), whiteHue);
            }

            // Moving bright cursor needle
            int nx = bx + Math.Clamp((int)MathF.Round(barW * relProg), 0, barW - 3);
            batcher.Draw(SolidColorTextureCache.GetTexture(new Color(255, 255, 255, 255)), new Rectangle(nx, by - 3, 3, barH + 6), whiteHue);

            // Compact label above slider
            float remSec = relStbd ? _navalHelm.StarCdSec : _navalHelm.PortCdSec;
            string sideName = relStbd ? "右舷装填" : "左舷装填";
            string hint = attempted ? $"{sideName} {remSec:0.0}s" : $"{sideName} {remSec:0.0}s · [右键快装]";
            DrawHudText(batcher, bx + barW / 2, by - 17, hint, attempted ? (ushort)0x0026 : (ushort)0x0035, centered: true);
        }

        // Reload feedback toast right above cursor
        if (_navalReloadToastSec > 0f && !string.IsNullOrEmpty(_navalReloadToast))
        {
            int tx = Math.Clamp(Mouse.Position.X, vp.X + 90, vp.Right - 90);
            int ty = Math.Clamp(Mouse.Position.Y - 26, vp.Y + 24, vp.Bottom - 130);
            DrawHudPill(batcher, tx, ty, _navalReloadToast, new Color(18, 20, 28, 225), _navalReloadToastColor, 0x0035, whiteHue);
        }

        // ============================================================
        // 2. DRAGGABLE BRASS SHIP STATUS & COMPASS CLUSTER (Default: Top-Center of Game Viewport)
        // ============================================================
        int compW = 204;
        int compH = 104;
        int defaultCompX = vp.X + Math.Max(12, (vp.Width - compW) / 2);
        int defaultCompY = vp.Y + 12;
        int compX = defaultCompX;
        int compY = defaultCompY;
        if (ProfileManager.CurrentProfile != null &&
            ProfileManager.CurrentProfile.NavalStatusHudX >= 0 &&
            ProfileManager.CurrentProfile.NavalStatusHudY >= 0)
        {
            int maxRelX = Math.Max(0, vp.Width - compW);
            int maxRelY = Math.Max(0, vp.Height - compH);
            compX = vp.X + Math.Clamp(ProfileManager.CurrentProfile.NavalStatusHudX, 0, maxRelX);
            compY = vp.Y + Math.Clamp(ProfileManager.CurrentProfile.NavalStatusHudY, 0, maxRelY);
        }
        _navalStatusHudRect = new Rectangle(compX, compY, compW, compH);

        Color statusBorder = _draggingNavalStatusHud
            ? new Color(255, 224, 118, 255)
            : new Color(196, 158, 86, 225);
        DrawHudRect(batcher, compX, compY, compW, compH, new Color(14, 20, 30, 214), statusBorder, whiteHue);
        // Subtle draggable header bar
        batcher.Draw(SolidColorTextureCache.GetTexture(new Color(28, 38, 54, 210)), new Rectangle(compX + 1, compY + 1, compW - 2, 13), whiteHue);
        DrawHudText(batcher, compX + compW / 2, compY - 1, "≡ 舰船状态 (可拖动)", 0x03B2, centered: true);

        // Mini 8-way compass rose + heading + wind arrow
        int bodyY = compY + 13;
        int rcx = compX + 38;
        int rcy = bodyY + 45;
        DrawHudRect(batcher, rcx - 28, rcy - 28, 56, 56, new Color(10, 15, 24, 230), new Color(138, 114, 68, 205), whiteHue);
        DrawHudText(batcher, rcx, rcy - 27, "N", 0x0035, centered: true);
        DrawHudText(batcher, rcx + 20, rcy - 7, "E", 0x03B2, centered: true);
        DrawHudText(batcher, rcx, rcy + 13, "S", 0x03B2, centered: true);
        DrawHudText(batcher, rcx - 20, rcy - 7, "W", 0x03B2, centered: true);

        // Wind direction arrow (cyan)
        Vector2 windDir2D = NavalHelmMath.Heading8ToWorldDir(_navalHelm.WindDir);
        Vector2 windScreen = new(windDir2D.X - windDir2D.Y, (windDir2D.X + windDir2D.Y) * 0.72f);
        if (windScreen.LengthSquared() > 0.001f) windScreen.Normalize();
        DrawHudLine(batcher, new Vector2(rcx, rcy), new Vector2(rcx, rcy) + windScreen * 18f, 2f, new Color(96, 218, 255, 220), whiteHue);

        // Ship heading needle (gold)
        Vector2 shipDir2D = NavalHelmMath.Heading8ToWorldDir(_navalHelm.Heading8);
        Vector2 shipScreen = new(shipDir2D.X - shipDir2D.Y, (shipDir2D.X + shipDir2D.Y) * 0.72f);
        if (shipScreen.LengthSquared() > 0.001f) shipScreen.Normalize();
        DrawHudLine(batcher, new Vector2(rcx, rcy) - shipScreen * 7f, new Vector2(rcx, rcy) + shipScreen * 20f, 3f, new Color(255, 214, 86, 255), whiteHue);

        // Throttle & Wind & Hull readout on right side of compass cluster
        int infoX = compX + 75;
        string throttleLabel = _navalHelm.Anchored ? "已抛锚" : _navalHelm.Throttle switch
        {
            3 => "全帆全速",
            2 => "半帆巡航",
            1 => "倒车退行",
            _ => "停船待命"
        };
        float windPct = NavalHelmMath.ComputeWindBonusPct(_navalHelm.Heading8, _navalHelm.WindDir);
        string windTag = windPct > 0 ? $"顺风+{windPct:0}%" : (windPct < 0 ? $"逆风{windPct:0}%" : "横风 0%");
        DrawHudText(batcher, infoX, bodyY + 6, $"T{_navalHelm.QualityTier} · {throttleLabel}", _navalHelm.Anchored ? (ushort)0x0026 : (ushort)0x0035, centered: false);
        DrawHudText(batcher, infoX, bodyY + 24, $"风向: {windTag}", windPct >= 0 ? (ushort)0x0059 : (ushort)0x002B, centered: false);

        // Throttle quick-step notches (clickable + W/S hint)
        string[] notchNames = { "倒", "停", "半", "全" };
        byte[] notchVals = { 1, 0, 2, 3 };
        for (int i = 0; i < 4; i++)
        {
            var nr = new Rectangle(infoX + i * 30, bodyY + 44, 27, 18);
            bool activeN = !_navalHelm.Anchored && _navalHelm.Throttle == notchVals[i];
            DrawHudRect(batcher, nr.X, nr.Y, nr.Width, nr.Height,
                activeN ? new Color(188, 138, 42, 235) : new Color(26, 34, 48, 215),
                activeN ? new Color(255, 224, 118, 255) : new Color(96, 108, 128, 185), whiteHue);
            DrawHudText(batcher, nr.Center.X, nr.Y + 1, notchNames[i], activeN ? (ushort)0x0481 : (ushort)0x03B2, centered: true);
            _navalHudButtons.Add(new NavalHudButton(nr, 4, notchVals[i]));
        }

        // Hull HP Bar
        int hpX = infoX;
        int hpY = bodyY + 68;
        int hpW = 118;
        int hpH = 14;
        float hpRatio = Math.Clamp(_navalHelm.Hull / (float)Math.Max(1, (int)_navalHelm.MaxHull), 0f, 1f);
        DrawHudRect(batcher, hpX, hpY, hpW, hpH, new Color(24, 14, 16, 225), new Color(140, 116, 76, 210), whiteHue);
        Color hpCol = hpRatio > 0.55f ? new Color(68, 196, 106, 235) : (hpRatio > 0.25f ? new Color(235, 168, 48, 235) : new Color(224, 58, 52, 240));
        int hpFill = (int)MathF.Round((hpW - 2) * hpRatio);
        if (hpFill > 0)
            batcher.Draw(SolidColorTextureCache.GetTexture(hpCol), new Rectangle(hpX + 1, hpY + 1, hpFill, hpH - 2), whiteHue);
        DrawHudText(batcher, hpX + hpW / 2, hpY - 2, $"船体 {_navalHelm.Hull}/{_navalHelm.MaxHull}", 0x0481, centered: true);

        // ============================================================
        // 3. BOTTOM-CENTER COMPACT GUNNERY & ACTION BAR
        // ============================================================
        int barTotalW = Math.Min(vp.Width - 28, 616);
        int barTotalH = 68;
        int barX = vp.X + (vp.Width - barTotalW) / 2;
        int barY = vp.Bottom - barTotalH - 12;
        DrawHudRect(batcher, barX, barY, barTotalW, barTotalH, new Color(14, 20, 30, 212), new Color(196, 158, 86, 225), whiteHue);

        // Top row: concise Sailing Mode badge + Controls hint + Port/Starboard readiness (fits cleanly >=800px)
        string portState = _navalHelm.PortCdSec > 0.05f ? $"左:{_navalHelm.PortCdSec:0.0}s" : (_navalHelm.PortPerfectReady ? "左:★+15%" : "左:就绪");
        string starState = _navalHelm.StarCdSec > 0.05f ? $"右:{_navalHelm.StarCdSec:0.0}s" : (_navalHelm.StarboardPerfectReady ? "右:★+15%" : "右:就绪");
        string topLine = $"航行模式 | WASD操舵 · 左键炮 · 右键快装 · [G]自由 | {portState} {starState}";
        DrawHudText(batcher, barX + 8, barY + 6, topLine, 0x0035, centered: false);

        // Bottom row: Clickable buttons (Ammo 1/2/3, Range -/+, Q/E/X/Minimal/FreeMode/Leave)
        int bxCur = barX + 6;
        int byRow = barY + 28;
        int btnH = 30;
        int rightEdge = barX + barTotalW - 4;

        // Ammo buttons 1/2/3
        AddHudActionButton(batcher, ref bxCur, byRow, 60, btnH, $"[1]铁{_navalHelm.AmmoIron}", _navalHelm.SelectedAmmo == 0, 1, 0, whiteHue);
        AddHudActionButton(batcher, ref bxCur, byRow, 60, btnH, $"[2]霰{_navalHelm.AmmoGrape}", _navalHelm.SelectedAmmo == 1, 1, 1, whiteHue);
        AddHudActionButton(batcher, ref bxCur, byRow, 60, btnH, $"[3]火{_navalHelm.AmmoFire}", _navalHelm.SelectedAmmo == 2, 1, 2, whiteHue);

        bxCur += 2;
        // Range - / readout / +
        AddHudActionButton(batcher, ref bxCur, byRow, 20, btnH, "-", false, 2, -1, whiteHue);
        var rngRect = new Rectangle(bxCur, byRow, 42, btnH);
        DrawHudRect(batcher, rngRect.X, rngRect.Y, rngRect.Width, rngRect.Height, new Color(22, 28, 40, 220), new Color(118, 108, 84, 200), whiteHue);
        DrawHudText(batcher, rngRect.Center.X, rngRect.Y + 6, $"{_navalHelm.AutoRange}格", 0x0035, centered: true);
        bxCur += rngRect.Width + 2;
        AddHudActionButton(batcher, ref bxCur, byRow, 20, btnH, "+", false, 2, +1, whiteHue);

        bxCur += 2;
        // Utility buttons (all compact so even 800px viewports show 极简, [G]自由 & 离舵!)
        if (bxCur + 42 <= rightEdge)
            AddHudActionButton(batcher, ref bxCur, byRow, 42, btnH, "[Q]修", false, 3, 2, whiteHue);
        if (bxCur + 42 <= rightEdge)
            AddHudActionButton(batcher, ref bxCur, byRow, 42, btnH, "[E]弹", false, 3, 3, whiteHue);
        if (bxCur + 42 <= rightEdge)
            AddHudActionButton(batcher, ref bxCur, byRow, 42, btnH, "[X]锚", _navalHelm.Anchored, 3, 1, whiteHue);
        if (bxCur + 40 <= rightEdge)
            AddHudActionButton(batcher, ref bxCur, byRow, 40, btnH, "极简", IsMinimalNavalGuidanceEnabled(), 5, 0, whiteHue);
        if (bxCur + 56 <= rightEdge)
            AddHudActionButton(batcher, ref bxCur, byRow, 56, btnH, "[G]自由", false, 3, 5, whiteHue);
        if (bxCur + 40 <= rightEdge)
            AddHudActionButton(batcher, ref bxCur, byRow, 40, btnH, "离舵", false, 3, 0, whiteHue);

        batcher.End();
    }

    private void AddHudActionButton(
        UltimaBatcher2D batcher,
        ref int x,
        int y,
        int w,
        int h,
        string label,
        bool active,
        byte kind,
        int arg,
        Vector3 whiteHue)
    {
        var rect = new Rectangle(x, y, w, h);
        bool hovered = rect.Contains(Mouse.Position);
        Color bg = active
            ? new Color(172, 122, 36, 235)
            : (hovered ? new Color(48, 62, 86, 235) : new Color(24, 32, 46, 220));
        Color border = active
            ? new Color(255, 224, 112, 255)
            : (hovered ? new Color(214, 186, 124, 240) : new Color(102, 114, 134, 195));

        DrawHudRect(batcher, rect.X, rect.Y, rect.Width, rect.Height, bg, border, whiteHue);
        DrawHudText(batcher, rect.Center.X, rect.Y + 6, label, active ? (ushort)0x0481 : (ushort)0x03B2, centered: true);
        _navalHudButtons.Add(new NavalHudButton(rect, kind, arg));
        x += w + 3;
    }

    private static void DrawHudRect(UltimaBatcher2D batcher, int x, int y, int w, int h, Color bg, Color border, Vector3 whiteHue)
    {
        batcher.Draw(SolidColorTextureCache.GetTexture(bg), new Rectangle(x, y, w, h), whiteHue);
        Texture2D bTex = SolidColorTextureCache.GetTexture(border);
        batcher.Draw(bTex, new Rectangle(x, y, w, 1), whiteHue);
        batcher.Draw(bTex, new Rectangle(x, y + h - 1, w, 1), whiteHue);
        batcher.Draw(bTex, new Rectangle(x, y, 1, h), whiteHue);
        batcher.Draw(bTex, new Rectangle(x + w - 1, y, 1, h), whiteHue);
    }

    private static void DrawHudLine(UltimaBatcher2D batcher, Vector2 a, Vector2 b, float thickness, Color color, Vector3 whiteHue)
    {
        Vector2 d = b - a;
        float len = d.Length();
        if (len < 0.5f) return;
        float angle = MathF.Atan2(d.Y, d.X);
        batcher.Draw(
            SolidColorTextureCache.GetTexture(color),
            a,
            null,
            whiteHue,
            angle,
            new Vector2(0f, 0.5f),
            new Vector2(len, thickness),
            SpriteEffects.None,
            0f);
    }

    private void DrawHudPill(UltimaBatcher2D batcher, int cx, int cy, string text, Color bg, Color border, ushort fontHue, Vector3 whiteHue)
    {
        RenderedText rt = GetOrCreateNavalHudText(text, fontHue);
        int w = rt.Width + 14;
        int h = rt.Height + 6;
        int x = cx - w / 2;
        int y = cy - h / 2;
        DrawHudRect(batcher, x, y, w, h, bg, border, whiteHue);
        rt.Draw(batcher, x + 7, y + 3, 1f);
    }

    private void DrawHudText(UltimaBatcher2D batcher, int x, int y, string text, ushort fontHue, bool centered)
    {
        if (string.IsNullOrEmpty(text))
            return;
        RenderedText rt = GetOrCreateNavalHudText(text, fontHue);
        int drawX = centered ? x - rt.Width / 2 : x;
        rt.Draw(batcher, drawX, y, 1f);
    }

    private RenderedText GetOrCreateNavalHudText(string text, ushort fontHue)
    {
        string key = $"{fontHue}:{text}";
        if (_navalHudLabelCache.TryGetValue(key, out RenderedText rt))
            return rt;

        if (_navalHudLabelCache.Count > 192)
        {
            foreach (var old in _navalHudLabelCache.Values)
                old.Destroy();
            _navalHudLabelCache.Clear();
        }

        rt = RenderedText.Create(text, fontHue, 1, isunicode: true, style: FontStyle.BlackBorder);
        _navalHudLabelCache[key] = rt;
        return rt;
    }

    private void DisposeNavalHelm()
    {
        foreach (var rt in _navalHudLabelCache.Values)
            rt.Destroy();
        _navalHudLabelCache.Clear();
        _navalHudButtons.Clear();
        _navalHelm = default;
        _navalLeftDown = false;
        _navalLeftHoldSec = 0f;
    }
}
