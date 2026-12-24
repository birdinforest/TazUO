// SPDX-License-Identifier: BSD-2-Clause

using System.Text;
using ClassicUO.Game.Scenes;
using ClassicUO.IO;

namespace ClassicUO.Network;

internal static class RiftExpeditionPacket
{
    internal const ushort Version = 1;

    private const byte KindExpeditionState = 1;
    private const byte KindBossHud = 2;
    private const byte KindEntityTraits = 3;
    private const byte KindWorldTelegraph = 4;
    private const byte KindWorldTether = 5;
    private const byte KindFogGateState = 6;
    private const byte KindLootBeam = 7;
    private const byte KindAutomapPoi = 8;

    internal const byte ClientActionCheer = 1;
    internal const byte ClientActionRequestJoin = 2;
    internal const byte ClientActionWarpFreeSlice = 3;

    private static string ReadLengthPrefixedUtf8(ref StackDataReader reader)
    {
        if (reader.Remaining < 2)
            return string.Empty;

        ushort len = reader.ReadUInt16BE();
        if (len == 0 || reader.Remaining < len)
            return string.Empty;

        byte[] bytes = new byte[len];
        for (int i = 0; i < len; i++)
            bytes[i] = reader.ReadUInt8();

        return Encoding.UTF8.GetString(bytes);
    }

    internal static void Receive(ref StackDataReader reader, int version)
    {
        if (version != Version || reader.Remaining < 1)
            return;

        byte kind = reader.ReadUInt8();
        GameScene scene = GameScene.Instance;
        if (scene == null)
            return;

        switch (kind)
        {
            case KindExpeditionState:
            {
                if (reader.Remaining < 17)
                    return;
                bool active = reader.ReadUInt8() != 0;
                byte depth = reader.ReadUInt8();
                byte maxDepth = reader.ReadUInt8();
                ushort mutations = reader.ReadUInt16BE();
                byte objDone = reader.ReadUInt8();
                byte objTotal = reader.ReadUInt8();
                ushort wagerBonusPct = reader.ReadUInt16BE();
                ushort minX = reader.ReadUInt16BE();
                ushort minY = reader.ReadUInt16BE();
                ushort maxX = reader.ReadUInt16BE();
                ushort maxY = reader.ReadUInt16BE();
                string sliceName = ReadLengthPrefixedUtf8(ref reader);
                string objectiveText = ReadLengthPrefixedUtf8(ref reader);

                scene.UpdateRiftExpeditionState(
                    active, depth, maxDepth, mutations, objDone, objTotal, wagerBonusPct,
                    minX, minY, maxX, maxY, sliceName, objectiveText
                );
                break;
            }
            case KindBossHud:
            {
                if (reader.Remaining < 17)
                    return;
                bool active = reader.ReadUInt8() != 0;
                uint bossSerial = reader.ReadUInt32BE();
                byte hpPct = reader.ReadUInt8();
                ushort traits = reader.ReadUInt16BE();
                ushort allWeak = reader.ReadUInt16BE();
                ushort unlockedWeak = reader.ReadUInt16BE();
                ushort castRemainMs = reader.ReadUInt16BE();
                ushort castTotalMs = reader.ReadUInt16BE();
                bool interruptible = reader.ReadUInt8() != 0;
                string bossName = ReadLengthPrefixedUtf8(ref reader);
                string castName = ReadLengthPrefixedUtf8(ref reader);

                scene.UpdateRiftBossHud(
                    active, bossSerial, hpPct, traits, allWeak, unlockedWeak,
                    castRemainMs, castTotalMs, interruptible, bossName, castName
                );
                break;
            }
            case KindEntityTraits:
            {
                if (reader.Remaining < 12)
                    return;
                uint serial = reader.ReadUInt32BE();
                byte rank = reader.ReadUInt8();
                ushort traits = reader.ReadUInt16BE();
                uint ownerSerial = reader.ReadUInt32BE();
                bool lockedToOther = reader.ReadUInt8() != 0;
                string title = ReadLengthPrefixedUtf8(ref reader);

                scene.UpdateRiftEntityTraits(serial, rank, traits, ownerSerial, lockedToOther, title);
                break;
            }
            case KindWorldTelegraph:
            {
                if (reader.Remaining < 9)
                    return;
                byte effType = reader.ReadUInt8();
                ushort x = reader.ReadUInt16BE();
                ushort y = reader.ReadUInt16BE();
                sbyte z = reader.ReadInt8();
                byte radiusTiles = reader.ReadUInt8();
                ushort durationMs = reader.ReadUInt16BE();
                string label = ReadLengthPrefixedUtf8(ref reader);

                scene.SpawnRiftWorldTelegraph(effType, x, y, z, radiusTiles, durationMs, label);
                break;
            }
            case KindWorldTether:
            {
                if (reader.Remaining < 13)
                    return;
                byte tetherType = reader.ReadUInt8();
                ushort srcX = reader.ReadUInt16BE();
                ushort srcY = reader.ReadUInt16BE();
                sbyte srcZ = reader.ReadInt8();
                ushort dstX = reader.ReadUInt16BE();
                ushort dstY = reader.ReadUInt16BE();
                sbyte dstZ = reader.ReadInt8();
                ushort durationMs = reader.ReadUInt16BE();
                string hint = ReadLengthPrefixedUtf8(ref reader);

                scene.SpawnRiftWorldTether(tetherType, srcX, srcY, srcZ, dstX, dstY, dstZ, durationMs, hint);
                break;
            }
            case KindFogGateState:
            {
                if (reader.Remaining < 17)
                    return;
                bool active = reader.ReadUInt8() != 0;
                uint gateSerial = reader.ReadUInt32BE();
                ushort x1 = reader.ReadUInt16BE();
                ushort y1 = reader.ReadUInt16BE();
                ushort x2 = reader.ReadUInt16BE();
                ushort y2 = reader.ReadUInt16BE();
                sbyte z = reader.ReadInt8();
                bool locked = reader.ReadUInt8() != 0;
                bool canRequestJoin = reader.ReadUInt8() != 0;
                byte bossHpPct = reader.ReadUInt8();
                string ownerName = ReadLengthPrefixedUtf8(ref reader);

                scene.UpdateRiftFogGateState(
                    active, gateSerial, x1, y1, x2, y2, z, locked, canRequestJoin, bossHpPct, ownerName
                );
                break;
            }
            case KindLootBeam:
            {
                if (reader.Remaining < 11)
                    return;
                bool active = reader.ReadUInt8() != 0;
                uint itemSerial = reader.ReadUInt32BE();
                byte rarity = reader.ReadUInt8();
                ushort x = reader.ReadUInt16BE();
                ushort y = reader.ReadUInt16BE();
                sbyte z = reader.ReadInt8();
                string label = ReadLengthPrefixedUtf8(ref reader);

                scene.UpdateRiftLootBeam(active, itemSerial, rarity, x, y, z, label);
                break;
            }
            case KindAutomapPoi:
            {
                if (reader.Remaining < 9)
                    return;
                bool clearAll = reader.ReadUInt8() != 0;
                ushort poiId = reader.ReadUInt16BE();
                byte poiType = reader.ReadUInt8();
                ushort x = reader.ReadUInt16BE();
                ushort y = reader.ReadUInt16BE();
                bool active = reader.ReadUInt8() != 0;

                scene.UpdateRiftAutomapPoi(clearAll, poiId, poiType, x, y, active);
                break;
            }
        }
    }
}
