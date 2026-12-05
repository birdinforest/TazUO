# Enhanced Packet Support
TazUO has begun implementing enhanced packet support for servers to utilize.

This is not quite ready yet, more details to come.

## Details
- Supports up to `65534` packets.
- Servers can enable specific packets
- Players can disable enhanced packets if desired.

## Packet ID
- Currently using `0xCE` for the enhanced packet id. (This is needed to incorporate with the current packet system)

# Packets
## Packet Headers
- This is sent at the beginning of every packet.
### Outgoing -> Server
```cs
byte   ENHANCEDPACKETID //Used to incorporate with current packet system, this is the same on all enhanced packets.
ushort LENGTH //Length of the packet sent
ushort PACKETID //Enhanced packet id, ranging from 1-65535
```
### Incoming -> Client
```cs
ushort ID       // 1
ushort VERSION  // 0
```

## EnhancedPacketEnabler : 1
### Client -> Server
```cs
HEADER
```

### Server -> Client
```cs
HEADER
ushort COUNT  // Enhanced Packets Support Count
for x int count
    ushort ID //Enhanced packet id to enable
```

## TazUO Identifier : 2
### Client -> Server
```cs
HEADER
string TazUO Version // ASCII string
```

## Disable Features : 3
### Server -> Client
```cs
HEADER
ushort COUNT  // Number of features to disable
for x int count
    ushort ID // EnhancedPacketDisabledFeaturesEnum feature id to disable
```

Servers can use this packet to disable specific client features. Disabled
features are stored in `World.DisabledFeatures` and are cleared when the
world is cleared (e.g. on disconnect or world change).

### Feature IDs (`EnhancedPacketDisabledFeaturesEnum`)
| ID | Feature | Description |
|----|---------|-------------|
| 0 | TreeToStumps | Disables rendering trees as stumps. Overrides the `TreeToStumps` profile option. |

IDs are the underlying `ushort` values of the enum members. A feature must
be defined in the enum in the client before it can be disabled. Packets
referencing an unknown feature id are ignored.

## Memento Dragon Flight (ID 4, version 1)

TazUO sends the subscription after entering the world when started with
`--memento-flight`. The Memento server sends snapshots to subscribed sessions.
All multibyte fields are big-endian.

Client requests follow the outgoing header with `ushort version` and `byte action`.
Action 0 subscribes. Actions 1–6 are takeoff, ascend, descend, land, fly to, and steer.
Actions 1–6 include the dragon's `uint serial`. Action 5 adds `ushort x` and `ushort y`.
Action 6 adds a direction byte (0–7, or 255 to stop). The client renews the
direction while the button is held. Steering stops if the server receives no
renewal for 550 ms.

Server snapshots follow the incoming header with `byte map ID`,
`uint sequence`, and `byte count` (up to 64). Each record contains:

- `uint dragon serial`, `uint rider serial` (zero while unmounted), `uint mount item serial`
- `ushort x`, `ushort y`, `sbyte z`, `byte direction`
- `byte phase` (ground, takeoff, hover, flight, ascend, descend, land, starting at 0)
- `ushort phase age in milliseconds`

A snapshot replaces the previous visible set for that map. A client expires the
set if updates stop and discards it when changing maps or leaving the session.

### Version 2 snapshots and gestures

A client can subscribe to version 1 and then offer version 2. A server that
understands version 2 sends the upgraded snapshots to that session and keeps
version 1 snapshots for sessions that requested version 1 only. Direction
and existing movement commands keep their version 1 layout.

Version 2 appends `byte gesture` and `ushort gesture age in milliseconds` to each
record. Gesture 0 means no gesture. Values 1–5 mean roar, look around, stretch,
wing shake and fire pose. After negotiating version 2, action 7 follows the
usual request header and dragon serial with one gesture byte. Ground gestures
run while stopped. Hover supports the fire pose. A change of movement phase
cancels the gesture.

## Frost and Ember map readiness (ID 6)

After login the client reports each map for which it applied all requested
Frost and Ember land and statics patches, provided the Frost and Ember
tiledata patch also loaded. Each report contains one big-endian ushort
after the outgoing header. Value 1 reports Sosaria (map 1), and value 2
reports Serpent Island (map 3). The reports are independent.
