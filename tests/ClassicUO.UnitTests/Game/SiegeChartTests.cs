// SPDX-License-Identifier: BSD-2-Clause

using System;
using System.Buffers.Binary;
using ClassicUO.Game;
using ClassicUO.IO;
using Xunit;

namespace ClassicUO.UnitTests.Game;

public class SiegeChartTests
{
    private static byte[] Snapshot(byte wave, byte count)
    {
        // Wire payload following enhanced NavalEffect v1 kind 7.
        var data = new byte[68 + count * 14];
        BinaryPrimitives.WriteInt32BigEndian(data, 42);
        data[4] = wave;
        BinaryPrimitives.WriteInt32BigEndian(data.AsSpan(5), 12345);
        BinaryPrimitives.WriteUInt16BigEndian(data.AsSpan(9), 750);
        BinaryPrimitives.WriteUInt16BigEndian(data.AsSpan(11), 1000);
        data.AsSpan(13, 54).Fill(44);
        data[67] = count;
        for (byte i = 0; i < count; ++i)
        {
            Span<byte> ship = data.AsSpan(68 + i * 14, 14);
            BinaryPrimitives.WriteUInt32BigEndian(ship, 0x40000001u + i);
            ship[4] = (byte)(0x80 + i);
            BinaryPrimitives.WriteUInt16BigEndian(ship[5..], 3116);
            BinaryPrimitives.WriteUInt16BigEndian(ship[7..], 929);
            ship[9] = 6;
            BinaryPrimitives.WriteUInt16BigEndian(ship[10..], 1150);
            BinaryPrimitives.WriteUInt16BigEndian(ship[12..], 1450);
        }
        return data;
    }

    [Theory]
    [InlineData(0, 0)]
    [InlineData(1, 2)]
    [InlineData(2, 3)]
    [InlineData(3, 3)]
    [InlineData(3, 1)]
    public void MidWaveSnapshotDoesNotRequirePreviousFrame(byte wave, byte count)
    {
        var data = Snapshot(wave, count);
        var reader = new StackDataReader(data);
        var ships = new SiegeState.Ship[3];
        var coast = new byte[54];
        Assert.True(SiegeState.TryDecode(ref reader, coast, ships, out var state));
        Assert.Equal(new SiegeState.Snapshot(42, wave, 12.345, 0.75f, count), state);
        Assert.Equal(44, coast[53]);
        if (count > 0)
        {
            Assert.Equal(3116f, ships[0].Position.X);
            Assert.Equal(1150, ships[0].Hull);
            Assert.Equal(1450, ships[0].MaxHull);
            Assert.Equal(6, ships[0].Heading);
            Assert.Equal(count - 1, ships[count - 1].Role);
        }
        for (int i = 0; i < data.Length; i++)
        {
            var partial = new StackDataReader(data.AsSpan(0, i));
            Assert.False(SiegeState.TryDecode(ref partial, coast, ships, out _));
        }
    }

    [Fact]
    public void SettlementCarriesGenerationWithoutShips()
    {
        var reader = new StackDataReader(new byte[] { 0, 0, 0, 43, 255 });
        Assert.True(SiegeState.TryDecode(ref reader, new byte[54], new SiegeState.Ship[3], out var info));
        Assert.Equal(new SiegeState.Snapshot(43, 255, 0, 0, 0), info);
    }

    [Theory]
    [InlineData(4, 4)]
    [InlineData(13, 72)]
    [InlineData(67, 4)]
    [InlineData(72, 0)]
    [InlineData(77, 8)]
    [InlineData(85, 1)]
    public void RejectsCorruptFleet(int index, byte value)
    {
        var data = Snapshot(3, 3);
        data[index] = value;
        var reader = new StackDataReader(data);
        Assert.False(SiegeState.TryDecode(ref reader, new byte[54], new SiegeState.Ship[3], out _));
    }
}
