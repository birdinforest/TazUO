// SPDX-License-Identifier: BSD-2-Clause

using System;
using ClassicUO.Game.Managers;
using ClassicUO.Game.UI.Gumps;
using ClassicUO.IO;
using Microsoft.Xna.Framework;

namespace ClassicUO.Game;

internal static class SiegeState
{
    internal readonly record struct Ship(uint Serial, byte Role, Vector2 Position, byte Heading, int Hull, int MaxHull);

    private const int MaxShips = 3;
    private const byte Ended = 255;
    private const int CoastRows = 54;
    private static SiegeChartGump _chart;
    private static uint _received;
    private static double _elapsed;
    private static bool _live, _ended;
    private static readonly Ship[] Ships = new Ship[MaxShips];
    private static readonly Vector2[] Origins = new Vector2[MaxShips];
    private static uint Age => unchecked(Time.Ticks - _received);
    private static float Blend => Math.Min(Age / 950f, 1);
    internal static readonly byte[] Coast = new byte[CoastRows];
    internal static int ShipCount { get; private set; }
    internal static int Wave { get; private set; }
    internal static int Generation { get; private set; }
    internal static float Integrity { get; private set; }
    internal static double ElapsedSeconds => _elapsed + Age * 0.001;
    internal static bool InArea => World.Instance is
        { InGame: true, MapIndex: 1, Player: { X: >= 2900 and < 3160, Y: >= 860 and < 1050 } };
    internal static bool Active => _live && Age < 4000 && InArea;
    internal static bool Settled => _ended && Age < 60000 && InArea;

    internal static Ship GetShip(int i) =>
        Ships[i] with { Position = Vector2.Lerp(Origins[i], Ships[i].Position, Blend) };

    internal readonly record struct Snapshot(int Generation, byte Wave, double Seconds, float Integrity, int Count);

    // Parse into temporary buffers so a truncated packet cannot refresh stale information.
    internal static bool TryDecode(ref StackDataReader reader, scoped Span<byte> coast, scoped Span<Ship> incoming,
        out Snapshot info)
    {
        info = default;
        if (reader.Remaining < 5)
            return false;
        int generation = (int)reader.ReadUInt32BE();
        byte wave = reader.ReadUInt8();
        if (wave == Ended)
        {
            info = new Snapshot(generation, wave, 0, 0, 0);
            return reader.Remaining == 0;
        }
        if (wave > 3 || reader.Remaining < 9 + CoastRows || coast.Length != CoastRows)
            return false;
        double elapsed = reader.ReadUInt32BE() * 0.001;
        int integrity = reader.ReadUInt16BE();
        int maxIntegrity = reader.ReadUInt16BE();
        for (int i = 0; i < coast.Length; i++)
        {
            coast[i] = reader.ReadUInt8();
            if (coast[i] > 71)
                return false;
        }
        int count = reader.ReadUInt8();
        if (maxIntegrity == 0 || integrity > maxIntegrity || count > MaxShips ||
            count > incoming.Length || reader.Remaining != 14 * count)
            return false;
        for (int i = 0; i < count; i++)
        {
            uint serial = reader.ReadUInt32BE();
            byte role = reader.ReadUInt8();
            var position = new Vector2(reader.ReadUInt16BE(), reader.ReadUInt16BE());
            byte heading = reader.ReadUInt8();
            int hull = reader.ReadUInt16BE();
            int maxHull = reader.ReadUInt16BE();
            if (role is < 0x80 or > 0x82 || heading > 7 || maxHull == 0 || hull > maxHull)
                return false;
            for (int j = 0; j < i; j++)
                if (incoming[j].Serial == serial)
                    return false;
            incoming[i] = new Ship(serial, (byte)(role & 127), position, heading, hull, maxHull);
        }
        info = new Snapshot(generation, wave, elapsed, (float)integrity / maxIntegrity, count);
        return true;
    }

    internal static void Receive(ref StackDataReader reader)
    {
        Span<byte> coast = stackalloc byte[CoastRows];
        Span<Ship> incoming = stackalloc Ship[MaxShips];
        if (!InArea || !TryDecode(ref reader, coast, incoming, out Snapshot info))
            return;
        if (info.Wave == Ended)
        {
            if (info.Generation == Generation && _live)
            {
                Reset();
                _ended = true;
            }
            return;
        }
        bool interpolate = Active && info.Generation == Generation && info.Wave == Wave;
        Span<Vector2> from = stackalloc Vector2[MaxShips];
        for (int i = 0; i < info.Count; i++)
        {
            from[i] = incoming[i].Position;
            for (int j = 0; interpolate && j < ShipCount; j++)
                if (Ships[j].Serial == incoming[i].Serial)
                    from[i] = GetShip(j).Position;
        }

        incoming[..info.Count].CopyTo(Ships);
        from[..info.Count].CopyTo(Origins);
        coast.CopyTo(Coast);
        ShipCount = info.Count;
        Generation = info.Generation;
        Wave = info.Wave;
        Integrity = info.Integrity;
        _received = Time.Ticks;
        _elapsed = info.Seconds;
        _live = true;
        _ended = false;
        if (_chart is not { IsDisposed: false })
        {
            _chart = new SiegeChartGump(World.Instance);
            UIManager.Add(_chart);
        }
    }

    internal static void Reset()
    {
        _live = _ended = false;
        _elapsed = 0;
        _received = Time.Ticks;
        ShipCount = 0;
        _chart?.Dispose();
        _chart = null;
    }
}
