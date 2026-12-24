using System.Collections.Generic;
using ClassicUO.Assets;
using ClassicUO.IO;
using ClassicUO.Utility.Logging;

namespace ClassicUO.Network;

internal static class EnhancedOutgoingPackets
{
    public static HashSet<EnhancedPacketType> EnabledPackets = new();

    //Example server side packet handler:
    // private static void TazUOEnhancedPacket(NetState state, SpanReader reader)
    // {
    //     //Register packet elsewhere
    //     //IncomingPackets.Register(new PacketHandler(0xCE, &TazUOEnhancedPacket));
    //
    //     uint ID = reader.ReadUInt16();
    //
    //     Console.WriteLine($"------Got TUO Packet with ID: {ID}");
    //
    //
    //     switch (ID)
    //     {
    //         case 2:
    //             string v = reader.ReadAscii();
    //             Console.WriteLine($"-------TazUO Connected! V{v}");
    //             //state.IsTazUO = true; <-- Can use elsewhere to use different code if it's a TUO client
    //             break;
    //
    //         default:
    //             Console.WriteLine($"Got an unknown packet from TazUO: {ID}(0x{ID:X2})");
    //             break;
    //     }
    // }

    public static void Send_TazUO(this AsyncNetClient socket)
    {
        //Send [0xCE] [2] [VERSION STRING ASCII]
        EnhancedPacketType id = EnhancedPacketType.TazUO_Identifier;

        StackDataWriter f = Extensions.GetWriter(id);
        ref StackDataWriter writer = ref f;

        writer.WriteASCII(CUOEnviroment.Version);

        writer.FinalLength();

        socket.Send(writer.BufferWritten, true);
        writer.Dispose();
    }

    public static void SendFrostAndEmberMapReady(this AsyncNetClient socket, UOFileManager files)
    {
        if (!EnhancedPacketHandler.Enabled || !files.HasAppliedFrostAndEmberTileData)
        {
            return;
        }

        foreach (int map in new[] { 1, 3 })
        {
            if (files.Maps.HasAppliedFrostAndEmberMapPatch(map) &&
                FrostAndEmberRelease.Matches(map, name => files.GetUOFilePath(name)))
                SendFrostAndEmberMapCapability(socket, map, FrostAndEmberRelease.Capability(map));
        }
    }

    private static void SendFrostAndEmberMapCapability(AsyncNetClient socket, int map, ushort capability)
    {
        var writer = Extensions.GetWriter(EnhancedPacketType.FrostAndEmberMapReady);
        try
        {
            writer.WriteUInt16BE(capability);
            writer.FinalLength();
            socket.Send(writer.BufferWritten, true);
            Log.Info($"Reported Frost and Ember map readiness for map {map}.");
        }
        finally
        {
            writer.Dispose();
        }
    }

    public static void SendRiftExpeditionAction(this AsyncNetClient socket, byte action, uint gateSerial)
    {
        if (!EnhancedPacketHandler.Enabled)
            return;

        StackDataWriter writer = Extensions.GetWriter(EnhancedPacketType.RiftExpedition);
        try
        {
            writer.WriteUInt16BE(RiftExpeditionPacket.Version);
            writer.WriteUInt8(action);
            writer.WriteUInt32BE(gateSerial);
            writer.FinalLength();
            socket.Send(writer.BufferWritten, true);
        }
        finally
        {
            writer.Dispose();
        }
    }

    public static void SendEnhancedPacket(this AsyncNetClient socket)
    {
        EnhancedPacketType id = EnhancedPacketType.EnableEnhancedPacket;

        if (!EnabledPackets.Contains(id))
            return;

        StackDataWriter f = Extensions.GetWriter(id);
        ref StackDataWriter writer = ref f;
        writer.FinalLength();
        socket.Send(writer.BufferWritten, true);
        writer.Dispose();
    }
}
