// SPDX-License-Identifier: BSD-2-Clause

using System;
using System.Collections.Generic;
using System.Diagnostics;
using ClassicUO.Configuration;
using ClassicUO.Game.GameObjects;
using ClassicUO.Game.Managers;
using ClassicUO.Game.UI.Gumps;
using ClassicUO.Renderer;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace ClassicUO.Game.Scenes;

public partial class GameScene
{
    internal struct RiftExpeditionStateData
    {
        public bool Active;
        public byte Depth;
        public byte MaxDepth;
        public ushort Mutations;
        public byte ObjDone;
        public byte ObjTotal;
        public ushort WagerBonusPct;
        public ushort MinX, MinY, MaxX, MaxY;
        public string SliceName;
        public string ObjectiveText;
    }

    internal struct RiftBossHudData
    {
        public bool Active;
        public uint BossSerial;
        public byte HpPct;
        public float DisplayLagPct;
        public ushort Traits;
        public ushort AllWeaknesses;
        public ushort UnlockedWeaknesses;
        public float CastRemainSec;
        public float CastTotalSec;
        public bool Interruptible;
        public string BossName;
        public string CastName;
    }

    internal struct RiftEntityTraitData
    {
        public byte Rank;
        public ushort Traits;
        public uint OwnerSerial;
        public bool LockedToOther;
        public string Title;
        public double ExpireSec;
    }

    internal struct RiftWorldTelegraphData
    {
        public byte EffectType;
        public int X, Y, Z;
        public byte RadiusTiles;
        public float AgeSec;
        public float DurationSec;
        public string Label;
    }

    internal struct RiftWorldTetherData
    {
        public byte TetherType;
        public int SrcX, SrcY, SrcZ;
        public int DstX, DstY, DstZ;
        public float AgeSec;
        public float DurationSec;
        public string Hint;
    }

    internal struct RiftFogGateData
    {
        public bool Active;
        public uint GateSerial;
        public int X1, Y1, X2, Y2, Z;
        public bool Locked;
        public bool CanRequestJoin;
        public byte BossHpPct;
        public string OwnerName;
    }

    internal struct RiftLootBeamData
    {
        public uint ItemSerial;
        public byte Rarity;
        public int X, Y, Z;
        public string Label;
    }

    internal struct RiftAutomapPoiData
    {
        public byte PoiType;
        public int X, Y;
    }

    internal RiftExpeditionStateData RiftState;
    internal RiftBossHudData RiftBossHud;
    internal RiftFogGateData RiftFogGate;
    internal readonly Dictionary<uint, RiftEntityTraitData> RiftEntityTraits = new();
    internal readonly List<RiftWorldTelegraphData> RiftTelegraphs = new();
    internal readonly List<RiftWorldTetherData> RiftTethers = new();
    internal readonly Dictionary<uint, RiftLootBeamData> RiftLootBeams = new();
    internal readonly List<(Rectangle Rect, uint Serial)> RiftLootLabelHitboxes = new();
    internal readonly Dictionary<ushort, RiftAutomapPoiData> RiftAutomapPois = new();
    internal readonly HashSet<int> RiftExploredCells = new();

    private long _lastRiftUpdateTs;
    private float _riftAnimTime;
    private float _riftLootToastSec;
    private readonly Dictionary<string, RenderedText> _riftLabelCache = new();

    private bool HasAnyRiftVisuals =>
        RiftState.Active || RiftBossHud.Active || RiftFogGate.Active
        || RiftEntityTraits.Count > 0 || RiftTelegraphs.Count > 0
        || RiftTethers.Count > 0 || RiftLootBeams.Count > 0;

    internal void UpdateRiftExpeditionState(
        bool active, byte depth, byte maxDepth, ushort mutations, byte objDone, byte objTotal,
        ushort wagerBonusPct, ushort minX, ushort minY, ushort maxX, ushort maxY,
        string sliceName, string objectiveText)
    {
        bool sliceChanged = !RiftState.Active || RiftState.SliceName != sliceName || RiftState.Depth != depth;
        RiftState = new RiftExpeditionStateData
        {
            Active = active,
            Depth = depth,
            MaxDepth = maxDepth,
            Mutations = mutations,
            ObjDone = objDone,
            ObjTotal = objTotal,
            WagerBonusPct = wagerBonusPct,
            MinX = minX,
            MinY = minY,
            MaxX = maxX,
            MaxY = maxY,
            SliceName = sliceName ?? string.Empty,
            ObjectiveText = objectiveText ?? string.Empty
        };

        if (!active)
        {
            RiftExploredCells.Clear();
            RiftAutomapPois.Clear();
            RiftLootBeams.Clear();
            RiftFogGate.Active = false;
            RiftBossHud.Active = false;
        }
        else if (sliceChanged)
        {
            RiftExploredCells.Clear();
        }

        EnsureRiftHudGump();
    }

    internal void UpdateRiftBossHud(
        bool active, uint bossSerial, byte hpPct, ushort traits, ushort allWeak, ushort unlockedWeak,
        ushort castRemainMs, ushort castTotalMs, bool interruptible, string bossName, string castName)
    {
        float prevLag = RiftBossHud.Active && RiftBossHud.BossSerial == bossSerial ? RiftBossHud.DisplayLagPct : hpPct;
        if (hpPct > prevLag) prevLag = hpPct;

        RiftBossHud = new RiftBossHudData
        {
            Active = active,
            BossSerial = bossSerial,
            HpPct = hpPct,
            DisplayLagPct = prevLag,
            Traits = traits,
            AllWeaknesses = allWeak,
            UnlockedWeaknesses = unlockedWeak,
            CastRemainSec = castRemainMs / 1000f,
            CastTotalSec = castTotalMs / 1000f,
            Interruptible = interruptible,
            BossName = bossName ?? string.Empty,
            CastName = castName ?? string.Empty
        };

        EnsureRiftHudGump();
    }

    internal void UpdateRiftEntityTraits(uint serial, byte rank, ushort traits, uint ownerSerial, bool lockedToOther, string title)
    {
        double nowSec = Stopwatch.GetTimestamp() / (double)Stopwatch.Frequency;
        RiftEntityTraits[serial] = new RiftEntityTraitData
        {
            Rank = rank,
            Traits = traits,
            OwnerSerial = ownerSerial,
            LockedToOther = lockedToOther,
            Title = title ?? string.Empty,
            ExpireSec = nowSec + 8.0
        };
    }

    internal void SpawnRiftWorldTelegraph(byte effectType, ushort x, ushort y, sbyte z, byte radiusTiles, ushort durationMs, string label)
    {
        RiftTelegraphs.Add(new RiftWorldTelegraphData
        {
            EffectType = effectType,
            X = x,
            Y = y,
            Z = z,
            RadiusTiles = Math.Max((byte)1, radiusTiles),
            AgeSec = 0f,
            DurationSec = Math.Max(0.35f, durationMs / 1000f),
            Label = label ?? string.Empty
        });

        // Subtle camera shake on Boss shockwave impact
        if (effectType == 5)
            _navalShakeMagnitude = Math.Max(_navalShakeMagnitude, 5.5f);
    }

    internal void SpawnRiftWorldTether(byte tetherType, ushort srcX, ushort srcY, sbyte srcZ, ushort dstX, ushort dstY, sbyte dstZ, ushort durationMs, string hint)
    {
        RiftTethers.Add(new RiftWorldTetherData
        {
            TetherType = tetherType,
            SrcX = srcX,
            SrcY = srcY,
            SrcZ = srcZ,
            DstX = dstX,
            DstY = dstY,
            DstZ = dstZ,
            AgeSec = 0f,
            DurationSec = Math.Max(0.4f, durationMs / 1000f),
            Hint = hint ?? string.Empty
        });
    }

    internal void UpdateRiftFogGateState(
        bool active, uint gateSerial, ushort x1, ushort y1, ushort x2, ushort y2, sbyte z,
        bool locked, bool canRequestJoin, byte bossHpPct, string ownerName)
    {
        RiftFogGate = new RiftFogGateData
        {
            Active = active,
            GateSerial = gateSerial,
            X1 = x1,
            Y1 = y1,
            X2 = x2,
            Y2 = y2,
            Z = z,
            Locked = locked,
            CanRequestJoin = canRequestJoin,
            BossHpPct = bossHpPct,
            OwnerName = ownerName ?? string.Empty
        };

        EnsureRiftHudGump();
    }

    internal void UpdateRiftLootBeam(bool active, uint itemSerial, byte rarity, ushort x, ushort y, sbyte z, string label)
    {
        if (!active)
        {
            RiftLootBeams.Remove(itemSerial);
            return;
        }

        RiftLootBeams[itemSerial] = new RiftLootBeamData
        {
            ItemSerial = itemSerial,
            Rarity = rarity,
            X = x,
            Y = y,
            Z = z,
            Label = label ?? string.Empty
        };
        _riftLootToastSec = 2.0f;
        EnsureRiftHudGump();
    }

    internal void UpdateRiftAutomapPoi(bool clearAll, ushort poiId, byte poiType, ushort x, ushort y, bool active)
    {
        if (clearAll)
            RiftAutomapPois.Clear();

        if (!active)
        {
            RiftAutomapPois.Remove(poiId);
            return;
        }

        if (poiId != 0)
        {
            RiftAutomapPois[poiId] = new RiftAutomapPoiData { PoiType = poiType, X = x, Y = y };
        }
    }

    private void EnsureRiftHudGump()
    {
        if (_world == null)
            return;

        bool needHud = RiftState.Active || RiftBossHud.Active || RiftFogGate.Active || RiftLootBeams.Count > 0;
        var existing = UIManager.GetGump<RiftExpeditionHudGump>();
        if (needHud && existing == null)
        {
            UIManager.Add(new RiftExpeditionHudGump(_world));
        }
        else if (!needHud && existing != null)
        {
            existing.Dispose();
        }
    }

    private void UpdateRiftExpedition()
    {
        long nowTs = Stopwatch.GetTimestamp();
        if (_lastRiftUpdateTs == 0)
            _lastRiftUpdateTs = nowTs;
        float dt = (float)((nowTs - _lastRiftUpdateTs) / (double)Stopwatch.Frequency);
        _lastRiftUpdateTs = nowTs;
        if (dt <= 0f || dt > 0.25f) dt = 0.016f;
        _riftAnimTime += dt;

        if (_riftLootToastSec > 0f)
            _riftLootToastSec = Math.Max(0f, _riftLootToastSec - dt);

        if (RiftBossHud.Active)
        {
            if (RiftBossHud.DisplayLagPct > RiftBossHud.HpPct)
                RiftBossHud.DisplayLagPct = Math.Max(RiftBossHud.HpPct, RiftBossHud.DisplayLagPct - dt * 24f);
            if (RiftBossHud.CastRemainSec > 0f)
                RiftBossHud.CastRemainSec = Math.Max(0f, RiftBossHud.CastRemainSec - dt);
        }

        for (int i = RiftTelegraphs.Count - 1; i >= 0; i--)
        {
            var t = RiftTelegraphs[i];
            t.AgeSec += dt;
            if (t.AgeSec >= t.DurationSec)
                RiftTelegraphs.RemoveAt(i);
            else
                RiftTelegraphs[i] = t;
        }

        for (int i = RiftTethers.Count - 1; i >= 0; i--)
        {
            var te = RiftTethers[i];
            te.AgeSec += dt;
            if (te.AgeSec >= te.DurationSec)
                RiftTethers.RemoveAt(i);
            else
                RiftTethers[i] = te;
        }

        if (RiftEntityTraits.Count > 0)
        {
            double nowSec = nowTs / (double)Stopwatch.Frequency;
            List<uint> expired = null;
            foreach (var kv in RiftEntityTraits)
            {
                if (nowSec > kv.Value.ExpireSec)
                {
                    expired ??= new List<uint>();
                    expired.Add(kv.Key);
                }
            }
            if (expired != null)
            {
                for (int i = 0; i < expired.Count; i++)
                    RiftEntityTraits.Remove(expired[i]);
            }
        }

        // Reveal Fog-of-War Automap cells around the player inside active slice
        if (RiftState.Active && _world?.Player != null)
        {
            int px = _world.Player.X;
            int py = _world.Player.Y;
            const int revealRadius = 9;
            for (int dx = -revealRadius; dx <= revealRadius; dx++)
            {
                for (int dy = -revealRadius; dy <= revealRadius; dy++)
                {
                    if (dx * dx + dy * dy > revealRadius * revealRadius)
                        continue;
                    int tx = px + dx;
                    int ty = py + dy;
                    if (tx >= RiftState.MinX && tx <= RiftState.MaxX && ty >= RiftState.MinY && ty <= RiftState.MaxY)
                        RiftExploredCells.Add((tx << 16) | (ty & 0xFFFF));
                }
            }
        }
    }

    private void DisposeRiftExpedition()
    {
        foreach (var rt in _riftLabelCache.Values)
            rt.Destroy();
        _riftLabelCache.Clear();
        RiftEntityTraits.Clear();
        RiftTelegraphs.Clear();
        RiftTethers.Clear();
        RiftLootBeams.Clear();
        RiftAutomapPois.Clear();
        RiftExploredCells.Clear();
    }

    private void DrawRiftWorldOverlay(UltimaBatcher2D batcher)
    {
        if (!HasAnyRiftVisuals || _world == null)
            return;

        EnsureNavalTextures(batcher.GraphicsDevice);

        bool hazard = RiftTelegraphs.Count > 0;

        // Identity rings stay quiet, and hide while a real hazard is on the ground.
        foreach (var kv in RiftEntityTraits)
        {
            Mobile mob = _world.Mobiles.Get(kv.Key);
            if (mob == null || mob.IsDestroyed || hazard)
                continue;

            var tr = kv.Value;
            if ((tr.Traits & 1) == 0)
                continue;

            float mx = mob.X + mob.Offset.X / 44f;
            float my = mob.Y + mob.Offset.Y / 44f;
            float mz = mob.Z + 8f;
            float depth = RenderDepth.At(mob.X + mob.Y, mob.Z + 4);
            float pulse = 0.65f + 0.35f * MathF.Sin(_riftAnimTime * 3.2f);
            int alpha = (int)(36 + 18 * pulse);
            DrawNavalTaperedArc(
                batcher, mx, my, mz, tr.Rank == 3 ? 1.05f : 0.8f,
                -0.35f, 1.05f, 8, 1.8f,
                new Color(168, 112, 176, alpha), depth);
        }

        for (int i = 0; i < RiftTelegraphs.Count; i++)
        {
            var t = RiftTelegraphs[i];
            float depth = RenderDepth.At(t.X + t.Y + t.RadiusTiles, t.Z + 6);
            DrawRiftHazardCracks(batcher, t, depth);
        }

        for (int i = 0; i < RiftTethers.Count; i++)
        {
            var te = RiftTethers[i];
            float depth = RenderDepth.At(Math.Max(te.SrcX + te.SrcY, te.DstX + te.DstY), Math.Max(te.SrcZ, te.DstZ) + 12);
            DrawRiftEnergyTether(batcher, te, depth);
        }

        // 4. Translucent Rune Fog Gate Barrier across doorway [X1,Y1] -> [X2,Y2]
        if (RiftFogGate.Active)
        {
            Vector2 g0 = WorldToNavalScreen(RiftFogGate.X1, RiftFogGate.Y1, RiftFogGate.Z);
            Vector2 g1 = WorldToNavalScreen(RiftFogGate.X2, RiftFogGate.Y2, RiftFogGate.Z);
            float depth = RenderDepth.At(Math.Max(RiftFogGate.X1 + RiftFogGate.Y1, RiftFogGate.X2 + RiftFogGate.Y2), RiftFogGate.Z + 16);
            Color barrierCol = RiftFogGate.Locked
                ? new Color(196, 62, 186, 175)   // Violet-crimson Trial Locked
                : new Color(84, 206, 248, 165);  // Cyan-violet Open Co-op Window

            for (int r = 0; r < 4; r++)
            {
                float h = 8f + r * 10f + 3f * MathF.Sin(_riftAnimTime * 2.2f + r);
                Color band = new(barrierCol.R, barrierCol.G, barrierCol.B, (byte)(48 + r * 10));
                DrawNavalSegment(batcher, g0 - new Vector2(0, h), g1 - new Vector2(0, h), 2.4f, band, depth);
            }
        }
    }

    private void DrawRiftDynamicLights(UltimaBatcher2D batcher)
    {
        if (!HasAnyRiftVisuals || _navalFlashLightTex == null)
            return;

        if (RiftFogGate.Active)
        {
            Vector2 mid = WorldToNavalScreen((RiftFogGate.X1 + RiftFogGate.X2) * 0.5f, (RiftFogGate.Y1 + RiftFogGate.Y2) * 0.5f, RiftFogGate.Z + 12f);
            Color c = RiftFogGate.Locked ? new Color(180, 56, 210, 170) : new Color(82, 196, 240, 160);
            DrawNavalCentered(batcher, _navalFlashLightTex, null, mid, c, 0f, new Vector2(1.4f, 1.4f), 0f);
        }

        foreach (var beam in RiftLootBeams.Values)
        {
            Vector2 pos = WorldToNavalScreen(beam.X, beam.Y, beam.Z + 10f);
            Color c = beam.Rarity >= 3 ? new Color(255, 204, 72, 190) : new Color(188, 96, 255, 175);
            DrawNavalCentered(batcher, _navalFlashLightTex, null, pos, c, 0f, new Vector2(1.1f, 1.1f), 0f);
        }
    }

    private void DrawRiftPostLightingOverlay(UltimaBatcher2D batcher, Matrix presentScaleMatrix)
    {
        if (!HasAnyRiftVisuals)
            return;

        EnsureNavalTextures(batcher.GraphicsDevice);

        // Emissive vertical Personal Loot Beams (only visible to owner!)
        if (RiftLootBeams.Count > 0)
        {
            Matrix transform = Matrix.CreateTranslation(-_navalShakeOffset.X, -_navalShakeOffset.Y, 0f) * Camera.ViewTransformMatrix * presentScaleMatrix;
            batcher.Begin(null, transform);
            batcher.SetBlendState(BlendState.Additive);

            foreach (var beam in RiftLootBeams.Values)
            {
                Vector2 foot = WorldToNavalScreen(beam.X, beam.Y, beam.Z);
                float pulse = 0.85f + 0.15f * MathF.Sin(_riftAnimTime * 5.0f + beam.ItemSerial);
                float height = beam.Rarity >= 3 ? 88f : (beam.Rarity == 2 ? 72f : 58f);
                Color outer = beam.Rarity >= 3
                    ? new Color(255, 204, 72, (int)(150 * pulse))
                    : (beam.Rarity == 2 ? new Color(176, 112, 196, (int)(140 * pulse)) : new Color(120, 176, 186, (int)(130 * pulse)));

                DrawNavalSegment(batcher, foot, foot - new Vector2(0, height), 8f, new Color(outer.R, outer.G, outer.B, outer.A / 3), 0f);
                DrawNavalSegment(batcher, foot, foot - new Vector2(0, height * 0.92f), 2.4f, new Color(255, 244, 220, outer.A), 0f);
                DrawNavalCentered(batcher, _navalSoftCircleTex, null, foot, outer, 0f, new Vector2(0.42f, 0.22f), 0f);
            }

            batcher.SetBlendState(null);
            batcher.End();
        }
    }

    private void DrawRiftWorldLabels(UltimaBatcher2D batcher)
    {
        if (!HasAnyRiftVisuals || _world == null)
            return;

        batcher.Begin();
        Vector3 whiteHue = ShaderHueTranslator.GetHueVector(0);

        DrawRiftEdgeCue(batcher, whiteHue);

        foreach (var kv in RiftEntityTraits)
        {
            if (!kv.Value.LockedToOther)
                continue;
            Mobile mob = _world.Mobiles.Get(kv.Key);
            if (mob == null || mob.IsDestroyed)
                continue;

            Vector2 screen = WorldToRiftViewport(mob.X, mob.Y, mob.Z + 22);
            if (!Camera.Bounds.Contains((int)screen.X, (int)screen.Y))
                continue;

            DrawRiftBadge(
                batcher, (int)screen.X, (int)screen.Y - 18,
                TazLang.IsSimplifiedChinese ? "锁定" : "Locked",
                new Color(36, 30, 25, 210), new Color(128, 103, 71, 220), 0x0035);
        }

        if (RiftState.Active)
        {
            for (int i = 0; i < RiftTelegraphs.Count; i++)
            {
                var t = RiftTelegraphs[i];
                if (t.EffectType != 3)
                    continue;
                Vector2 screen = WorldToRiftViewport(t.X, t.Y, t.Z + 12);
                if (!Camera.Bounds.Contains((int)screen.X, (int)screen.Y))
                    continue;
                int sec = Math.Max(0, (int)MathF.Ceiling(t.DurationSec - t.AgeSec));
                string mark = TazLang.IsSimplifiedChinese ? $"骨印 {sec}" : $"Bone {sec}";
                DrawRiftBadge(batcher, (int)screen.X, (int)screen.Y - 8, mark, new Color(36, 30, 25, 200), new Color(128, 103, 71, 200), 0x0035);
            }
        }

        RiftLootLabelHitboxes.Clear();
        foreach (var beam in RiftLootBeams.Values)
        {
            Vector2 screen = WorldToRiftViewport(beam.X, beam.Y, beam.Z + 8);
            if (!Camera.Bounds.Contains((int)screen.X, (int)screen.Y))
                continue;
            Color bCol = beam.Rarity >= 3 ? new Color(196, 154, 72, 220) : new Color(128, 103, 71, 210);
            string label = FormatRiftLootLabel(beam.Label);
            Rectangle rect = DrawRiftBadge(batcher, (int)screen.X, (int)screen.Y - 16, label, new Color(36, 30, 25, 220), bCol, 0x0035);
            if (!rect.IsEmpty)
                RiftLootLabelHitboxes.Add((rect, beam.ItemSerial));
        }

        if (_riftLootToastSec > 0f)
        {
            int cx = Camera.Bounds.X + Camera.Bounds.Width / 2;
            string toast = TazLang.IsSimplifiedChinese
                ? "个人战利品已锁定 · 0% 稀释"
                : "Personal loot locked · 0% dilution";
            DrawRiftBadge(batcher, cx, Camera.Bounds.Y + 46, toast, new Color(36, 30, 25, 220), new Color(128, 103, 71, 230), 0x0035);
        }

        batcher.End();
    }

    private Vector2 WorldToRiftViewport(float wx, float wy, float wz)
    {
        Vector2 worldPt = WorldToNavalScreen(wx, wy, wz);
        Vector2 screenPt = Vector2.Transform(worldPt, Camera.ViewTransformMatrix);
        return new Vector2(Camera.Bounds.X + screenPt.X, Camera.Bounds.Y + screenPt.Y);
    }

    private Rectangle DrawRiftBadge(UltimaBatcher2D batcher, int centerX, int centerY, string text, Color bg, Color border, ushort fontHue)
    {
        if (string.IsNullOrEmpty(text))
            return Rectangle.Empty;

        string key = $"{fontHue}:{text}";
        if (!_riftLabelCache.TryGetValue(key, out RenderedText rt))
        {
            if (_riftLabelCache.Count > 128)
            {
                foreach (var old in _riftLabelCache.Values)
                    old.Destroy();
                _riftLabelCache.Clear();
            }
            rt = RenderedText.Create(text, fontHue, 1, isunicode: true, style: FontStyle.BlackBorder, clientUi: true, clientUiSize: 14);
            _riftLabelCache[key] = rt;
        }

        int padX = 8;
        int padY = 4;
        int w = rt.Width + padX * 2;
        int h = rt.Height + padY * 2;
        int x = centerX - w / 2;
        int y = centerY - h / 2;

        Vector3 neutral = ShaderHueTranslator.GetHueVector(0);
        Texture2D fill = SolidColorTextureCache.GetTexture(new Color(36, 30, 25, 220));
        Texture2D edge = SolidColorTextureCache.GetTexture(new Color(128, 103, 71, 230));
        batcher.Draw(fill, new Rectangle(x, y, w, h), neutral);
        batcher.DrawRectangle(edge, x, y, w, h, neutral);
        batcher.Draw(SolidColorTextureCache.GetTexture(border), new Rectangle(x, y, 3, h), neutral);
        rt.Draw(batcher, x + padX, y + padY);
        return new Rectangle(x, y, w, h);
    }

    internal enum RiftViewerRole
    {
        None = 0,
        Participant = 1,
        SpectatorLocked = 2,
        SpectatorOpen = 3
    }

    internal RiftViewerRole RiftViewerRoleNow() =>
        ResolveRiftViewerRole(RiftState.Active, RiftFogGate.Active, RiftFogGate.Locked, RiftFogGate.CanRequestJoin);

    internal static RiftViewerRole ResolveRiftViewerRole(bool expeditionActive, bool fogActive, bool fogLocked, bool canRequestJoin)
    {
        if (expeditionActive)
            return RiftViewerRole.Participant;
        if (!fogActive)
            return RiftViewerRole.None;
        if (!fogLocked && canRequestJoin)
            return RiftViewerRole.SpectatorOpen;
        return RiftViewerRole.SpectatorLocked;
    }

    internal static bool RiftShowsInterrupt(RiftViewerRole role, bool interruptible, float remainSec, float totalSec) =>
        role == RiftViewerRole.Participant && interruptible && remainSec > 0f && totalSec > 0f;

    internal static string FormatRiftTraitsInline(ushort traits)
    {
        if (traits == 0) return string.Empty;
        bool zh = TazLang.IsSimplifiedChinese;
        var list = new List<string>(4);
        if ((traits & 1) != 0) list.Add(zh ? "噬法" : "[SPELL-EATER]");
        if ((traits & 2) != 0) list.Add(zh ? "灵魂链接" : "[SOUL-LINKED]");
        if ((traits & 4) != 0) list.Add(zh ? "地形汲取" : "[TERRAIN-BOUND]");
        if ((traits & 8) != 0) list.Add(zh ? "放逐" : "[BANISHING]");
        if ((traits & 16) != 0) list.Add(zh ? "铁意志" : "[IRON-WILLED]");
        if ((traits & 32) != 0) list.Add(zh ? "暗影" : "[SHADOW-VEILED]");
        return string.Join(" ", list);
    }

    internal static string FormatRiftMutationsInline(ushort muts)
    {
        if (muts == 0) return TazLang.IsSimplifiedChinese ? "无" : "NONE";
        bool zh = TazLang.IsSimplifiedChinese;
        var list = new List<string>(4);
        if ((muts & 1) != 0) list.Add(zh ? "亡灵复生" : "RESTLESS DEAD");
        if ((muts & 2) != 0) list.Add(zh ? "银器共鸣" : "SILVER RESONANCE");
        if ((muts & 4) != 0) list.Add(zh ? "深暗" : "DEEP DARK");
        if ((muts & 8) != 0) list.Add(zh ? "奥术涌动" : "ARCANE SURGE");
        return string.Join(" · ", list);
    }

    internal static string FormatRiftWeaknessInline(ushort allW, ushort unlockedW)
    {
        if (allW == 0 || unlockedW == 0) return string.Empty;
        bool zh = TazLang.IsSimplifiedChinese;
        var list = new List<string>(3);
        void Check(ushort bit, string zhLabel, string enLabel)
        {
            if ((allW & bit) == 0 || (unlockedW & bit) == 0) return;
            list.Add(zh ? $"已验证 · {zhLabel}" : $"[WEAK: {enLabel}]");
        }
        Check(1, "拉离锚点", "PULL FROM LAVA/ANCHOR");
        Check(2, "银武器", "SILVER WEAPONS");
        Check(4, "打断施法", "INTERRUPT CAST");
        Check(8, "不谐", "DISCORDANCE");
        return string.Join(" ", list);
    }

    internal static string FormatRiftPlaceName(string name)
    {
        if (string.IsNullOrWhiteSpace(name))
            return TazLang.IsSimplifiedChinese ? "裂隙" : "Rift";
        if (!TazLang.IsSimplifiedChinese)
            return name;
        return name.Trim() switch
        {
            "Vordo's Crypt" or "vordo_crypt" => "沃多墓穴",
            "Clues Blood Sanctum" or "clues_shrine" => "血池神龛",
            "Tower of Brass" or "tower_brass" => "黄铜之塔",
            "Clues Lava Hoard" or "clues_lava" => "熔岩宝库",
            "Frozen Depths" or "frozen_depths" => "冰封深渊",
            "Ancient Pyramid" or "ancient_pyramid" => "古代遗迹",
            "Caverns of Poseidon" or "poseidon_cavern" => "海神洞窟",
            "Dungeon Wrong" or "dungeon_wrong" => "错误地城",
            _ => name
        };
    }

    internal static string FormatRiftBossName(string name)
    {
        if (string.IsNullOrWhiteSpace(name))
            return TazLang.IsSimplifiedChinese ? "试炼首领" : "Trial lord";
        if (!TazLang.IsSimplifiedChinese)
            return name;
        string key = name.Trim().ToUpperInvariant();
        if (key.Contains("BALGRATH")) return "巴尔格拉斯 · 灰烬魔神";
        if (key.Contains("MALAKOR")) return "马拉科尔 · 巫妖君王";
        if (key.Contains("IGNIS")) return "伊格尼斯 · 深渊炎龙";
        if (key.Contains("VEXIS")) return "维克西斯 · 鲜血泰坦";
        if (key.Contains("KAZAR")) return "卡扎尔 · 符文石像鬼";
        return name;
    }

    internal static string FormatRiftCastName(string name)
    {
        bool zh = TazLang.IsSimplifiedChinese;
        if (string.IsNullOrWhiteSpace(name))
            return zh ? "施法" : "Cast";
        string key = name.Trim().ToLowerInvariant();
        if (key is "breath" or "dragon breath") return zh ? "龙息" : "Dragon breath";
        if (key is "blood" or "blood surge") return zh ? "血涌" : "Blood surge";
        if (key is "magma" or "magma eruption") return zh ? "熔岩喷发" : "Magma eruption";
        if (key is "soul" or "soul burst") return zh ? "亡魂震爆" : "Soul burst";
        if (key is "frost" or "frost split") return zh ? "霜裂" : "Frost split";
        if (key is "tide") return zh ? "潮啸" : "Tide";
        if (key is "rune" or "rune shock") return zh ? "符文震荡" : "Rune shock";
        if (key.Contains("abyssal")) return zh ? "深渊震爆" : "Abyssal shockwave";
        if (key.Contains("熔岩") || key.Contains("亡魂") || key.Contains("霜") || key.Contains("潮") || key.Contains("符文") || key.Contains("龙息") || key.Contains("血涌"))
            return name;
        return zh ? "施法" : name;
    }

    internal static string FormatRiftObjective(string objective, byte done, byte total, bool bossAlive)
    {
        bool zh = TazLang.IsSimplifiedChinese;
        if (bossAlive)
            return zh ? "击败首领" : "Defeat the lord";
        if (total > 0 && done >= total)
            return zh ? "已肃清" : "Cleared";
        string label = objective ?? string.Empty;
        if (zh && (label.Length == 0 || label.Contains("UNSEAL", StringComparison.OrdinalIgnoreCase) || label.Contains("rune", StringComparison.OrdinalIgnoreCase)))
            label = "解封";
        else if (!zh && label.Length == 0)
            label = "Unseal";
        return total > 0 ? $"{label} {done}/{total}" : label;
    }

    internal static string FormatRiftLootLabel(string label)
    {
        if (string.IsNullOrWhiteSpace(label))
            return TazLang.IsSimplifiedChinese ? "个人战利品" : "Personal loot";
        string text = label.Replace("(Personal)", "", StringComparison.OrdinalIgnoreCase).Trim();
        if (!TazLang.IsSimplifiedChinese)
            return text;
        if (text.Contains("Ashen", StringComparison.OrdinalIgnoreCase) || text.Contains("Signet", StringComparison.OrdinalIgnoreCase))
            return "灰烬领主印戒";
        if (text.Contains("Silverblade", StringComparison.OrdinalIgnoreCase))
            return "沃多银刃";
        if (text.Contains("Frostwarden", StringComparison.OrdinalIgnoreCase))
            return "霜卫圆盾";
        if (text.Contains("Relic Chest", StringComparison.OrdinalIgnoreCase))
            return "深渊遗匣";
        if (text.Contains("Spoils", StringComparison.OrdinalIgnoreCase))
            return "远征战利";
        if (text.Contains("Rift Key", StringComparison.OrdinalIgnoreCase) || text.Contains("RUNESTONE", StringComparison.OrdinalIgnoreCase))
            return "裂隙密钥";
        return text.Length > 12 ? text[..12] : text;
    }

    private bool PlayerInsideRiftTelegraph()
    {
        if (_world?.Player == null)
            return false;
        int px = _world.Player.X;
        int py = _world.Player.Y;
        for (int i = 0; i < RiftTelegraphs.Count; i++)
        {
            var t = RiftTelegraphs[i];
            int dx = px - t.X;
            int dy = py - t.Y;
            int r = Math.Max(1, (int)t.RadiusTiles);
            if (dx * dx + dy * dy <= r * r)
                return true;
        }
        return false;
    }

    private void DrawRiftEdgeCue(UltimaBatcher2D batcher, Vector3 whiteHue)
    {
        if (!RiftState.Active)
            return;

        bool danger = PlayerInsideRiftTelegraph();
        bool deep = (RiftState.Mutations & 4) != 0;
        if (!danger && !deep)
            return;

        float pulse = 0.5f + 0.5f * MathF.Sin(_riftAnimTime * (danger ? 16f : 2.4f));
        int alpha = danger ? (int)(36 + 18 * pulse) : (int)(28 * pulse);
        if (alpha < 10)
            return;

        Color edge = danger ? new Color(255, 198, 106, alpha) : new Color(140, 168, 176, alpha);
        Texture2D tex = SolidColorTextureCache.GetTexture(edge);
        Rectangle b = Camera.Bounds;
        const int thick = 5;
        batcher.Draw(tex, new Rectangle(b.X, b.Y, b.Width, thick), whiteHue);
        batcher.Draw(tex, new Rectangle(b.X, b.Bottom - thick, b.Width, thick), whiteHue);
        batcher.Draw(tex, new Rectangle(b.X, b.Y, thick, b.Height), whiteHue);
        batcher.Draw(tex, new Rectangle(b.Right - thick, b.Y, thick, b.Height), whiteHue);
    }

    private void DrawRiftHazardCracks(UltimaBatcher2D batcher, RiftWorldTelegraphData t, float depth)
    {
        float life = Math.Clamp(t.AgeSec / Math.Max(0.05f, t.DurationSec), 0f, 1f);
        float grow = 0.4f + 0.6f * life;
        Color crack = t.EffectType switch
        {
            2 => new Color(150, 196, 188, 150),
            3 or 9 => new Color(112, 176, 140, 145),
            6 => new Color(214, 120, 48, 155),
            7 => new Color(150, 36, 36, 150),
            8 => new Color(212, 176, 84, 150),
            _ => new Color(196, 96, 42, 150)
        };
        int seed = t.X * 17 + t.Y * 31 + t.EffectType * 13;
        int rays = t.EffectType == 3 ? 4 : 7;
        float radius = Math.Max(0.6f, t.RadiusTiles * grow);
        float wedge = t.EffectType == 6 ? 0.55f : MathF.Tau;
        float wedgeStart = t.EffectType == 6 ? 0.35f : 0f;
        for (int i = 0; i < rays; i++)
        {
            if (((seed + i) & 1) == 1)
                continue;
            float ang = wedgeStart + (i + 0.37f) * (wedge / rays);
            float len = radius * (0.62f + ((seed >> i) & 3) * 0.1f);
            DrawRiftCrackRay(batcher, t.X, t.Y, t.Z + 1f, ang, len * 0.12f, len * 0.55f, 1.8f, crack, depth);
            if (t.EffectType == 7)
                DrawRiftCrackRay(batcher, t.X, t.Y, t.Z + 1f, ang + 0.2f, len * 0.7f, len * 0.7f + 0.25f, 1.2f, crack, depth);
        }
    }

    private void DrawRiftCrackRay(
        UltimaBatcher2D batcher, float cx, float cy, float cz, float ang, float r0, float r1, float thickness, Color color, float depth)
    {
        Vector2 p0 = WorldToNavalScreen(cx + MathF.Cos(ang) * r0, cy + MathF.Sin(ang) * r0, cz);
        Vector2 p1 = WorldToNavalScreen(cx + MathF.Cos(ang) * r1, cy + MathF.Sin(ang) * r1, cz);
        DrawNavalSegment(batcher, p0, p1, thickness, color, depth);
    }

    private void DrawRiftEnergyTether(UltimaBatcher2D batcher, RiftWorldTetherData te, float depth)
    {
        if (te.TetherType == 7)
        {
            DrawRiftBreathFan(batcher, te, depth);
            return;
        }

        Color line = te.TetherType switch
        {
            2 => new Color(180, 72, 28, 140),
            3 => new Color(168, 120, 196, 90),
            4 => new Color(140, 24, 28, 140),
            5 => new Color(220, 180, 90, 145),
            6 => new Color(80, 170, 130, 125),
            _ => new Color(120, 200, 190, 115)
        };
        bool dashed = te.TetherType == 2;
        float wave = te.TetherType == 4 ? 0.5f : 0.28f;
        float thick = te.TetherType == 1 || te.TetherType == 6 ? 1.3f : 1.7f;
        DrawRiftWavyTether(batcher, te, line, depth, wave, thick, dashed);
        if (te.TetherType == 1 || te.TetherType == 5)
        {
            Vector2 a = WorldToNavalScreen(te.SrcX, te.SrcY, te.SrcZ + 8f);
            Vector2 b = WorldToNavalScreen(te.DstX, te.DstY, te.DstZ + 8f);
            Vector2 n = b - a;
            if (n.LengthSquared() > 1f)
            {
                n.Normalize();
                Vector2 side = new Vector2(-n.Y, n.X) * 5f;
                DrawNavalSegment(batcher, a - side, a + side, 1.4f, line, depth);
                DrawNavalSegment(batcher, b - side, b + side, 1.4f, line, depth);
            }
        }
    }

    private void DrawRiftBreathFan(UltimaBatcher2D batcher, RiftWorldTetherData te, float depth)
    {
        float dx = te.DstX - te.SrcX;
        float dy = te.DstY - te.SrcY;
        float dist = MathF.Max(1.2f, MathF.Sqrt(dx * dx + dy * dy));
        float ang = MathF.Atan2(dy, dx);
        var heat = new Color(214, 120, 48, 150);
        for (int ray = -2; ray <= 2; ray++)
        {
            float a = ang + ray * 0.14f;
            float r0 = dist * 0.15f;
            float r1 = dist * (0.55f + MathF.Abs(ray) * 0.08f);
            DrawRiftCrackRay(batcher, te.SrcX, te.SrcY, te.SrcZ + 1f, a, r0, r1, 1.6f, heat, depth);
        }
    }

    private void DrawRiftWavyTether(
        UltimaBatcher2D batcher, RiftWorldTetherData te, Color line, float depth, float wave, float thick, bool dashed)
    {
        float dx = te.DstX - te.SrcX;
        float dy = te.DstY - te.SrcY;
        float dist = MathF.Sqrt(dx * dx + dy * dy);
        if (dist < 0.25f)
            return;
        int steps = Math.Clamp((int)(dist * 2.4f), 4, 12);
        Vector2 prev = WorldToNavalScreen(te.SrcX, te.SrcY, te.SrcZ + 8f);
        for (int i = 1; i <= steps; i++)
        {
            float u = i / (float)steps;
            float wobble = MathF.Sin(u * 8f + _riftAnimTime * 3.5f + te.SrcX) * wave;
            float px = te.SrcX + dx * u + (-dy / dist) * wobble;
            float py = te.SrcY + dy * u + (dx / dist) * wobble;
            float pz = te.SrcZ + (te.DstZ - te.SrcZ) * u + 8f;
            Vector2 cur = WorldToNavalScreen(px, py, pz);
            if (!dashed || (i & 1) == 0)
                DrawNavalSegment(batcher, prev, cur, thick, line, depth);
            prev = cur;
        }
    }
}
