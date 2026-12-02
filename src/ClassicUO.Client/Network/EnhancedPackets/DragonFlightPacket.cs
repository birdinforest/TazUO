// SPDX-License-Identifier: BSD-2-Clause

using ClassicUO.Game.Scenes;
using ClassicUO.Game.WorldModels;
using ClassicUO.IO;

namespace ClassicUO.Network;

internal static class DragonFlightPacket
{
    internal const ushort LegacyVersion = 1;
    internal const ushort ActionVersion = 2;

    internal static void Receive(ref StackDataReader reader, int version)
    {
        if (Bootstrap.EnableMementoFlight && version is LegacyVersion or ActionVersion)
            GameScene.Instance?.ReceiveDragonFlightSnapshot(ref reader, version);
    }

    internal static void Send(DragonFlightCommand command, uint dragon = 0, int x = 0, int y = 0)
    {
        if (!Bootstrap.EnableMementoFlight || !EnhancedPacketHandler.Enabled)
            return;

        SendPacket(command, dragon, x, y, LegacyVersion);
        if (command == DragonFlightCommand.Subscribe)
            SendPacket(command, dragon, x, y, ActionVersion);
    }

    private static void SendPacket(DragonFlightCommand command, uint dragon, int x, int y, ushort version)
    {
        var writer = Extensions.GetWriter(EnhancedPacketType.DragonFlight);
        try
        {
            writer.WriteUInt16BE(version);
            writer.WriteUInt8((byte)command);
            if (command != DragonFlightCommand.Subscribe)
                writer.WriteUInt32BE(dragon);
            if (command == DragonFlightCommand.FlyTo)
            {
                writer.WriteUInt16BE((ushort)x);
                writer.WriteUInt16BE((ushort)y);
            }
            else if (command is DragonFlightCommand.Steer or DragonFlightCommand.Perform)
            {
                writer.WriteUInt8((byte)x);
            }
            writer.FinalLength();
            AsyncNetClient.Socket.Send(writer.BufferWritten, true);
        }
        finally { writer.Dispose(); }
    }
}
