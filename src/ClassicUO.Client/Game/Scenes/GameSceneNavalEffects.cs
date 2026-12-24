// SPDX-License-Identifier: BSD-2-Clause
using System;
using System.Collections.Generic;
using System.Diagnostics;
using ClassicUO.Game.Data;
using ClassicUO.Game.GameObjects;
using ClassicUO.Game.Managers;
using ClassicUO.Input;
using ClassicUO.Network;
using ClassicUO.Renderer;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace ClassicUO.Game.Scenes;

public partial class GameScene
{
    private const int NAVAL_EXPLOSION_FRAMES = 8;
    private const int NAVAL_EXPLOSION_FRAME_SZ = 96;
    private const int NAVAL_MUZZLE_FRAMES = 6;
    private const int NAVAL_MUZZLE_FRAME_W = 96;
    private const int NAVAL_MUZZLE_FRAME_H = 64;
    private const int NAVAL_GEYSER_FRAMES = 6;
    private const int NAVAL_GEYSER_FRAME_W = 64;
    private const int NAVAL_GEYSER_FRAME_H = 112;
    private const int NAVAL_SMOKE_VARIANTS = 4;
    private const int NAVAL_SMOKE_SZ = 64;

    // Premultiplied (DrawWorld) textures
    private Texture2D _navalSmokeAtlasTex;
    private Texture2D _navalCannonballTex;
    private Texture2D _navalSplinterTex;
    private Texture2D _navalWaterRingTex;
    private Texture2D _navalGeyserAtlasTex;
    private Texture2D _navalSoftCircleTex;
    private Texture2D _navalLinePixelTex;

    // Straight-RGB additive (Post-Lighting Emissive & Dynamic Light) textures
    private Texture2D _navalExplosionAtlasTex;
    private Texture2D _navalMuzzleAtlasTex;
    private Texture2D _navalShockwaveTex;
    private Texture2D _navalTracerTex;
    private Texture2D _navalFlashLightTex;

    private readonly List<NavalProjectile> _navalProjectiles = new();
    private readonly List<NavalParticle> _navalParticles = new();
    private readonly List<NavalAnimatedBurst> _navalBursts = new();
    private readonly List<NavalDynamicLight> _navalLights = new();
    private readonly List<NavalSplashRing> _navalSplashRings = new();
    private readonly Dictionary<uint, byte> _navalShipDamageStages = new();

    private NavalRangeOverlayState _navalRangeOverlay;
    private long _lastNavalUpdateTs;
    private float _navalShakeMagnitude;
    private float _navalShakePhase;
    private Vector2 _navalShakeOffset;
    private double _lastShipDamageSmokeSec;

    private struct NavalRangeOverlayState
    {
        public bool Active;
        public bool ManualMode;
        public uint BoatSerial;
        public int OriginX, OriginY, OriginZ;
        public int MinRange, MaxRange, AutoRange;
        public byte Facing;
        public float AutoScatter;
        public float ManualScatter;
        public float ManualNonTargetSeconds;
    }

    private struct NavalProjectile
    {
        public NavalAmmoVisual Ammo;
        public NavalImpactVisual Impact;
        public float SrcX, SrcY, SrcZ;
        public float DstX, DstY, DstZ;
        public float PeakHeightPx;
        public float ElapsedSec;
        public float DurationSec;
        public float TrailAccumSec;
        public float Spin;
        public uint Seed;
    }

    private enum NavalParticleKind : byte
    {
        Smoke,
        Ember,
        WaterPlume,
        WoodSplinter,
        StoneDebris,
        FireFlame,
        Shockwave
    }

    private struct NavalParticle
    {
        public NavalParticleKind Kind;
        public bool Emissive;
        public byte Variant;
        public float WorldX, WorldY, WorldZ;
        public Vector2 ScreenOffset;
        public Vector2 VelPx;
        public float HeightPx;
        public float VelHeightPx;
        public float GravityPx;
        public float Drag;
        public float Age;
        public float Life;
        public float SizeStart;
        public float SizeEnd;
        public float Rotation;
        public float AngularVel;
        public Color ColorStart;
        public Color ColorEnd;
    }

    private enum NavalBurstKind : byte
    {
        ExplosionFireball,
        MuzzleBlast,
        WaterGeyser
    }

    private struct NavalAnimatedBurst
    {
        public NavalBurstKind Kind;
        public float WorldX, WorldY, WorldZ;
        public Vector2 ScreenOffset;
        public float HeightPx;
        public float Rotation;
        public float Scale;
        public float Age;
        public float Life;
        public Color Tint;
    }

    private struct NavalDynamicLight
    {
        public float WorldX, WorldY, WorldZ;
        public float HeightPx;
        public float RadiusPx;
        public float Age;
        public float Life;
        public Color Tint;
    }

    private struct NavalSplashRing
    {
        public int Level;
        public float WorldX, WorldY;
        public float Age;
        public float Life;
        public float MaxRadiusPx;
    }

    internal Vector2 NavalCameraShakeOffset => _navalShakeOffset;

    internal void SetNavalRangeOverlay(
        bool active,
        bool manualMode,
        uint boatSerial,
        int originX,
        int originY,
        int originZ,
        int minRange,
        int maxRange,
        int autoRange,
        byte facing,
        float autoScatter,
        float manualScatter)
    {
        _navalRangeOverlay = new NavalRangeOverlayState
        {
            Active = active,
            ManualMode = manualMode,
            BoatSerial = boatSerial,
            OriginX = originX,
            OriginY = originY,
            OriginZ = originZ,
            MinRange = Math.Max(1, minRange),
            MaxRange = Math.Max(minRange + 1, maxRange),
            AutoRange = Math.Clamp(autoRange, Math.Max(1, minRange), Math.Max(minRange + 1, maxRange)),
            Facing = (byte)(facing & 7),
            AutoScatter = Math.Clamp(autoScatter, 0.2f, 5.0f),
            ManualScatter = Math.Clamp(manualScatter, 0.2f, 4.0f),
            ManualNonTargetSeconds = 0f
        };
    }

    internal void SpawnNavalCannonShot(
        NavalAmmoVisual ammo,
        NavalImpactVisual impact,
        int flightMs,
        int peakHeightPx,
        int srcX,
        int srcY,
        int srcZ,
        int dstX,
        int dstY,
        int dstZ)
    {
        float durSec = Math.Clamp(flightMs * 0.001f, 0.20f, 2.2f);
        float peak = Math.Clamp(peakHeightPx, 20f, 175f);
        uint seed = BankSeed(srcX * 31 + dstX, srcY * 17 + dstY, (int)(Time.Ticks & 0xFFFF));

        _navalProjectiles.Add(new NavalProjectile
        {
            Ammo = ammo,
            Impact = impact,
            SrcX = srcX,
            SrcY = srcY,
            SrcZ = srcZ,
            DstX = dstX,
            DstY = dstY,
            DstZ = dstZ,
            PeakHeightPx = peak,
            ElapsedSec = 0f,
            DurationSec = durSec,
            TrailAccumSec = 0f,
            Spin = (seed & 255) * 0.04f,
            Seed = seed
        });

        Vector2 dirScreen = WorldDirToScreenUnit(new Vector2(dstX - srcX, dstY - srcY));
        SpawnMuzzleBlast(srcX, srcY, srcZ + 5, dirScreen, ammo, seed);
        TriggerNavalShakeNear(srcX, srcY, ammo == NavalAmmoVisual.ShoreHeavyShell ? 4.5f : 2.6f);
    }

    private static uint BankSeed(int x, int y, int map)
    {
        unchecked
        {
            uint h = (uint)x * 0x9E3779B1u ^ (uint)y * 0x85EBCA77u ^ (uint)map * 0xC2B2AE3Du;
            h ^= h >> 16;
            h *= 0x7FEB352Du;
            return h ^ (h >> 15);
        }
    }

    internal static Vector2 WorldDirToScreenUnit(Vector2 worldDir)
    {
        // Isometric projection: screenX = (dx - dy) * 22, screenY = (dx + dy) * 22
        var s = new Vector2(worldDir.X - worldDir.Y, worldDir.X + worldDir.Y);
        float len = s.Length();
        return len > 0.0001f ? s / len : new Vector2(0f, -1f);
    }

    internal void SpawnNavalImpact(
        NavalImpactVisual impact,
        int x,
        int y,
        int z,
        float scale = 1f,
        NavalAmmoVisual ammo = NavalAmmoVisual.Cannonball)
    {
        scale = Math.Clamp(scale, 0.55f, 2.4f);
        uint seed = BankSeed(x * 73, y * 41, (int)(Time.Ticks & 0xFFFF) + (int)impact * 19);

        switch (impact)
        {
            case NavalImpactVisual.WaterSplash:
                SpawnWaterSplashGeyser(x, y, z, scale, seed);
                break;
            case NavalImpactVisual.WoodHullHit:
                SpawnWoodHullBlast(x, y, z, scale, seed);
                TriggerNavalShakeNear(x, y, 5.2f * scale);
                break;
            case NavalImpactVisual.StoneCastleHit:
                SpawnStoneCastleBlast(x, y, z, scale, seed);
                TriggerNavalShakeNear(x, y, 5.8f * scale);
                break;
            case NavalImpactVisual.ShipSink:
                SpawnWoodHullBlast(x, y, z + 4, scale * 1.65f, seed);
                SpawnWaterSplashGeyser(x, y, z, scale * 1.60f, seed ^ 0x5A5Au);
                TriggerNavalShakeNear(x, y, 6.5f);
                break;
        }
    }

    internal void EmitNavalSinkingStepVfx(
        float wx,
        float wy,
        float wz,
        float progress01,
        bool secondaryBlast,
        bool finalVortex,
        uint seed)
    {
        // Expanding boiling white water ring around the capsizing hull
        if (_navalSplashRings.Count < 64)
        {
            float ringScale = finalVortex ? 1.55f : MathHelper.Lerp(0.85f, 1.35f, progress01);
            _navalSplashRings.Add(new NavalSplashRing
            {
                Level = (int)MathF.Round(wz),
                WorldX = wx + (NextHash01(ref seed) - 0.5f) * 2.2f,
                WorldY = wy + (NextHash01(ref seed) - 0.5f) * 2.2f,
                Age = 0f,
                Life = 1.45f,
                MaxRadiusPx = 68f * ringScale
            });
        }

        // Secondary midships powder magazine blowout!
        if (secondaryBlast)
        {
            SpawnWoodHullBlast(wx, wy, wz + 6f, 1.35f, seed ^ 0x3C71u);
            TriggerNavalShakeNear((int)MathF.Round(wx), (int)MathF.Round(wy), 5.6f);
        }

        // Final swirling whirlpool geyser & floating splinters as mast vanishes beneath the waves
        if (finalVortex)
        {
            SpawnWaterSplashGeyser(wx, wy, wz, 1.45f, seed ^ 0x91A3u);
            for (int i = 0; i < 12; i++)
            {
                float a = NextHash01(ref seed) * MathF.Tau;
                float r = 24f + NextHash01(ref seed) * 46f;
                AddNavalParticle(new NavalParticle
                {
                    Kind = NavalParticleKind.WoodSplinter,
                    Emissive = false,
                    WorldX = wx,
                    WorldY = wy,
                    WorldZ = wz,
                    HeightPx = 4f,
                    VelPx = new Vector2(MathF.Cos(a) * r, MathF.Sin(a) * r * 0.55f),
                    VelHeightPx = 38f + NextHash01(ref seed) * 52f,
                    GravityPx = 190f,
                    Drag = 0.85f,
                    Life = 1.4f + NextHash01(ref seed) * 0.8f,
                    SizeStart = 11f,
                    SizeEnd = 9f,
                    Rotation = NextHash01(ref seed) * MathF.Tau,
                    AngularVel = (NextHash01(ref seed) - 0.5f) * 9f,
                    ColorStart = new Color(162, 112, 64, 245),
                    ColorEnd = new Color(98, 68, 42, 0)
                });
            }
        }

        // Continuous rising smoke, sea-spray bubbles, and dying deck fires while hull is above waterline
        if (progress01 < 0.82f)
        {
            float ox = (NextHash01(ref seed) - 0.5f) * 3.4f;
            float oy = (NextHash01(ref seed) - 0.5f) * 3.4f;
            AddNavalParticle(new NavalParticle
            {
                Kind = NavalParticleKind.Smoke,
                Emissive = false,
                Variant = (byte)(seed & 3),
                WorldX = wx + ox,
                WorldY = wy + oy,
                WorldZ = wz + 6f,
                HeightPx = MathHelper.Lerp(18f, 2f, progress01),
                VelPx = new Vector2((NextHash01(ref seed) - 0.5f) * 18f, -10f),
                VelHeightPx = 28f + NextHash01(ref seed) * 20f,
                GravityPx = -5f,
                Drag = 1.0f,
                Life = 1.45f,
                SizeStart = 20f,
                SizeEnd = 58f,
                Rotation = NextHash01(ref seed) * MathF.Tau,
                AngularVel = 0.8f,
                ColorStart = progress01 > 0.55f ? new Color(195, 206, 214, 185) : new Color(58, 52, 48, 220),
                ColorEnd = new Color(46, 50, 56, 0)
            });

            if (progress01 < 0.52f)
            {
                AddNavalParticle(new NavalParticle
                {
                    Kind = NavalParticleKind.FireFlame,
                    Emissive = true,
                    WorldX = wx + ox * 0.7f,
                    WorldY = wy + oy * 0.7f,
                    WorldZ = wz + 6f,
                    HeightPx = MathHelper.Lerp(16f, 4f, progress01),
                    VelHeightPx = 36f,
                    GravityPx = -10f,
                    Drag = 1.4f,
                    Life = 0.42f,
                    SizeStart = 24f,
                    SizeEnd = 7f,
                    ColorStart = new Color(255, 220, 108, 245),
                    ColorEnd = new Color(235, 56, 12, 0)
                });
            }
        }
    }

    internal void SetNavalShipDamageStage(uint boatSerial, byte damageStage)
    {
        if (damageStage == 0)
        {
            _navalShipDamageStages.Remove(boatSerial);
        }
        else
            _navalShipDamageStages[boatSerial] = damageStage;
    }

    private void TriggerNavalShakeNear(int wx, int wy, float strength)
    {
        if (_world?.Player == null) return;
        int dist = Math.Max(Math.Abs(wx - _world.Player.X), Math.Abs(wy - _world.Player.Y));
        if (dist > 22) return;
        float falloff = 1f - dist / 23f;
        _navalShakeMagnitude = Math.Clamp(MathF.Max(_navalShakeMagnitude, strength * falloff), 0f, 7.0f);
    }

    private void SpawnMuzzleBlast(float wx, float wy, float wz, Vector2 dir, NavalAmmoVisual ammo, uint seed)
    {
        var perp = new Vector2(-dir.Y, dir.X);
        float power = ammo == NavalAmmoVisual.ShoreHeavyShell ? 1.45f : 1.10f;
        float angle = MathF.Atan2(dir.Y, dir.X);

        // 1. High-energy directional animated muzzle fireball cone (emissive post-lighting!)
        AddNavalBurst(new NavalAnimatedBurst
        {
            Kind = NavalBurstKind.MuzzleBlast,
            WorldX = wx,
            WorldY = wy,
            WorldZ = wz,
            ScreenOffset = dir * (22f * power),
            HeightPx = 11f,
            Rotation = angle,
            Scale = 0.85f * power,
            Life = 0.24f,
            Tint = ammo == NavalAmmoVisual.FireChainshot
                ? new Color(255, 220, 145, 255)
                : new Color(255, 245, 220, 255)
        });

        // 2. Dynamic point light illuminating the ship deck, sails, and surrounding waves
        AddNavalLight(new NavalDynamicLight
        {
            WorldX = wx,
            WorldY = wy,
            WorldZ = wz,
            HeightPx = 14f,
            RadiusPx = 220f * power,
            Life = 0.22f,
            Tint = new Color(255, 195, 110, 255)
        });

        // 3. Expanding muzzle shockwave ring
        AddNavalParticle(new NavalParticle
        {
            Kind = NavalParticleKind.Shockwave,
            Emissive = true,
            WorldX = wx,
            WorldY = wy,
            WorldZ = wz,
            ScreenOffset = dir * 12f,
            VelPx = dir * 24f * power,
            HeightPx = 11f,
            Drag = 4f,
            Life = 0.20f,
            SizeStart = 12f * power,
            SizeEnd = 68f * power,
            Rotation = angle,
            ColorStart = new Color(255, 225, 160, 225),
            ColorEnd = new Color(255, 120, 35, 0)
        });

        // 4. Blazing forward jet of hot powder sparks & embers
        int sparkCount = ammo == NavalAmmoVisual.Grapeshot ? 22 : 14;
        for (int i = 0; i < sparkCount; i++)
        {
            float spread = (NextHash01(ref seed) - 0.5f) * (ammo == NavalAmmoVisual.Grapeshot ? 1.15f : 0.70f);
            float spd = (85f + NextHash01(ref seed) * 145f) * power;
            Vector2 v = (dir + perp * spread) * spd;
            AddNavalParticle(new NavalParticle
            {
                Kind = NavalParticleKind.Ember,
                Emissive = true,
                WorldX = wx,
                WorldY = wy,
                WorldZ = wz,
                ScreenOffset = dir * (10f + NextHash01(ref seed) * 10f),
                VelPx = v,
                HeightPx = 11f,
                VelHeightPx = 24f + NextHash01(ref seed) * 42f,
                GravityPx = 120f,
                Drag = 2.4f,
                Life = 0.28f + NextHash01(ref seed) * 0.28f,
                SizeStart = 7f * power,
                SizeEnd = 2f,
                ColorStart = new Color(255, 245, 175, 255),
                ColorEnd = new Color(255, 92, 18, 0)
            });
        }

        // 5. Dense billowing black-powder gunsmoke cloud hanging over the gunport
        for (int i = 0; i < 9; i++)
        {
            float spread = (NextHash01(ref seed) - 0.5f) * 0.90f;
            float spd = (26f + NextHash01(ref seed) * 62f) * power;
            AddNavalParticle(new NavalParticle
            {
                Kind = NavalParticleKind.Smoke,
                Emissive = false,
                Variant = (byte)(seed & 3),
                WorldX = wx,
                WorldY = wy,
                WorldZ = wz,
                ScreenOffset = dir * (10f + i * 4.5f) + perp * (spread * 10f),
                VelPx = (dir + perp * spread) * spd,
                HeightPx = 10f + i * 1.8f,
                VelHeightPx = 18f + NextHash01(ref seed) * 20f,
                GravityPx = -7f,
                Drag = 2.3f,
                Life = 0.95f + NextHash01(ref seed) * 0.85f,
                SizeStart = 18f * power,
                SizeEnd = (54f + NextHash01(ref seed) * 24f) * power,
                Rotation = NextHash01(ref seed) * MathF.Tau,
                AngularVel = (NextHash01(ref seed) - 0.5f) * 1.5f,
                ColorStart = new Color(230, 224, 214, 205),
                ColorEnd = new Color(96, 100, 108, 0)
            });
        }
    }

    private void SpawnWaterSplashGeyser(float wx, float wy, float wz, float scale, uint seed)
    {
        // Twin concentric water rings in RockContact water shader
        if (_navalSplashRings.Count < 48)
        {
            _navalSplashRings.Add(new NavalSplashRing
            {
                Level = (int)MathF.Round(wz),
                WorldX = wx,
                WorldY = wy,
                Age = 0f,
                Life = 1.65f * MathF.Sqrt(scale),
                MaxRadiusPx = 64f * scale
            });
        }

        // Towering animated 6-frame sea geyser plume!
        AddNavalBurst(new NavalAnimatedBurst
        {
            Kind = NavalBurstKind.WaterGeyser,
            WorldX = wx,
            WorldY = wy,
            WorldZ = wz,
            ScreenOffset = Vector2.Zero,
            HeightPx = 0f,
            Rotation = 0f,
            Scale = 1.05f * scale,
            Life = 0.78f,
            Tint = new Color(242, 252, 255, 245)
        });

        // Secondary flanking spray plumes
        for (int s = -1; s <= 1; s += 2)
        {
            AddNavalBurst(new NavalAnimatedBurst
            {
                Kind = NavalBurstKind.WaterGeyser,
                WorldX = wx,
                WorldY = wy,
                WorldZ = wz,
                ScreenOffset = new Vector2(s * 14f * scale, 2f),
                HeightPx = 0f,
                Rotation = s * 0.16f,
                Scale = 0.72f * scale,
                Life = 0.65f,
                Tint = new Color(224, 246, 255, 225)
            });
        }

        // Crisp arcing sunlit sea-spray crown droplets
        for (int i = 0; i < 20; i++)
        {
            float angle = i * (MathF.Tau / 20f) + (NextHash01(ref seed) - 0.5f) * 0.28f;
            float radial = (32f + NextHash01(ref seed) * 48f) * scale;
            AddNavalParticle(new NavalParticle
            {
                Kind = NavalParticleKind.WaterPlume,
                Emissive = false,
                WorldX = wx,
                WorldY = wy,
                WorldZ = wz,
                ScreenOffset = new Vector2(MathF.Cos(angle) * 6f, MathF.Sin(angle) * 3f),
                VelPx = new Vector2(MathF.Cos(angle) * radial, MathF.Sin(angle) * radial * 0.52f),
                HeightPx = 6f,
                VelHeightPx = (78f + NextHash01(ref seed) * 96f) * scale,
                GravityPx = 285f,
                Drag = 0.45f,
                Life = 0.55f + NextHash01(ref seed) * 0.38f,
                SizeStart = 7f * scale,
                SizeEnd = 3f * scale,
                ColorStart = new Color(246, 253, 255, 245),
                ColorEnd = new Color(186, 228, 244, 0)
            });
        }
    }

    private void SpawnWoodHullBlast(float wx, float wy, float wz, float scale, uint seed)
    {
        // 1. Dynamic explosion illumination flash
        AddNavalLight(new NavalDynamicLight
        {
            WorldX = wx,
            WorldY = wy,
            WorldZ = wz,
            HeightPx = 18f,
            RadiusPx = 300f * scale,
            Life = 0.42f,
            Tint = new Color(255, 165, 68, 255)
        });

        // 2. Primary volumetric animated fireball explosion (96x96 x 8 frames, additive blazing!)
        AddNavalBurst(new NavalAnimatedBurst
        {
            Kind = NavalBurstKind.ExplosionFireball,
            WorldX = wx,
            WorldY = wy,
            WorldZ = wz,
            ScreenOffset = Vector2.Zero,
            HeightPx = 18f,
            Rotation = NextHash01(ref seed) * MathF.Tau,
            Scale = 1.25f * scale,
            Life = 0.58f,
            Tint = Color.White
        });

        // 3. Staggered secondary billowing flame sub-bursts for towering multi-lobe artillery blast
        for (int i = 0; i < 3; i++)
        {
            float a = NextHash01(ref seed) * MathF.Tau;
            float r = (12f + NextHash01(ref seed) * 16f) * scale;
            AddNavalBurst(new NavalAnimatedBurst
            {
                Kind = NavalBurstKind.ExplosionFireball,
                WorldX = wx,
                WorldY = wy,
                WorldZ = wz,
                ScreenOffset = new Vector2(MathF.Cos(a) * r, MathF.Sin(a) * r * 0.6f),
                HeightPx = 20f + i * 11f * scale,
                Rotation = NextHash01(ref seed) * MathF.Tau,
                Scale = (0.78f + NextHash01(ref seed) * 0.35f) * scale,
                Age = -i * 0.055f,
                Life = 0.52f,
                Tint = new Color(255, 220, 175, 245)
            });
        }

        // 4. Rapidly expanding incandescent shockwave ring
        AddNavalParticle(new NavalParticle
        {
            Kind = NavalParticleKind.Shockwave,
            Emissive = true,
            WorldX = wx,
            WorldY = wy,
            WorldZ = wz,
            HeightPx = 14f,
            Life = 0.32f,
            SizeStart = 20f * scale,
            SizeEnd = 128f * scale,
            Rotation = NextHash01(ref seed) * MathF.Tau,
            ColorStart = new Color(255, 232, 165, 245),
            ColorEnd = new Color(255, 92, 18, 0)
        });

        // 5. Shower of arcing white-hot & orange burning embers/sparks
        for (int i = 0; i < 24; i++)
        {
            float a = NextHash01(ref seed) * MathF.Tau;
            float r = (45f + NextHash01(ref seed) * 105f) * scale;
            AddNavalParticle(new NavalParticle
            {
                Kind = NavalParticleKind.Ember,
                Emissive = true,
                WorldX = wx,
                WorldY = wy,
                WorldZ = wz,
                HeightPx = 14f,
                VelPx = new Vector2(MathF.Cos(a) * r, MathF.Sin(a) * r * 0.62f),
                VelHeightPx = (68f + NextHash01(ref seed) * 108f) * scale,
                GravityPx = 240f,
                Drag = 0.75f,
                Life = 0.48f + NextHash01(ref seed) * 0.45f,
                SizeStart = (7.5f + NextHash01(ref seed) * 4f) * scale,
                SizeEnd = 2f,
                ColorStart = new Color(255, 244, 175, 255),
                ColorEnd = new Color(255, 76, 12, 0)
            });
        }

        // 6. Flying splintered oak hull planks
        for (int i = 0; i < 18; i++)
        {
            float a = NextHash01(ref seed) * MathF.Tau;
            float r = (42f + NextHash01(ref seed) * 82f) * scale;
            AddNavalParticle(new NavalParticle
            {
                Kind = NavalParticleKind.WoodSplinter,
                Emissive = false,
                WorldX = wx,
                WorldY = wy,
                WorldZ = wz,
                HeightPx = 14f,
                VelPx = new Vector2(MathF.Cos(a) * r, MathF.Sin(a) * r * 0.6f),
                VelHeightPx = (76f + NextHash01(ref seed) * 96f) * scale,
                GravityPx = 255f,
                Drag = 0.40f,
                Life = 0.65f + NextHash01(ref seed) * 0.48f,
                SizeStart = (10f + NextHash01(ref seed) * 8f) * scale,
                SizeEnd = (8f + NextHash01(ref seed) * 5f) * scale,
                Rotation = NextHash01(ref seed) * MathF.Tau,
                AngularVel = (NextHash01(ref seed) - 0.5f) * 20f,
                ColorStart = new Color(184, 126, 70, 255),
                ColorEnd = new Color(96, 60, 34, 0)
            });
        }

        // 7. Towering rolling black artillery smoke plume
        for (int i = 0; i < 12; i++)
        {
            float a = NextHash01(ref seed) * MathF.Tau;
            float r = (12f + NextHash01(ref seed) * 34f) * scale;
            AddNavalParticle(new NavalParticle
            {
                Kind = NavalParticleKind.Smoke,
                Emissive = false,
                Variant = (byte)(seed & 3),
                WorldX = wx,
                WorldY = wy,
                WorldZ = wz,
                HeightPx = 16f + i * 2.5f,
                VelPx = new Vector2(MathF.Cos(a) * r, MathF.Sin(a) * r * 0.55f),
                VelHeightPx = (28f + NextHash01(ref seed) * 34f) * scale,
                GravityPx = -12f,
                Drag = 1.5f,
                Life = 1.15f + NextHash01(ref seed) * 0.85f,
                SizeStart = 22f * scale,
                SizeEnd = (64f + NextHash01(ref seed) * 26f) * scale,
                Rotation = NextHash01(ref seed) * MathF.Tau,
                AngularVel = (NextHash01(ref seed) - 0.5f) * 1.3f,
                ColorStart = new Color(72, 64, 58, 225),
                ColorEnd = new Color(38, 38, 44, 0)
            });
        }
    }

    private void SpawnStoneCastleBlast(float wx, float wy, float wz, float scale, uint seed)
    {
        AddNavalLight(new NavalDynamicLight
        {
            WorldX = wx,
            WorldY = wy,
            WorldZ = wz,
            HeightPx = 22f,
            RadiusPx = 320f * scale,
            Life = 0.40f,
            Tint = new Color(255, 178, 86, 255)
        });

        AddNavalBurst(new NavalAnimatedBurst
        {
            Kind = NavalBurstKind.ExplosionFireball,
            WorldX = wx,
            WorldY = wy,
            WorldZ = wz,
            ScreenOffset = Vector2.Zero,
            HeightPx = 22f,
            Rotation = NextHash01(ref seed) * MathF.Tau,
            Scale = 1.35f * scale,
            Life = 0.56f,
            Tint = new Color(255, 240, 210, 255)
        });

        for (int i = 0; i < 2; i++)
        {
            float a = NextHash01(ref seed) * MathF.Tau;
            AddNavalBurst(new NavalAnimatedBurst
            {
                Kind = NavalBurstKind.ExplosionFireball,
                WorldX = wx,
                WorldY = wy,
                WorldZ = wz,
                ScreenOffset = new Vector2(MathF.Cos(a) * 16f * scale, MathF.Sin(a) * 10f * scale),
                HeightPx = 26f + i * 12f * scale,
                Rotation = NextHash01(ref seed) * MathF.Tau,
                Scale = 0.90f * scale,
                Age = -i * 0.06f,
                Life = 0.50f,
                Tint = new Color(255, 215, 160, 240)
            });
        }

        AddNavalParticle(new NavalParticle
        {
            Kind = NavalParticleKind.Shockwave,
            Emissive = true,
            WorldX = wx,
            WorldY = wy,
            WorldZ = wz,
            HeightPx = 18f,
            Life = 0.34f,
            SizeStart = 22f * scale,
            SizeEnd = 138f * scale,
            ColorStart = new Color(255, 236, 180, 245),
            ColorEnd = new Color(255, 118, 32, 0)
        });

        for (int i = 0; i < 20; i++)
        {
            float a = NextHash01(ref seed) * MathF.Tau;
            float r = (40f + NextHash01(ref seed) * 95f) * scale;
            AddNavalParticle(new NavalParticle
            {
                Kind = NavalParticleKind.Ember,
                Emissive = true,
                WorldX = wx,
                WorldY = wy,
                WorldZ = wz,
                HeightPx = 20f,
                VelPx = new Vector2(MathF.Cos(a) * r, MathF.Sin(a) * r * 0.65f),
                VelHeightPx = (64f + NextHash01(ref seed) * 96f) * scale,
                GravityPx = 250f,
                Drag = 0.8f,
                Life = 0.42f + NextHash01(ref seed) * 0.36f,
                SizeStart = 7f * scale,
                SizeEnd = 2f,
                ColorStart = new Color(255, 240, 175, 255),
                ColorEnd = new Color(255, 92, 22, 0)
            });
        }

        // Flying shattered stone chunks
        for (int i = 0; i < 16; i++)
        {
            float a = NextHash01(ref seed) * MathF.Tau;
            float r = (36f + NextHash01(ref seed) * 74f) * scale;
            AddNavalParticle(new NavalParticle
            {
                Kind = NavalParticleKind.StoneDebris,
                Emissive = false,
                WorldX = wx,
                WorldY = wy,
                WorldZ = wz,
                HeightPx = 20f,
                VelPx = new Vector2(MathF.Cos(a) * r, MathF.Sin(a) * r * 0.65f),
                VelHeightPx = (72f + NextHash01(ref seed) * 88f) * scale,
                GravityPx = 280f,
                Drag = 0.35f,
                Life = 0.60f + NextHash01(ref seed) * 0.42f,
                SizeStart = (8f + NextHash01(ref seed) * 6f) * scale,
                SizeEnd = 6f * scale,
                Rotation = NextHash01(ref seed) * MathF.Tau,
                AngularVel = (NextHash01(ref seed) - 0.5f) * 16f,
                ColorStart = new Color(202, 198, 188, 255),
                ColorEnd = new Color(122, 118, 112, 0)
            });
        }

        // Heavy expanding limestone dust & soot cloud
        for (int i = 0; i < 12; i++)
        {
            float a = NextHash01(ref seed) * MathF.Tau;
            float r = (16f + NextHash01(ref seed) * 40f) * scale;
            AddNavalParticle(new NavalParticle
            {
                Kind = NavalParticleKind.Smoke,
                Emissive = false,
                Variant = (byte)(seed & 3),
                WorldX = wx,
                WorldY = wy,
                WorldZ = wz,
                HeightPx = 18f + i * 2f,
                VelPx = new Vector2(MathF.Cos(a) * r, MathF.Sin(a) * r * 0.65f),
                VelHeightPx = 22f + NextHash01(ref seed) * 26f,
                GravityPx = -6f,
                Drag = 1.7f,
                Life = 1.2f + NextHash01(ref seed) * 0.8f,
                SizeStart = 24f * scale,
                SizeEnd = (68f + NextHash01(ref seed) * 22f) * scale,
                Rotation = NextHash01(ref seed) * MathF.Tau,
                AngularVel = (NextHash01(ref seed) - 0.5f) * 1.1f,
                ColorStart = new Color(218, 210, 198, 215),
                ColorEnd = new Color(138, 134, 128, 0)
            });
        }
    }

    private void AddNavalParticle(in NavalParticle p)
    {
        if (_navalParticles.Count >= 768)
            _navalParticles.RemoveAt(0);
        _navalParticles.Add(p);
    }

    private void AddNavalBurst(in NavalAnimatedBurst b)
    {
        if (_navalBursts.Count >= 96)
            _navalBursts.RemoveAt(0);
        _navalBursts.Add(b);
    }

    private void AddNavalLight(in NavalDynamicLight l)
    {
        if (_navalLights.Count >= 32)
            _navalLights.RemoveAt(0);
        _navalLights.Add(l);
    }

    private void UpdateNavalEffects()
    {
        long nowTs = Stopwatch.GetTimestamp();
        if (_lastNavalUpdateTs == 0)
            _lastNavalUpdateTs = nowTs;
        float dt = Math.Clamp((float)Stopwatch.GetElapsedTime(_lastNavalUpdateTs, nowTs).TotalSeconds, 0f, 0.1f);
        _lastNavalUpdateTs = nowTs;
        double nowSec = nowTs / (double)Stopwatch.Frequency;

        // Auto-clear manual aiming overlay if targeting ended on client
        if (_navalRangeOverlay.Active && _navalRangeOverlay.ManualMode)
        {
            if (_world?.TargetManager?.IsTargeting == true)
                _navalRangeOverlay.ManualNonTargetSeconds = 0f;
            else
            {
                _navalRangeOverlay.ManualNonTargetSeconds += dt;
                if (_navalRangeOverlay.ManualNonTargetSeconds > 0.45f)
                    _navalRangeOverlay.Active = false;
            }
        }

        // Update recoil/impact camera shake
        if (_navalShakeMagnitude > 0.04f)
        {
            _navalShakePhase += dt * 52f;
            _navalShakeMagnitude *= MathF.Exp(-dt * 9.0f);
            _navalShakeOffset = new Vector2(
                MathF.Sin(_navalShakePhase * 1.37f) * _navalShakeMagnitude,
                MathF.Cos(_navalShakePhase * 1.93f) * _navalShakeMagnitude * 0.75f
            );
        }
        else
        {
            _navalShakeMagnitude = 0f;
            _navalShakeOffset = Vector2.Zero;
        }

        // Advance flying projectiles & emit rich smoke + glowing spark ribbons
        for (int i = _navalProjectiles.Count - 1; i >= 0; i--)
        {
            NavalProjectile pr = _navalProjectiles[i];
            pr.ElapsedSec += dt;
            pr.Spin += dt * 14f;
            float t = pr.ElapsedSec / pr.DurationSec;

            if (t >= 1f)
            {
                _navalProjectiles.RemoveAt(i);
                SpawnNavalImpact(
                    pr.Impact,
                    (int)MathF.Round(pr.DstX),
                    (int)MathF.Round(pr.DstY),
                    (int)MathF.Round(pr.DstZ),
                    pr.Ammo == NavalAmmoVisual.ShoreHeavyShell ? 1.45f : pr.Ammo == NavalAmmoVisual.Grapeshot ? 0.85f : 1.10f,
                    pr.Ammo
                );
                continue;
            }

            pr.TrailAccumSec += dt;
            float trailStep = pr.Ammo == NavalAmmoVisual.FireChainshot ? 0.014f : 0.018f;
            if (pr.TrailAccumSec >= trailStep)
            {
                pr.TrailAccumSec = 0f;
                float wx = MathHelper.Lerp(pr.SrcX, pr.DstX, t);
                float wy = MathHelper.Lerp(pr.SrcY, pr.DstY, t);
                float wz = MathHelper.Lerp(pr.SrcZ, pr.DstZ, t);
                float arc = 4f * pr.PeakHeightPx * t * (1f - t);

                // Thick curling gunpowder smoke ribbon
                AddNavalParticle(new NavalParticle
                {
                    Kind = NavalParticleKind.Smoke,
                    Emissive = false,
                    Variant = (byte)(pr.Seed & 3),
                    WorldX = wx,
                    WorldY = wy,
                    WorldZ = wz,
                    HeightPx = arc + 8f,
                    VelHeightPx = 10f,
                    GravityPx = -4f,
                    Drag = 1.6f,
                    Life = 0.58f,
                    SizeStart = pr.Ammo == NavalAmmoVisual.ShoreHeavyShell ? 14f : 10f,
                    SizeEnd = pr.Ammo == NavalAmmoVisual.ShoreHeavyShell ? 38f : 28f,
                    Rotation = pr.Spin,
                    AngularVel = 0.9f,
                    ColorStart = new Color(216, 210, 202, 165),
                    ColorEnd = new Color(96, 100, 108, 0)
                });

                // Incandescent trailing sparks along entire shell trajectory!
                AddNavalParticle(new NavalParticle
                {
                    Kind = NavalParticleKind.Ember,
                    Emissive = true,
                    WorldX = wx,
                    WorldY = wy,
                    WorldZ = wz,
                    HeightPx = arc + 8f,
                    VelPx = new Vector2((NextHash01(ref pr.Seed) - 0.5f) * 34f, (NextHash01(ref pr.Seed) - 0.5f) * 24f),
                    VelHeightPx = 8f,
                    GravityPx = 65f,
                    Drag = 2.0f,
                    Life = pr.Ammo == NavalAmmoVisual.FireChainshot ? 0.34f : 0.22f,
                    SizeStart = pr.Ammo == NavalAmmoVisual.FireChainshot ? 9.5f : (pr.Ammo == NavalAmmoVisual.ShoreHeavyShell ? 8f : 5.8f),
                    SizeEnd = 1.5f,
                    ColorStart = new Color(255, 232, 128, 255),
                    ColorEnd = new Color(255, 72, 14, 0)
                });
            }

            _navalProjectiles[i] = pr;
        }

        // Advance animated multi-frame bursts (explosions, muzzle cones, water geysers)
        for (int i = _navalBursts.Count - 1; i >= 0; i--)
        {
            NavalAnimatedBurst b = _navalBursts[i];
            b.Age += dt;
            if (b.Age >= b.Life)
            {
                _navalBursts.RemoveAt(i);
                continue;
            }
            _navalBursts[i] = b;
        }

        // Advance dynamic flash lights
        for (int i = _navalLights.Count - 1; i >= 0; i--)
        {
            NavalDynamicLight l = _navalLights[i];
            l.Age += dt;
            if (l.Age >= l.Life)
            {
                _navalLights.RemoveAt(i);
                continue;
            }
            _navalLights[i] = l;
        }

        // Advance particles
        for (int i = _navalParticles.Count - 1; i >= 0; i--)
        {
            NavalParticle p = _navalParticles[i];
            p.Age += dt;
            if (p.Age >= p.Life)
            {
                _navalParticles.RemoveAt(i);
                continue;
            }
            p.ScreenOffset += p.VelPx * dt;
            if (p.Drag > 0f)
                p.VelPx *= MathF.Exp(-dt * p.Drag);
            p.VelHeightPx -= p.GravityPx * dt;
            p.HeightPx = Math.Max(0f, p.HeightPx + p.VelHeightPx * dt);
            p.Rotation += p.AngularVel * dt;
            _navalParticles[i] = p;
        }

        // Advance water surface splash rings (drawn into RockContact)
        for (int i = _navalSplashRings.Count - 1; i >= 0; i--)
        {
            NavalSplashRing r = _navalSplashRings[i];
            r.Age += dt;
            if (r.Age >= r.Life)
            {
                _navalSplashRings.RemoveAt(i);
                continue;
            }
            _navalSplashRings[i] = r;
        }

        // Ongoing battle damage fire & smoke on damaged warships
        if (_navalShipDamageStages.Count > 0 && nowSec - _lastShipDamageSmokeSec >= 0.12 && _world != null)
        {
            _lastShipDamageSmokeSec = nowSec;
            foreach (var kv in _navalShipDamageStages)
            {
                if (!_world.BoatMovingManager.TryGetBoatWorldCenter(kv.Key, out float bx, out float by, out float bz))
                    continue;
                byte stage = kv.Value;
                uint seed = BankSeed((int)kv.Key, (int)(nowSec * 100), stage);
                float ox = (NextHash01(ref seed) - 0.5f) * 2.4f;
                float oy = (NextHash01(ref seed) - 0.5f) * 2.4f;

                AddNavalParticle(new NavalParticle
                {
                    Kind = NavalParticleKind.Smoke,
                    Emissive = false,
                    Variant = (byte)(seed & 3),
                    WorldX = bx + ox,
                    WorldY = by + oy,
                    WorldZ = bz + 8f,
                    HeightPx = 10f,
                    VelPx = new Vector2((NextHash01(ref seed) - 0.5f) * 12f, -7f),
                    VelHeightPx = 24f + NextHash01(ref seed) * 16f,
                    GravityPx = -4f,
                    Drag = 0.8f,
                    Life = 1.35f,
                    SizeStart = 16f,
                    SizeEnd = 46f,
                    Rotation = NextHash01(ref seed) * MathF.Tau,
                    AngularVel = 0.6f,
                    ColorStart = stage >= 2 ? new Color(56, 50, 48, 210) : new Color(132, 128, 124, 160),
                    ColorEnd = new Color(36, 38, 44, 0)
                });

                if (stage >= 2)
                {
                    AddNavalParticle(new NavalParticle
                    {
                        Kind = NavalParticleKind.FireFlame,
                        Emissive = true,
                        WorldX = bx + ox,
                        WorldY = by + oy,
                        WorldZ = bz + 8f,
                        HeightPx = 10f,
                        VelHeightPx = 32f,
                        GravityPx = -8f,
                        Drag = 1.4f,
                        Life = 0.40f,
                        SizeStart = 20f,
                        SizeEnd = 6f,
                        ColorStart = new Color(255, 224, 102, 245),
                        ColorEnd = new Color(235, 58, 12, 0)
                    });
                }
            }
        }
    }

    private bool HasNavalSplashRings => _navalSplashRings.Count > 0;

    private void DrawNavalSplashRingContacts(UltimaBatcher2D batcher, int waterZ, float detail)
    {
        if (_navalSplashRings.Count == 0) return;
        EnsureNavalTextures(batcher.GraphicsDevice);

        for (int i = 0; i < _navalSplashRings.Count; i++)
        {
            var r = _navalSplashRings[i];
            if (Math.Abs(r.Level - waterZ) > 3) continue;
            float t = Math.Clamp(r.Age / r.Life, 0f, 1f);
            float ease = 1f - (1f - t) * (1f - t);
            float fade = MathF.Pow(1f - t, 1.25f) * MathF.Min(1f, t * 14f);
            float radius = MathHelper.Lerp(12f, r.MaxRadiusPx, ease);
            Vector2 pos = new(
                (r.WorldX - r.WorldY) * 22f - _offset.X,
                (r.WorldX + r.WorldY) * 22f - _offset.Y - 4f * r.Level
            );
            batcher.Draw(
                _navalWaterRingTex,
                pos,
                null,
                new Vector3(0f, 0f, detail * fade * 0.98f),
                0f,
                new Vector2(32f, 32f),
                new Vector2(radius / 32f, (radius * 0.56f) / 32f),
                SpriteEffects.None,
                1f
            );
        }
    }

    private static void DrawNavalCentered(
        UltimaBatcher2D batcher,
        Texture2D tex,
        Rectangle? srcRect,
        Vector2 center,
        Color color,
        float rotation,
        Vector2 scale,
        float depth)
    {
        float rw = srcRect.HasValue ? srcRect.Value.Width : tex.Width;
        float rh = srcRect.HasValue ? srcRect.Value.Height : tex.Height;
        float hw = rw * scale.X * 0.5f;
        float hh = rh * scale.Y * 0.5f;
        Vector2 pos;
        if (MathF.Abs(rotation) < 0.001f)
        {
            pos = new Vector2(center.X - hw, center.Y - hh);
        }
        else
        {
            float c = MathF.Cos(rotation);
            float s = MathF.Sin(rotation);
            pos = new Vector2(center.X - (hw * c - hh * s), center.Y - (hw * s + hh * c));
        }
        batcher.Draw(tex, pos, srcRect, color, rotation, scale, depth);
    }

    private Vector2 WorldToNavalScreen(float wx, float wy, float wz) =>
        new((wx - wy) * 22f - _offset.X, (wx + wy) * 22f - _offset.Y - 4f * wz);

    private void DrawNavalSegment(UltimaBatcher2D batcher, Vector2 a, Vector2 b, float thickness, Color color, float depth)
    {
        Vector2 diff = b - a;
        float len = diff.Length();
        if (len < 0.5f) return;
        float rot = MathF.Atan2(diff.Y, diff.X);
        Vector2 mid = (a + b) * 0.5f;
        DrawNavalCentered(batcher, _navalLinePixelTex, null, mid, color, rot, new Vector2(len, thickness), depth);
    }

    private void DrawNavalWorldCircle(
        UltimaBatcher2D batcher,
        float cx,
        float cy,
        float cz,
        float radiusTiles,
        int segments,
        float thickness,
        Color color,
        float depth,
        bool dashed = false)
    {
        float step = MathF.Tau / segments;
        for (int i = 0; i < segments; i++)
        {
            if (dashed && (i & 1) == 1) continue;
            float a0 = i * step;
            float a1 = (i + 1) * step;
            Vector2 p0 = WorldToNavalScreen(cx + MathF.Cos(a0) * radiusTiles, cy + MathF.Sin(a0) * radiusTiles, cz);
            Vector2 p1 = WorldToNavalScreen(cx + MathF.Cos(a1) * radiusTiles, cy + MathF.Sin(a1) * radiusTiles, cz);
            DrawNavalSegment(batcher, p0, p1, thickness, color, depth);
        }
    }

    private void DrawNavalTaperedArc(
        UltimaBatcher2D batcher,
        float cx,
        float cy,
        float cz,
        float radiusTiles,
        float centerAngleRad,
        float halfSpanRad,
        int segments,
        float thickness,
        Color color,
        float depth,
        bool withEndTicks = false)
    {
        float start = centerAngleRad - halfSpanRad;
        float step = (halfSpanRad * 2f) / segments;
        for (int i = 0; i < segments; i++)
        {
            float uMid = (i + 0.5f) / segments;
            float feather = MathF.Pow(MathF.Sin(MathF.PI * uMid), 0.72f);
            byte segAlpha = (byte)Math.Clamp((int)MathF.Round(color.A * feather), 0, 255);
            if (segAlpha < 4) continue;

            float a0 = start + i * step;
            float a1 = a0 + step;
            Vector2 p0 = WorldToNavalScreen(cx + MathF.Cos(a0) * radiusTiles, cy + MathF.Sin(a0) * radiusTiles, cz);
            Vector2 p1 = WorldToNavalScreen(cx + MathF.Cos(a1) * radiusTiles, cy + MathF.Sin(a1) * radiusTiles, cz);
            DrawNavalSegment(batcher, p0, p1, thickness, new Color(color.R, color.G, color.B, segAlpha), depth);
        }

        if (withEndTicks)
        {
            byte tickAlpha = (byte)Math.Clamp((int)(color.A * 0.85f), 0, 255);
            var tickCol = new Color(color.R, color.G, color.B, tickAlpha);
            float[] tickAngles = { centerAngleRad - halfSpanRad, centerAngleRad, centerAngleRad + halfSpanRad };
            for (int t = 0; t < tickAngles.Length; t++)
            {
                float a = tickAngles[t];
                float rIn = MathF.Max(0.5f, radiusTiles - (t == 1 ? 0.45f : 0.30f));
                float rOut = radiusTiles + (t == 1 ? 0.45f : 0.30f);
                Vector2 q0 = WorldToNavalScreen(cx + MathF.Cos(a) * rIn, cy + MathF.Sin(a) * rIn, cz);
                Vector2 q1 = WorldToNavalScreen(cx + MathF.Cos(a) * rOut, cy + MathF.Sin(a) * rOut, cz);
                DrawNavalSegment(batcher, q0, q1, MathF.Max(1.4f, thickness * 0.85f), tickCol, depth + 0.01f);
            }
        }
    }

    private void DrawNavalWaterReticle(
        UltimaBatcher2D batcher,
        float wx,
        float wy,
        float wz,
        float scatterTiles,
        Color color,
        float depth,
        float convergence01 = 0f,
        bool outOfRange = false)
    {
        Vector2 cPt = WorldToNavalScreen(wx, wy, wz);
        float rx = Math.Clamp(scatterTiles * 28f, 13f, 88f);
        float ry = rx * 0.56f;

        // 1. Soft translucent water-glow ellipse (replaces harsh solid CAD circle!)
        byte glowA = (byte)Math.Clamp((int)(color.A * (outOfRange ? 0.24f : (0.22f + convergence01 * 0.14f))), 12, 110);
        var glowCol = new Color(color.R, color.G, color.B, glowA);
        DrawNavalCentered(
            batcher,
            _navalSoftCircleTex,
            null,
            cPt,
            glowCol,
            0f,
            new Vector2((rx * 2.15f) / _navalSoftCircleTex.Width, (ry * 2.15f) / _navalSoftCircleTex.Height),
            depth);

        // 2. Crisp 4-corner micro-brackets hugging the landing footprint
        float bx = rx * 0.86f;
        float by = ry * 0.86f;
        float armX = Math.Clamp(bx * 0.34f, 5f, 14f);
        float armY = Math.Clamp(by * 0.38f, 4f, 10f);
        float thick = convergence01 > 0.85f ? 2.4f : 1.9f;
        byte brA = (byte)Math.Clamp((int)(color.A * 0.92f), 40, 245);
        var brCol = new Color(color.R, color.G, color.B, brA);

        // Top-left, Top-right, Bottom-left, Bottom-right L-brackets
        Vector2 tl = cPt + new Vector2(-bx, -by);
        Vector2 tr = cPt + new Vector2(+bx, -by);
        Vector2 bl = cPt + new Vector2(-bx, +by);
        Vector2 br = cPt + new Vector2(+bx, +by);

        DrawNavalSegment(batcher, tl, tl + new Vector2(+armX, 0f), thick, brCol, depth + 0.02f);
        DrawNavalSegment(batcher, tl, tl + new Vector2(0f, +armY), thick, brCol, depth + 0.02f);

        DrawNavalSegment(batcher, tr, tr + new Vector2(-armX, 0f), thick, brCol, depth + 0.02f);
        DrawNavalSegment(batcher, tr, tr + new Vector2(0f, +armY), thick, brCol, depth + 0.02f);

        DrawNavalSegment(batcher, bl, bl + new Vector2(+armX, 0f), thick, brCol, depth + 0.02f);
        DrawNavalSegment(batcher, bl, bl + new Vector2(0f, -armY), thick, brCol, depth + 0.02f);

        DrawNavalSegment(batcher, br, br + new Vector2(-armX, 0f), thick, brCol, depth + 0.02f);
        DrawNavalSegment(batcher, br, br + new Vector2(0f, -armY), thick, brCol, depth + 0.02f);

        // 3. Center pip (or compact X when out-of-range / inside blind zone)
        if (outOfRange)
        {
            DrawNavalSegment(batcher, cPt + new Vector2(-5f, -4f), cPt + new Vector2(5f, 4f), 2.0f, brCol, depth + 0.03f);
            DrawNavalSegment(batcher, cPt + new Vector2(-5f, 4f), cPt + new Vector2(5f, -4f), 2.0f, brCol, depth + 0.03f);
        }
        else
        {
            float pip = convergence01 > 0.85f ? 5f : 3.5f;
            DrawNavalSegment(batcher, cPt + new Vector2(-pip, 0f), cPt + new Vector2(pip, 0f), 1.8f, brCol, depth + 0.03f);
            DrawNavalSegment(batcher, cPt + new Vector2(0f, -pip * 0.7f), cPt + new Vector2(0f, pip * 0.7f), 1.8f, brCol, depth + 0.03f);
        }
    }

    internal static bool IsMinimalNavalGuidanceEnabled() =>
        (Configuration.ProfileManager.CurrentProfile?.MinimalNavalGuidance == true) ||
        string.Equals(Environment.GetEnvironmentVariable("TAZUO_MINIMAL_NAVAL_GUIDANCE"), "1", StringComparison.Ordinal);

    // Draws clean contextual sea guidance (1A default: active-side tapered arc + water reticle; 1B minimal: reticle only)
    // When Sailing/Helm Mode is active, DrawNavalHelmWorldOverlay owns the unified projection so nothing double-draws.
    private void DrawNavalRangeOverlay(UltimaBatcher2D batcher)
    {
        if (!_navalRangeOverlay.Active || _world == null)
            return;

        if (_navalHelm.Active && _navalRangeOverlay.BoatSerial == _navalHelm.BoatSerial)
            return;

        EnsureNavalTextures(batcher.GraphicsDevice);

        float cx = _navalRangeOverlay.OriginX;
        float cy = _navalRangeOverlay.OriginY;
        float cz = _navalRangeOverlay.OriginZ;
        byte facing = _navalRangeOverlay.Facing;

        if (_navalRangeOverlay.BoatSerial != 0)
        {
            if (!_world.BoatMovingManager.TryGetBoatWorldCenter(_navalRangeOverlay.BoatSerial, out cx, out cy, out cz))
                return;
        }

        bool minimal = IsMinimalNavalGuidanceEnabled();
        float depth = RenderDepth.At((int)(cx + cy) + _navalRangeOverlay.MaxRange, (int)cz + 8);

        if (_navalRangeOverlay.ManualMode)
        {
            // Manual aimed targeting (Shore Battery or Free-Mode Panel Aimed Shot)
            if (TryGetCursorWorldPoint(out float hx, out float hy, out float hz))
            {
                float dx = hx - cx;
                float dy = hy - cy;
                float dist = MathF.Sqrt(dx * dx + dy * dy);
                bool tooClose = dist < _navalRangeOverlay.MinRange;
                bool tooFar = dist > _navalRangeOverlay.MaxRange;
                bool valid = !tooClose && !tooFar;

                Color reticleColor = valid
                    ? new Color(118, 245, 168, 225)
                    : new Color(255, 86, 78, 235);

                if (!minimal && dist > 0.1f)
                {
                    float aimAng = MathF.Atan2(dy, dx);
                    if (tooClose)
                    {
                        DrawNavalTaperedArc(batcher, cx, cy, cz + 1f, _navalRangeOverlay.MinRange, aimAng, 0.34f, 14, 2.4f, new Color(255, 82, 74, 215), depth, withEndTicks: true);
                    }
                    else if (tooFar)
                    {
                        DrawNavalTaperedArc(batcher, cx, cy, cz + 1f, _navalRangeOverlay.MaxRange, aimAng, 0.30f, 16, 2.4f, new Color(255, 82, 74, 215), depth, withEndTicks: true);
                    }
                    else
                    {
                        DrawNavalTaperedArc(batcher, cx, cy, cz + 1f, _navalRangeOverlay.MaxRange, aimAng, 0.24f, 14, 1.6f, new Color(235, 220, 178, 88), depth, withEndTicks: true);
                    }
                }

                DrawNavalWaterReticle(batcher, hx, hy, hz + 1f, Math.Max(0.55f, _navalRangeOverlay.ManualScatter), reticleColor, depth + 0.04f, 0.65f, !valid);
            }
            return;
        }

        // Free Deck Mode with Ship Panel open: show ONLY the single cursor-side soft tapered arc (1A), or nothing (1B)!
        if (minimal || _navalRangeOverlay.BoatSerial == 0)
            return;

        Direction portDir = (Direction)((facing + 6) & 7);
        Direction starDir = (Direction)((facing + 2) & 7);
        Vector2 pVec = BoatMovingManager.StepDeltaWorld(portDir);
        Vector2 sVec = BoatMovingManager.StepDeltaWorld(starDir);
        if (sVec.LengthSquared() < 0.01f)
            return;
        sVec.Normalize();
        if (pVec.LengthSquared() >= 0.01f)
            pVec.Normalize();

        bool pickStarboard = true;
        if (UIManager.IsMouseOverWorld && TryGetCursorWorldPoint(out float mx, out float my, out _))
        {
            pickStarboard = Vector2.Dot(new Vector2(mx - cx, my - cy), sVec) >= 0f;
        }

        Vector2 activeVec = pickStarboard ? sVec : pVec;
        float ang = MathF.Atan2(activeVec.Y, activeVec.X);

        // Single soft feathered ivory-gold water-light arc at AutoRange
        DrawNavalTaperedArc(batcher, cx, cy, cz + 1f, _navalRangeOverlay.AutoRange, ang, 0.42f, 22, 3.2f, new Color(252, 230, 158, 192), depth, withEndTicks: true);

        // Soft water-glow landing reticle at AutoRange on the active side
        float aimX = cx + activeVec.X * _navalRangeOverlay.AutoRange;
        float aimY = cy + activeVec.Y * _navalRangeOverlay.AutoRange;
        DrawNavalWaterReticle(batcher, aimX, aimY, cz + 1f, Math.Max(0.70f, _navalRangeOverlay.AutoScatter), new Color(252, 226, 146, 234), depth + 0.03f);
    }

    // World-pass (lit/premultiplied): shadows, billowing smoke, flying planks/stone, animated water geysers, iron shell core
    private void DrawNavalEffects(UltimaBatcher2D batcher)
    {
        if (_navalProjectiles.Count == 0 && _navalParticles.Count == 0 && _navalBursts.Count == 0)
            return;

        EnsureNavalTextures(batcher.GraphicsDevice);

        // 1. Non-emissive particles (black-powder smoke, charred explosion smoke, water droplets, wood splinters, stone chunks)
        for (int i = 0; i < _navalParticles.Count; i++)
        {
            var p = _navalParticles[i];
            if (p.Emissive) continue;
            float t = Math.Clamp(p.Age / p.Life, 0f, 1f);
            float size = MathHelper.Lerp(p.SizeStart, p.SizeEnd, t);
            Color col = Color.Lerp(p.ColorStart, p.ColorEnd, t);
            if (col.A <= 2) continue;

            Vector2 basePt = WorldToNavalScreen(p.WorldX, p.WorldY, p.WorldZ);
            var center = new Vector2(basePt.X + p.ScreenOffset.X, basePt.Y + p.ScreenOffset.Y - p.HeightPx);
            float depth = RenderDepth.At((int)(p.WorldX + p.WorldY) + 2, (int)p.WorldZ + 28);

            if (p.Kind == NavalParticleKind.Smoke)
            {
                var src = new Rectangle((p.Variant & 3) * NAVAL_SMOKE_SZ, 0, NAVAL_SMOKE_SZ, NAVAL_SMOKE_SZ);
                DrawNavalCentered(batcher, _navalSmokeAtlasTex, src, center, col, p.Rotation,
                    new Vector2(size / NAVAL_SMOKE_SZ), depth);
            }
            else if (p.Kind == NavalParticleKind.WoodSplinter)
            {
                DrawNavalCentered(batcher, _navalSplinterTex, null, center, col, p.Rotation,
                    new Vector2(size / _navalSplinterTex.Width, (size * 0.45f) / _navalSplinterTex.Height), depth);
            }
            else if (p.Kind == NavalParticleKind.StoneDebris)
            {
                DrawNavalCentered(batcher, _navalCannonballTex, null, center, col, p.Rotation,
                    new Vector2(size / _navalCannonballTex.Width), depth);
            }
            else
            {
                DrawNavalCentered(batcher, _navalSoftCircleTex, null, center, col, p.Rotation,
                    new Vector2(size / _navalSoftCircleTex.Width), depth);
            }
        }

        // 2. Animated water geysers (lit/frothy sea columns anchored at bottom!)
        for (int i = 0; i < _navalBursts.Count; i++)
        {
            var b = _navalBursts[i];
            if (b.Kind != NavalBurstKind.WaterGeyser || b.Age < 0f) continue;
            float t = Math.Clamp(b.Age / b.Life, 0f, 0.999f);
            int frame = Math.Clamp((int)(t * NAVAL_GEYSER_FRAMES), 0, NAVAL_GEYSER_FRAMES - 1);
            var src = new Rectangle(frame * NAVAL_GEYSER_FRAME_W, 0, NAVAL_GEYSER_FRAME_W, NAVAL_GEYSER_FRAME_H);

            float fade = t > 0.72f ? Math.Clamp((1f - t) / 0.28f, 0f, 1f) : 1f;
            Color col = new(b.Tint.R, b.Tint.G, b.Tint.B, (byte)(b.Tint.A * fade));
            Vector2 basePt = WorldToNavalScreen(b.WorldX, b.WorldY, b.WorldZ);
            // Anchor near base of geyser so it erupts upward from the sea surface!
            var center = new Vector2(basePt.X + b.ScreenOffset.X, basePt.Y + b.ScreenOffset.Y - NAVAL_GEYSER_FRAME_H * b.Scale * 0.44f);
            float depth = RenderDepth.At((int)(b.WorldX + b.WorldY) + 3, (int)b.WorldZ + 32);
            DrawNavalCentered(batcher, _navalGeyserAtlasTex, src, center, col, b.Rotation, new Vector2(b.Scale), depth);
        }

        // 3. Projectile water shadows + heavy metallic shell cores
        for (int i = 0; i < _navalProjectiles.Count; i++)
        {
            var pr = _navalProjectiles[i];
            float t = Math.Clamp(pr.ElapsedSec / pr.DurationSec, 0f, 1f);
            float wx = MathHelper.Lerp(pr.SrcX, pr.DstX, t);
            float wy = MathHelper.Lerp(pr.SrcY, pr.DstY, t);
            float wz = MathHelper.Lerp(pr.SrcZ, pr.DstZ, t);
            float arc = 4f * pr.PeakHeightPx * t * (1f - t);

            Vector2 ground = WorldToNavalScreen(wx, wy, wz);
            float ballY = ground.Y - arc - 8f;
            float depth = RenderDepth.At((int)(wx + wy) + 3, (int)wz + 40);

            float shadowAlpha = Math.Clamp(0.48f * (1f - arc / 240f), 0.12f, 0.48f);
            float shadowScale = (pr.Ammo == NavalAmmoVisual.ShoreHeavyShell ? 16f : 11f) * (1f - arc / 320f);
            DrawNavalCentered(
                batcher, _navalSoftCircleTex, null, ground,
                new Color((byte)0, (byte)0, (byte)0, (byte)(shadowAlpha * 255f)),
                0f, new Vector2(shadowScale / 32f, (shadowScale * 0.52f) / 32f),
                RenderDepth.At((int)(wx + wy), (int)wz + 1)
            );

            if (pr.Ammo == NavalAmmoVisual.Grapeshot)
            {
                for (int k = 0; k < 7; k++)
                {
                    float spread = (0.25f + 0.75f * t) * 15f;
                    float a = k * 0.91f + pr.Spin * 0.25f;
                    var off = new Vector2(MathF.Cos(a) * spread, MathF.Sin(a) * spread * 0.65f);
                    DrawNavalCentered(batcher, _navalCannonballTex, null, new Vector2(ground.X, ballY) + off,
                        Color.White, pr.Spin, new Vector2(0.18f), depth + 0.01f);
                }
            }
            else if (pr.Ammo == NavalAmmoVisual.FireChainshot)
            {
                var arm = new Vector2(MathF.Cos(pr.Spin) * 7.5f, MathF.Sin(pr.Spin) * 4.5f);
                DrawNavalCentered(batcher, _navalCannonballTex, null, new Vector2(ground.X, ballY) + arm,
                    new Color(255, 215, 165, 255), pr.Spin, new Vector2(0.28f), depth + 0.01f);
                DrawNavalCentered(batcher, _navalCannonballTex, null, new Vector2(ground.X, ballY) - arm,
                    new Color(255, 215, 165, 255), pr.Spin, new Vector2(0.28f), depth + 0.01f);
            }
            else
            {
                float ballSz = pr.Ammo == NavalAmmoVisual.ShoreHeavyShell ? 14.5f : 10.5f;
                DrawNavalCentered(batcher, _navalCannonballTex, null, new Vector2(ground.X, ballY),
                    Color.White, pr.Spin, new Vector2(ballSz / 32f), depth + 0.01f);
            }
        }
    }

    // Dynamic illumination pass inside PrepareLightsRendering (already BlendState.Additive!)
    private void DrawNavalDynamicLights(UltimaBatcher2D batcher)
    {
        if (_navalLights.Count == 0 && _navalProjectiles.Count == 0)
            return;

        EnsureNavalTextures(batcher.GraphicsDevice);

        for (int i = 0; i < _navalLights.Count; i++)
        {
            var l = _navalLights[i];
            float t = Math.Clamp(l.Age / l.Life, 0f, 1f);
            float intensity = MathF.Pow(1f - t, 1.5f);
            float rad = l.RadiusPx * (0.72f + 0.48f * MathF.Sqrt(t));
            Vector2 pos = WorldToNavalScreen(l.WorldX, l.WorldY, l.WorldZ) - new Vector2(0f, l.HeightPx);
            Color col = new(l.Tint.R, l.Tint.G, l.Tint.B, (byte)(255f * intensity));
            DrawNavalCentered(batcher, _navalFlashLightTex, null, pos, col, 0f,
                new Vector2(rad / _navalFlashLightTex.Width, (rad * 0.72f) / _navalFlashLightTex.Height), 0f);
        }

        // Flying shells cast a subtle warm glow across the dark sea beneath them
        for (int i = 0; i < _navalProjectiles.Count; i++)
        {
            var pr = _navalProjectiles[i];
            float t = Math.Clamp(pr.ElapsedSec / pr.DurationSec, 0f, 1f);
            float wx = MathHelper.Lerp(pr.SrcX, pr.DstX, t);
            float wy = MathHelper.Lerp(pr.SrcY, pr.DstY, t);
            float wz = MathHelper.Lerp(pr.SrcZ, pr.DstZ, t);
            float arc = 4f * pr.PeakHeightPx * t * (1f - t);
            Vector2 pos = WorldToNavalScreen(wx, wy, wz) - new Vector2(0f, arc * 0.5f);
            float rad = pr.Ammo == NavalAmmoVisual.FireChainshot ? 135f : 95f;
            DrawNavalCentered(batcher, _navalFlashLightTex, null, pos, new Color(255, 160, 68, 130), 0f,
                new Vector2(rad / _navalFlashLightTex.Width, (rad * 0.72f) / _navalFlashLightTex.Height), 0f);
        }
    }

    // Post-Lighting Additive Emissive Pass: blazing muzzle blast cones, multi-frame fireballs, shockwaves, high-speed shell tracers & sparks!
    private void DrawNavalPostLightingOverlay(UltimaBatcher2D batcher, Matrix presentScaleMatrix)
    {
        if (_navalProjectiles.Count == 0 && _navalBursts.Count == 0 && _navalParticles.Count == 0)
            return;

        EnsureNavalTextures(batcher.GraphicsDevice);

        // Match _worldRtMatrix camera shake so emissive fire stays locked to world pixels
        Matrix transform = Matrix.CreateTranslation(-_navalShakeOffset.X, -_navalShakeOffset.Y, 0f) * Camera.ViewTransformMatrix * presentScaleMatrix;
        batcher.Begin(null, transform);
        batcher.SetBlendState(BlendState.Additive);

        // 1. Velocity-aligned blazing artillery shell tracer streaks!
        for (int i = 0; i < _navalProjectiles.Count; i++)
        {
            var pr = _navalProjectiles[i];
            float t = Math.Clamp(pr.ElapsedSec / pr.DurationSec, 0f, 1f);
            float wx = MathHelper.Lerp(pr.SrcX, pr.DstX, t);
            float wy = MathHelper.Lerp(pr.SrcY, pr.DstY, t);
            float wz = MathHelper.Lerp(pr.SrcZ, pr.DstZ, t);
            float arc = 4f * pr.PeakHeightPx * t * (1f - t);

            Vector2 curr = WorldToNavalScreen(wx, wy, wz) - new Vector2(0f, arc + 8f);
            float tPrev = Math.Max(0f, t - 0.04f);
            float wx0 = MathHelper.Lerp(pr.SrcX, pr.DstX, tPrev);
            float wy0 = MathHelper.Lerp(pr.SrcY, pr.DstY, tPrev);
            float wz0 = MathHelper.Lerp(pr.SrcZ, pr.DstZ, tPrev);
            float arc0 = 4f * pr.PeakHeightPx * tPrev * (1f - tPrev);
            Vector2 prev = WorldToNavalScreen(wx0, wy0, wz0) - new Vector2(0f, arc0 + 8f);

            Vector2 vel = curr - prev;
            float angle = vel.LengthSquared() > 0.001f ? MathF.Atan2(vel.Y, vel.X) : 0f;
            Vector2 dir = vel.LengthSquared() > 0.001f ? Vector2.Normalize(vel) : Vector2.UnitX;

            float lenScale = pr.Ammo == NavalAmmoVisual.ShoreHeavyShell ? 1.25f
                : pr.Ammo == NavalAmmoVisual.FireChainshot ? 1.15f : 0.92f;
            float widScale = pr.Ammo == NavalAmmoVisual.ShoreHeavyShell ? 1.15f
                : pr.Ammo == NavalAmmoVisual.FireChainshot ? 1.25f : 0.85f;

            // Place tracer slightly behind shell head so hot core sits right on the cannonball
            Vector2 tracerCenter = curr - dir * (16f * lenScale);
            Color tracerCol = pr.Ammo == NavalAmmoVisual.FireChainshot
                ? new Color(255, 196, 86, 255)
                : new Color(255, 224, 152, 240);

            DrawNavalCentered(batcher, _navalTracerTex, null, tracerCenter, tracerCol, angle,
                new Vector2(lenScale, widScale), 0f);
        }

        // 2. Animated directional muzzle blasts & multi-frame volumetric fireball explosions!
        for (int i = 0; i < _navalBursts.Count; i++)
        {
            var b = _navalBursts[i];
            if (b.Age < 0f || b.Kind == NavalBurstKind.WaterGeyser) continue;

            float t = Math.Clamp(b.Age / b.Life, 0f, 0.999f);
            Vector2 basePt = WorldToNavalScreen(b.WorldX, b.WorldY, b.WorldZ);
            var center = new Vector2(basePt.X + b.ScreenOffset.X, basePt.Y + b.ScreenOffset.Y - b.HeightPx);

            if (b.Kind == NavalBurstKind.MuzzleBlast)
            {
                int frame = Math.Clamp((int)(t * NAVAL_MUZZLE_FRAMES), 0, NAVAL_MUZZLE_FRAMES - 1);
                var src = new Rectangle(frame * NAVAL_MUZZLE_FRAME_W, 0, NAVAL_MUZZLE_FRAME_W, NAVAL_MUZZLE_FRAME_H);
                float fade = MathF.Pow(1f - t, 0.55f);
                Color col = new(b.Tint.R, b.Tint.G, b.Tint.B, (byte)(b.Tint.A * fade));
                DrawNavalCentered(batcher, _navalMuzzleAtlasTex, src, center, col, b.Rotation, new Vector2(b.Scale), 0f);
            }
            else if (b.Kind == NavalBurstKind.ExplosionFireball)
            {
                int frame = Math.Clamp((int)(t * NAVAL_EXPLOSION_FRAMES), 0, NAVAL_EXPLOSION_FRAMES - 1);
                var src = new Rectangle(frame * NAVAL_EXPLOSION_FRAME_SZ, 0, NAVAL_EXPLOSION_FRAME_SZ, NAVAL_EXPLOSION_FRAME_SZ);
                float grow = 0.78f + 0.45f * MathF.Sqrt(t);
                float fade = t > 0.65f ? Math.Clamp((1f - t) / 0.35f, 0f, 1f) : 1f;
                Color col = new(b.Tint.R, b.Tint.G, b.Tint.B, (byte)(b.Tint.A * fade));
                DrawNavalCentered(batcher, _navalExplosionAtlasTex, src, center, col, b.Rotation, new Vector2(b.Scale * grow), 0f);
            }
        }

        // 3. Emissive shockwaves, glowing embers, and burning deck flames
        for (int i = 0; i < _navalParticles.Count; i++)
        {
            var p = _navalParticles[i];
            if (!p.Emissive) continue;
            float t = Math.Clamp(p.Age / p.Life, 0f, 1f);
            float size = MathHelper.Lerp(p.SizeStart, p.SizeEnd, t);
            Color col = Color.Lerp(p.ColorStart, p.ColorEnd, t);
            if (col.A <= 2) continue;

            Vector2 basePt = WorldToNavalScreen(p.WorldX, p.WorldY, p.WorldZ);
            var center = new Vector2(basePt.X + p.ScreenOffset.X, basePt.Y + p.ScreenOffset.Y - p.HeightPx);

            if (p.Kind == NavalParticleKind.Shockwave)
            {
                DrawNavalCentered(batcher, _navalShockwaveTex, null, center, col, p.Rotation,
                    new Vector2(size / _navalShockwaveTex.Width, (size * 0.68f) / _navalShockwaveTex.Height), 0f);
            }
            else
            {
                DrawNavalCentered(batcher, _navalFlashLightTex, null, center, col, p.Rotation,
                    new Vector2(size / _navalFlashLightTex.Width), 0f);
            }
        }

        batcher.SetBlendState(null);
        batcher.End();
    }

    private void EnsureNavalTextures(GraphicsDevice gd)
    {
        if (_navalLinePixelTex == null || _navalLinePixelTex.IsDisposed)
        {
            _navalLinePixelTex = new Texture2D(gd, 1, 1);
            _navalLinePixelTex.SetData(new[] { Color.White });
        }

        if (_navalSoftCircleTex == null || _navalSoftCircleTex.IsDisposed)
        {
            _navalSoftCircleTex = new Texture2D(gd, 32, 32);
            var px = new Color[32 * 32];
            for (int y = 0; y < 32; y++)
            for (int x = 0; x < 32; x++)
            {
                float d = new Vector2((x + 0.5f - 16f) / 16f, (y + 0.5f - 16f) / 16f).Length();
                float a = MathF.Pow(Math.Clamp(1f - d, 0f, 1f), 2.0f);
                px[y * 32 + x] = new Color(a, a, a, a);
            }
            _navalSoftCircleTex.SetData(px);
        }

        if (_navalFlashLightTex == null || _navalFlashLightTex.IsDisposed)
        {
            _navalFlashLightTex = new Texture2D(gd, 64, 64);
            var px = new Color[64 * 64];
            for (int y = 0; y < 64; y++)
            for (int x = 0; x < 64; x++)
            {
                float d = new Vector2((x + 0.5f - 32f) / 31f, (y + 0.5f - 32f) / 31f).Length();
                float a = MathF.Pow(Math.Clamp(1f - d, 0f, 1f), 2.4f);
                float core = MathF.Exp(-d * d * 9f);
                float r = Math.Clamp(1f, 0f, 1f);
                float g = Math.Clamp(0.86f + core * 0.14f, 0f, 1f);
                float b = Math.Clamp(0.55f + core * 0.45f, 0f, 1f);
                px[y * 64 + x] = new Color(r, g, b, Math.Clamp(a, 0f, 1f));
            }
            _navalFlashLightTex.SetData(px);
        }

        if (_navalExplosionAtlasTex == null || _navalExplosionAtlasTex.IsDisposed)
        {
            _navalExplosionAtlasTex = new Texture2D(gd, NAVAL_EXPLOSION_FRAMES * NAVAL_EXPLOSION_FRAME_SZ, NAVAL_EXPLOSION_FRAME_SZ);
            _navalExplosionAtlasTex.SetData(NavalArtillerySprites.BuildExplosionAtlas(NAVAL_EXPLOSION_FRAMES, NAVAL_EXPLOSION_FRAME_SZ));
        }

        if (_navalMuzzleAtlasTex == null || _navalMuzzleAtlasTex.IsDisposed)
        {
            _navalMuzzleAtlasTex = new Texture2D(gd, NAVAL_MUZZLE_FRAMES * NAVAL_MUZZLE_FRAME_W, NAVAL_MUZZLE_FRAME_H);
            _navalMuzzleAtlasTex.SetData(NavalArtillerySprites.BuildMuzzleAtlas(NAVAL_MUZZLE_FRAMES, NAVAL_MUZZLE_FRAME_W, NAVAL_MUZZLE_FRAME_H));
        }

        if (_navalShockwaveTex == null || _navalShockwaveTex.IsDisposed)
        {
            _navalShockwaveTex = new Texture2D(gd, 96, 96);
            _navalShockwaveTex.SetData(NavalArtillerySprites.BuildShockwaveTexture(96));
        }

        if (_navalTracerTex == null || _navalTracerTex.IsDisposed)
        {
            _navalTracerTex = new Texture2D(gd, 64, 24);
            _navalTracerTex.SetData(NavalArtillerySprites.BuildTracerTexture(64, 24));
        }

        if (_navalSmokeAtlasTex == null || _navalSmokeAtlasTex.IsDisposed)
        {
            _navalSmokeAtlasTex = new Texture2D(gd, NAVAL_SMOKE_VARIANTS * NAVAL_SMOKE_SZ, NAVAL_SMOKE_SZ);
            _navalSmokeAtlasTex.SetData(NavalArtillerySprites.BuildSmokeAtlas(NAVAL_SMOKE_VARIANTS, NAVAL_SMOKE_SZ));
        }

        if (_navalGeyserAtlasTex == null || _navalGeyserAtlasTex.IsDisposed)
        {
            _navalGeyserAtlasTex = new Texture2D(gd, NAVAL_GEYSER_FRAMES * NAVAL_GEYSER_FRAME_W, NAVAL_GEYSER_FRAME_H);
            _navalGeyserAtlasTex.SetData(NavalArtillerySprites.BuildGeyserAtlas(NAVAL_GEYSER_FRAMES, NAVAL_GEYSER_FRAME_W, NAVAL_GEYSER_FRAME_H));
        }

        if (_navalCannonballTex == null || _navalCannonballTex.IsDisposed)
        {
            _navalCannonballTex = new Texture2D(gd, 32, 32);
            var px = new Color[32 * 32];
            for (int y = 0; y < 32; y++)
            for (int x = 0; x < 32; x++)
            {
                float nx = (x + 0.5f - 16f) / 14.5f;
                float ny = (y + 0.5f - 16f) / 14.5f;
                float r2 = nx * nx + ny * ny;
                if (r2 >= 1f) continue;
                float nz = MathF.Sqrt(1f - r2);
                float diff = Math.Clamp(nx * -0.45f + ny * -0.55f + nz * 0.70f, 0f, 1f);
                float spec = MathF.Pow(Math.Clamp(nx * -0.35f + ny * -0.45f + nz * 0.82f, 0f, 1f), 14f);
                float edge = Math.Clamp((1f - MathF.Sqrt(r2)) * 8f, 0f, 1f);
                float r = Math.Clamp(0.16f + diff * 0.34f + spec * 0.65f, 0f, 1f);
                float g = Math.Clamp(0.15f + diff * 0.32f + spec * 0.58f, 0f, 1f);
                float b = Math.Clamp(0.17f + diff * 0.34f + spec * 0.52f, 0f, 1f);
                px[y * 32 + x] = new Color(r * edge, g * edge, b * edge, edge);
            }
            _navalCannonballTex.SetData(px);
        }

        if (_navalSplinterTex == null || _navalSplinterTex.IsDisposed)
        {
            _navalSplinterTex = new Texture2D(gd, 28, 12);
            var px = new Color[28 * 12];
            for (int y = 0; y < 12; y++)
            for (int x = 0; x < 28; x++)
            {
                float ux = MathF.Abs((x + 0.5f - 14f) / 13f);
                float uy = MathF.Abs((y + 0.5f - 6f) / 5f);
                float jag = 0.85f + 0.15f * MathF.Sin(y * 3.1f + x * 0.7f);
                float edge = Math.Clamp((jag - MathF.Max(ux - 0.45f, 0f) / 0.55f), 0f, 1f)
                           * Math.Clamp(1f - MathF.Max(uy - 0.35f, 0f) / 0.65f, 0f, 1f);
                float grain = 0.74f + 0.26f * MathF.Sin(y * 2.1f + x * 0.35f);
                // Slightly charred tip on one end
                float charTip = x > 20 ? 0.55f : 1.0f;
                px[y * 28 + x] = new Color(grain * charTip * edge, grain * charTip * 0.92f * edge, grain * charTip * 0.82f * edge, edge);
            }
            _navalSplinterTex.SetData(px);
        }

        if (_navalWaterRingTex == null || _navalWaterRingTex.IsDisposed)
        {
            _navalWaterRingTex = new Texture2D(gd, 64, 64);
            var px = new Color[64 * 64];
            for (int y = 0; y < 64; y++)
            for (int x = 0; x < 64; x++)
            {
                float nx = (x + 0.5f - 32f) / 30f;
                float ny = (y + 0.5f - 32f) / 30f;
                float d = MathF.Sqrt(nx * nx + ny * ny);
                if (d > 1f) continue;
                float ring1 = MathF.Exp(-MathF.Pow((d - 0.82f) / 0.10f, 2f));
                float ring2 = MathF.Exp(-MathF.Pow((d - 0.48f) / 0.12f, 2f)) * 0.65f;
                float breakup = 0.76f + 0.24f * MathF.Sin(MathF.Atan2(ny, nx) * 9f + d * 12f);
                float foam = Math.Clamp((ring1 + ring2) * breakup, 0f, 1f);
                if (foam < 0.005f) continue;
                px[y * 64 + x] = new Color(foam, 0f, foam, foam);
            }
            _navalWaterRingTex.SetData(px);
        }
    }

    private static float NextHash01(ref uint state)
    {
        state ^= state << 13;
        state ^= state >> 17;
        state ^= state << 5;
        return (state & 0xFFFF) / 65535f;
    }

    private void DisposeNavalEffects()
    {
        _navalLinePixelTex?.Dispose(); _navalLinePixelTex = null;
        _navalSoftCircleTex?.Dispose(); _navalSoftCircleTex = null;
        _navalFlashLightTex?.Dispose(); _navalFlashLightTex = null;
        _navalExplosionAtlasTex?.Dispose(); _navalExplosionAtlasTex = null;
        _navalMuzzleAtlasTex?.Dispose(); _navalMuzzleAtlasTex = null;
        _navalShockwaveTex?.Dispose(); _navalShockwaveTex = null;
        _navalTracerTex?.Dispose(); _navalTracerTex = null;
        _navalSmokeAtlasTex?.Dispose(); _navalSmokeAtlasTex = null;
        _navalGeyserAtlasTex?.Dispose(); _navalGeyserAtlasTex = null;
        _navalCannonballTex?.Dispose(); _navalCannonballTex = null;
        _navalSplinterTex?.Dispose(); _navalSplinterTex = null;
        _navalWaterRingTex?.Dispose(); _navalWaterRingTex = null;

        _navalProjectiles.Clear();
        _navalParticles.Clear();
        _navalBursts.Clear();
        _navalLights.Clear();
        _navalSplashRings.Clear();
        _navalShipDamageStages.Clear();
        _navalRangeOverlay = default;
        _navalShakeMagnitude = 0f;
        _navalShakeOffset = Vector2.Zero;
    }
}

/// <summary>
/// Deterministic high-resolution multi-frame procedural sprite atlas generator for naval artillery VFX
/// (volumetric blackbody fireball explosions, directional muzzle blasts, shockwaves, blazing shell tracers,
/// turbulent gunsmoke clouds, and erupting sea geysers). Pure CPU pixel buffers for fast startup & offline inspection.
/// </summary>
internal static class NavalArtillerySprites
{
    private static float Hash2(int x, int y, int seed)
    {
        uint h = (uint)(x * 374761393 + y * 668265263 + seed * 1442695041);
        h = (h ^ (h >> 13)) * 1274126177u;
        return ((h ^ (h >> 16)) & 0xFFFF) / 65535f;
    }

    private static float SmoothNoise(float x, float y, int seed)
    {
        int ix = (int)MathF.Floor(x);
        int iy = (int)MathF.Floor(y);
        float fx = x - ix;
        float fy = y - iy;
        fx = fx * fx * (3f - 2f * fx);
        fy = fy * fy * (3f - 2f * fy);
        float a = Hash2(ix, iy, seed);
        float b = Hash2(ix + 1, iy, seed);
        float c = Hash2(ix, iy + 1, seed);
        float d = Hash2(ix + 1, iy + 1, seed);
        return MathHelper.Lerp(MathHelper.Lerp(a, b, fx), MathHelper.Lerp(c, d, fx), fy);
    }

    private static float Fbm(float x, float y, int seed, int octaves = 4)
    {
        float sum = 0f;
        float amp = 0.5f;
        float norm = 0f;
        for (int o = 0; o < octaves; o++)
        {
            sum += SmoothNoise(x, y, seed + o * 97) * amp;
            norm += amp;
            x *= 2.07f;
            y *= 2.07f;
            amp *= 0.5f;
        }
        return sum / norm;
    }

    // Physically inspired blackbody fire temperature ramp: 0=dark ember -> 0.35=deep red -> 0.62=vivid orange -> 0.85=bright gold -> 1.0=incandescent white
    private static void BlackbodyFire(float temp, out float r, out float g, out float b)
    {
        temp = Math.Clamp(temp, 0f, 1f);
        if (temp < 0.25f)
        {
            float k = temp / 0.25f;
            r = 0.55f * k;
            g = 0.08f * k;
            b = 0.02f * k;
        }
        else if (temp < 0.55f)
        {
            float k = (temp - 0.25f) / 0.30f;
            r = MathHelper.Lerp(0.55f, 1.00f, k);
            g = MathHelper.Lerp(0.08f, 0.42f, k);
            b = MathHelper.Lerp(0.02f, 0.05f, k);
        }
        else if (temp < 0.82f)
        {
            float k = (temp - 0.55f) / 0.27f;
            r = 1.00f;
            g = MathHelper.Lerp(0.42f, 0.86f, k);
            b = MathHelper.Lerp(0.05f, 0.24f, k);
        }
        else
        {
            float k = (temp - 0.82f) / 0.18f;
            r = 1.00f;
            g = MathHelper.Lerp(0.86f, 0.99f, k);
            b = MathHelper.Lerp(0.24f, 0.88f, k);
        }
    }

    public static Color[] BuildExplosionAtlas(int frames, int sz)
    {
        int atlasW = frames * sz;
        var px = new Color[atlasW * sz];
        float half = sz * 0.5f;

        for (int f = 0; f < frames; f++)
        {
            float phase = f / (float)Math.Max(1, frames - 1); // 0..1
            // Rapid detonation expansion: starts punchy at 0.58 and blooms to 0.96
            float maxRad = MathHelper.Lerp(0.58f, 0.96f, MathF.Pow(phase, 0.55f));
            float cool = MathF.Pow(phase, 1.15f) * 0.58f;
            float frameFade = phase > 0.72f ? Math.Clamp((1f - phase) / 0.28f * 0.75f + 0.25f, 0f, 1f) : 1f;

            for (int y = 0; y < sz; y++)
            for (int x = 0; x < sz; x++)
            {
                float nx = (x + 0.5f - half) / half;
                float ny = (y + 0.5f - half) / half;
                float dist = MathF.Sqrt(nx * nx + ny * ny);
                float ang = MathF.Atan2(ny, nx);

                // Billowing turbulent fire lobes + sharp radial detonation jets
                float rays = 0.5f + 0.5f * MathF.Sin(ang * 7f + phase * 1.8f) * MathF.Cos(ang * 5f - 1.1f);
                float turb = Fbm(nx * 3.2f - phase * 1.2f, ny * 3.2f + phase * 0.8f, 101 + f * 3, 4);
                float fine = Fbm(nx * 6.8f + 2.1f, ny * 6.8f - phase * 1.9f, 307, 3);

                float edgeRad = maxRad * (0.76f + 0.34f * turb + 0.16f * rays * (1f - phase * 0.4f));
                float warpedR = dist / Math.Max(0.20f, edgeRad);
                if (warpedR >= 1.05f) continue;

                // Full-bodied turbulent fireball cloud (only mildly hollows at very end)
                float hollow = phase > 0.58f
                    ? Math.Clamp(0.58f + (dist - (phase - 0.58f) * 0.35f) * 1.6f, 0.52f, 1f)
                    : 1f;
                float body = Math.Clamp((1f - warpedR) * 2.15f, 0f, 1f);
                body = MathF.Pow(body, 0.85f) * (0.68f + 0.45f * fine) * hollow;

                // Blinding white-hot detonation core in early frames
                float flashCore = MathF.Exp(-dist * dist * (7.5f + phase * 10f)) * Math.Clamp(1.15f - phase * 1.65f, 0f, 1f);

                float temp = Math.Clamp(body * 0.92f + flashCore * 0.95f - cool + (turb - 0.42f) * 0.38f, 0f, 1f);
                float alpha = Math.Clamp((body * 1.12f + flashCore) * frameFade, 0f, 1f);
                if (alpha < 0.01f) continue;

                BlackbodyFire(temp, out float r, out float g, out float b);
                px[y * atlasW + f * sz + x] = new Color(r, g, b, alpha);
            }
        }
        return px;
    }

    public static Color[] BuildMuzzleAtlas(int frames, int fw, int fh)
    {
        int atlasW = frames * fw;
        var px = new Color[atlasW * fh];
        float cy = fh * 0.5f;

        for (int f = 0; f < frames; f++)
        {
            float phase = f / (float)Math.Max(1, frames - 1);
            float reach = MathHelper.Lerp(0.78f, 1.00f, MathF.Sqrt(phase));
            float fade = MathF.Pow(1f - phase * 0.78f, 1.0f);

            for (int y = 0; y < fh; y++)
            for (int x = 0; x < fw; x++)
            {
                // Cannon breech on left (u=0.14), jet blasts right (+X)
                float u = (x + 0.5f) / fw;
                float v = (y + 0.5f - cy) / (fh * 0.5f); // -1..1

                float dx = u - 0.14f;
                if (dx < -0.14f) continue;

                float turb = Fbm(u * 6.0f - phase * 2.8f, v * 4.8f, 503 + f * 5, 4);
                float absV = MathF.Abs(v);

                // Primary forward conical flame lance (fuller naval broadside blast)
                float coneHalfW = dx >= 0f
                    ? (0.20f + MathF.Pow(dx / Math.Max(0.1f, reach), 0.72f) * 0.70f) * (0.76f + 0.52f * turb)
                    : 0.22f * Math.Clamp(1f + dx / 0.14f, 0f, 1f);
                float forwardEnv = dx >= 0f
                    ? Math.Clamp(1f - dx / (reach * (0.78f + 0.34f * turb)), 0f, 1f)
                    : Math.Clamp(1f + dx / 0.14f, 0f, 1f);
                float radialEnv = Math.Clamp(1f - absV / Math.Max(0.05f, coneHalfW), 0f, 1f);
                float cone = MathF.Pow(forwardEnv, 0.70f) * MathF.Pow(radialEnv, 1.12f);

                // Signature perpendicular cannon-mouth side flare (classic artillery cross-flash!)
                float crossFlash = MathF.Exp(-MathF.Pow(dx / 0.085f, 2f)) * MathF.Exp(-MathF.Pow(absV / 0.68f, 2f)) * (1f - phase * 0.65f);

                // Blazing white-hot breech core
                float core = MathF.Exp(-(dx * dx * 28f + v * v * 10f)) * (1f - phase * 0.45f);

                float intensity = Math.Clamp((cone * 1.25f + crossFlash * 0.85f + core * 1.0f) * fade, 0f, 1f);
                if (intensity < 0.01f) continue;

                float temp = Math.Clamp(intensity * 0.88f + core * 0.55f + (1f - phase) * 0.18f, 0f, 1f);
                BlackbodyFire(temp, out float r, out float g, out float b);
                px[y * atlasW + f * fw + x] = new Color(r, g, b, intensity);
            }
        }
        return px;
    }

    public static Color[] BuildShockwaveTexture(int sz)
    {
        var px = new Color[sz * sz];
        float half = sz * 0.5f;
        for (int y = 0; y < sz; y++)
        for (int x = 0; x < sz; x++)
        {
            float nx = (x + 0.5f - half) / (half - 2f);
            float ny = (y + 0.5f - half) / (half - 2f);
            float d = MathF.Sqrt(nx * nx + ny * ny);
            if (d > 1.02f) continue;

            float ang = MathF.Atan2(ny, nx);
            float streak = 0.78f + 0.22f * Fbm(MathF.Cos(ang) * 4f, MathF.Sin(ang) * 4f, 709, 3);
            float mainRing = MathF.Exp(-MathF.Pow((d - 0.84f) / 0.085f, 2f));
            float innerEcho = MathF.Exp(-MathF.Pow((d - 0.62f) / 0.11f, 2f)) * 0.35f;
            float a = Math.Clamp((mainRing + innerEcho) * streak, 0f, 1f);
            if (a < 0.008f) continue;

            float temp = Math.Clamp(0.55f + mainRing * 0.40f, 0f, 1f);
            BlackbodyFire(temp, out float r, out float g, out float b);
            px[y * sz + x] = new Color(r, g, b, a);
        }
        return px;
    }

    public static Color[] BuildTracerTexture(int w, int h)
    {
        var px = new Color[w * h];
        float cy = h * 0.5f;
        for (int y = 0; y < h; y++)
        for (int x = 0; x < w; x++)
        {
            // Head on right (u=0.86), long fiery comet tail trailing left (u -> 0)
            float u = (x + 0.5f) / w;
            float v = (y + 0.5f - cy) / (h * 0.5f);
            float absV = MathF.Abs(v);

            float headDx = (u - 0.86f) / 0.14f;
            float head = MathF.Exp(-(headDx * headDx * 1.8f + v * v * 3.8f));

            float tailEnv = u <= 0.88f ? MathF.Pow(Math.Clamp(u / 0.88f, 0f, 1f), 1.65f) : Math.Clamp((1f - u) / 0.12f, 0f, 1f);
            float tailW = 0.22f + 0.52f * tailEnv;
            float tail = tailEnv * MathF.Exp(-MathF.Pow(absV / tailW, 2.2f));
            float flicker = 0.84f + 0.16f * SmoothNoise(u * 12f, v * 5f, 881);

            float a = Math.Clamp((head * 1.15f + tail * 0.85f) * flicker, 0f, 1f);
            if (a < 0.008f) continue;

            float temp = Math.Clamp(0.32f + tailEnv * 0.45f + head * 0.45f, 0f, 1f);
            BlackbodyFire(temp, out float r, out float g, out float b);
            px[y * w + x] = new Color(r, g, b, a);
        }
        return px;
    }

    public static Color[] BuildSmokeAtlas(int variants, int sz)
    {
        int atlasW = variants * sz;
        var px = new Color[atlasW * sz];
        float half = sz * 0.5f;
        for (int v = 0; v < variants; v++)
        {
            for (int y = 0; y < sz; y++)
            for (int x = 0; x < sz; x++)
            {
                float nx = (x + 0.5f - half) / (half - 2f);
                float ny = (y + 0.5f - half) / (half - 2f);
                float d = MathF.Sqrt(nx * nx + ny * ny);
                float n = Fbm(nx * 2.8f + v * 3.7f, ny * 2.8f - v * 2.1f, 911 + v * 41, 4);
                float rad = d / (0.68f + 0.36f * n);
                if (rad >= 1f) continue;
                float a = Math.Clamp(1f - rad, 0f, 1f);
                a = a * a * (3f - 2f * a);
                // Soft top-lit billowing volume shading
                float shade = Math.Clamp(0.84f - ny * 0.20f + (n - 0.5f) * 0.26f, 0.46f, 1f);
                px[y * atlasW + v * sz + x] = new Color(shade * a, shade * a, shade * a, a);
            }
        }
        return px;
    }

    public static Color[] BuildGeyserAtlas(int frames, int fw, int fh)
    {
        int atlasW = frames * fw;
        var px = new Color[atlasW * fh];
        float cx = fw * 0.5f;

        for (int f = 0; f < frames; f++)
        {
            float phase = f / (float)Math.Max(1, frames - 1);
            // Rapid shoot-up (0 -> 0.45), crest & fan out (0.45 -> 0.75), collapse (0.75 -> 1.0)
            float heightFrac = phase < 0.48f
                ? MathHelper.Lerp(0.32f, 0.95f, MathF.Sin((phase / 0.48f) * MathF.PI * 0.5f))
                : MathHelper.Lerp(0.95f, 0.62f, (phase - 0.48f) / 0.52f);
            float spreadWidth = MathHelper.Lerp(0.28f, 0.84f, phase);
            float fade = phase > 0.68f ? Math.Clamp((1f - phase) / 0.32f, 0f, 1f) : 1f;

            for (int y = 0; y < fh; y++)
            for (int x = 0; x < fw; x++)
            {
                // u=0 at bottom sea surface, u=1 at top of column
                float u = 1f - (y + 0.5f) / fh;
                float vx = (x + 0.5f - cx) / (fw * 0.5f); // -1..1
                float absX = MathF.Abs(vx);

                if (u > heightFrac + 0.08f) continue;

                float n = Fbm(vx * 4.5f, u * 6.5f - phase * 4.2f, 1201 + f * 7, 4);
                float hNorm = u / Math.Max(0.15f, heightFrac);
                // Narrow fast stem near bottom, fanning spray crown near top
                float colW = (0.20f + 0.24f * (1f - hNorm) + 0.48f * hNorm * hNorm * spreadWidth) * (0.72f + 0.52f * n);
                float baseEnv = Math.Clamp(u / 0.08f, 0f, 1f);
                float topEnv = Math.Clamp((1.05f - hNorm) / 0.25f, 0f, 1f);
                float latEnv = Math.Clamp(1f - absX / Math.Max(0.05f, colW), 0f, 1f);

                float foam = baseEnv * topEnv * MathF.Pow(latEnv, 1.15f) * (0.55f + 0.65f * n) * fade;
                // Extra frothy splash crown at base
                float baseFoam = MathF.Exp(-MathF.Pow(u / 0.14f, 2f)) * MathF.Exp(-MathF.Pow(absX / (0.38f + phase * 0.45f), 2f)) * (0.65f + 0.45f * n) * fade;
                float a = Math.Clamp(foam + baseFoam * 0.85f, 0f, 1f);
                if (a < 0.01f) continue;

                // Bright sunlit white foam crest shading into crisp turquoise-aqua sea core
                float crest = Math.Clamp(hNorm * 0.55f + n * 0.45f, 0f, 1f);
                float r = MathHelper.Lerp(0.74f, 0.98f, crest);
                float g = MathHelper.Lerp(0.90f, 1.00f, crest);
                float b = MathHelper.Lerp(0.95f, 1.00f, crest);
                px[y * atlasW + f * fw + x] = new Color(r * a, g * a, b * a, a);
            }
        }
        return px;
    }
}
