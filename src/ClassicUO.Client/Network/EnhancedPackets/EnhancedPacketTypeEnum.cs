namespace ClassicUO.Network;

public enum EnhancedPacketType : ushort
{
    None,
    EnableEnhancedPacket,
    TazUO_Identifier,
    DisableFeatures,
    DragonFlight,
    FrostAndEmberMapReady = 6,
    NavalEffect = 8,
    RiftExpedition = 9
}
