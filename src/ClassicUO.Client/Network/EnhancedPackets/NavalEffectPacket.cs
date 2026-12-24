// SPDX-License-Identifier: BSD-2-Clause

using ClassicUO.Game.Scenes;
using ClassicUO.IO;

namespace ClassicUO.Network;

public enum NavalAmmoVisual : byte
{
    Cannonball = 0,
    Grapeshot = 1,
    FireChainshot = 2,
    ShoreHeavyShell = 3
}

public enum NavalImpactVisual : byte
{
    WaterSplash = 0,
    WoodHullHit = 1,
    StoneCastleHit = 2,
    ShipSink = 3
}

internal static class NavalEffectPacket
{
    internal const ushort Version = 1;
    private const byte KindCannonVolley = 1;
    private const byte KindImpactBurst = 2;
    private const byte KindShipDamageState = 3;
    private const byte KindRangeOverlay = 4;
    private const byte KindHelmState = 5;
    private const byte KindShipSink = 6;
    private const byte KindSiegeChart = 7;

    internal static void Receive(ref StackDataReader reader, int version)
    {
        if (version != Version || reader.Remaining < 1)
            return;

        byte kind = reader.ReadUInt8();
        var scene = GameScene.Instance;
        if (scene == null)
            return;

        switch (kind)
        {
            case KindCannonVolley:
            {
                if (reader.Remaining < 16)
                    return;
                var ammo = (NavalAmmoVisual)reader.ReadUInt8();
                var impact = (NavalImpactVisual)reader.ReadUInt8();
                ushort flightMs = reader.ReadUInt16BE();
                ushort peakHeightPx = reader.ReadUInt16BE();
                ushort srcX = reader.ReadUInt16BE();
                ushort srcY = reader.ReadUInt16BE();
                sbyte srcZ = reader.ReadInt8();
                ushort dstX = reader.ReadUInt16BE();
                ushort dstY = reader.ReadUInt16BE();
                sbyte dstZ = reader.ReadInt8();

                scene.SpawnNavalCannonShot(
                    ammo,
                    impact,
                    flightMs,
                    peakHeightPx,
                    srcX,
                    srcY,
                    srcZ,
                    dstX,
                    dstY,
                    dstZ
                );
                break;
            }
            case KindImpactBurst:
            {
                if (reader.Remaining < 7)
                    return;
                var impact = (NavalImpactVisual)reader.ReadUInt8();
                byte intensity = reader.ReadUInt8();
                ushort x = reader.ReadUInt16BE();
                ushort y = reader.ReadUInt16BE();
                sbyte z = reader.ReadInt8();
                scene.SpawnNavalImpact(impact, x, y, z, intensity / 100f);
                break;
            }
            case KindShipDamageState:
            {
                if (reader.Remaining < 5)
                    return;
                uint boatSerial = reader.ReadUInt32BE();
                byte damageStage = reader.ReadUInt8();
                scene.SetNavalShipDamageStage(boatSerial, damageStage);
                break;
            }
            case KindRangeOverlay:
            {
                if (reader.Remaining < 16)
                    return;
                byte flags = reader.ReadUInt8();
                uint boatSerial = reader.ReadUInt32BE();
                ushort originX = reader.ReadUInt16BE();
                ushort originY = reader.ReadUInt16BE();
                sbyte originZ = reader.ReadInt8();
                byte minRange = reader.ReadUInt8();
                byte maxRange = reader.ReadUInt8();
                byte autoRange = reader.ReadUInt8();
                byte facing = reader.ReadUInt8();
                byte autoScatterTenths = reader.ReadUInt8();
                byte manualScatterTenths = reader.ReadUInt8();

                bool active = (flags & 1) != 0;
                bool manualMode = (flags & 2) != 0;
                scene.SetNavalRangeOverlay(
                    active,
                    manualMode,
                    boatSerial,
                    originX,
                    originY,
                    originZ,
                    minRange,
                    maxRange,
                    autoRange,
                    facing,
                    autoScatterTenths * 0.1f,
                    manualScatterTenths * 0.1f
                );
                break;
            }
            case KindHelmState:
            {
                if (reader.Remaining < 34)
                    return;

                byte flags = reader.ReadUInt8();
                uint boatSerial = reader.ReadUInt32BE();
                byte qualityTier = reader.ReadUInt8();
                byte heading8 = reader.ReadUInt8();
                byte throttle = reader.ReadUInt8();
                byte selectedAmmo = reader.ReadUInt8();
                byte autoRange = reader.ReadUInt8();
                byte minRange = reader.ReadUInt8();
                byte maxRange = reader.ReadUInt8();
                ushort hull = reader.ReadUInt16BE();
                ushort maxHull = reader.ReadUInt16BE();
                ushort ammoIron = reader.ReadUInt16BE();
                ushort ammoGrape = reader.ReadUInt16BE();
                ushort ammoFire = reader.ReadUInt16BE();
                ushort portCdMs = reader.ReadUInt16BE();
                ushort portTotalCdMs = reader.ReadUInt16BE();
                ushort starCdMs = reader.ReadUInt16BE();
                ushort starTotalCdMs = reader.ReadUInt16BE();
                byte autoScatterTenths = reader.ReadUInt8();
                byte manualScatterTenths = reader.ReadUInt8();
                byte windDir = reader.ReadUInt8();
                byte windStrengthPct = reader.ReadUInt8();

                scene.SetNavalHelmState(
                    active: (flags & 0x01) != 0,
                    anchored: (flags & 0x02) != 0,
                    hasCannons: (flags & 0x04) != 0,
                    showRangeOverlay: (flags & 0x08) != 0,
                    portPerfectReady: (flags & 0x10) != 0,
                    starboardPerfectReady: (flags & 0x20) != 0,
                    boatSerial: boatSerial,
                    qualityTier: qualityTier,
                    heading8: heading8,
                    throttle: throttle,
                    selectedAmmo: selectedAmmo,
                    autoRange: autoRange,
                    minRange: minRange,
                    maxRange: maxRange,
                    hull: hull,
                    maxHull: maxHull,
                    ammoIron: ammoIron,
                    ammoGrape: ammoGrape,
                    ammoFire: ammoFire,
                    portCdMs: portCdMs,
                    portTotalCdMs: portTotalCdMs,
                    starCdMs: starCdMs,
                    starTotalCdMs: starTotalCdMs,
                    autoScatter: autoScatterTenths * 0.1f,
                    manualScatter: manualScatterTenths * 0.1f,
                    windDir: windDir,
                    windStrength: windStrengthPct * 0.01f
                );
                break;
            }
            case KindSiegeChart:
                Game.SiegeState.Receive(ref reader);
                break;
            case KindShipSink:
            {
                if (reader.Remaining < 18)
                    return;

                // The server sends a ShipSink impact separately. Only a 3D hull
                // renderer needs this additional pose packet.
                break;
            }
        }
    }
}
