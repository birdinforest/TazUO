// SPDX-License-Identifier: BSD-2-Clause

using System;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using ClassicUO.Game;
using Xunit;

namespace ClassicUO.UnitTests.Game;

public sealed class HdMaterialCacheTests : IDisposable
{
    private readonly string _root = Directory.CreateTempSubdirectory().FullName;
    private static readonly string Key = new('A', 64);

    public void Dispose() => Directory.Delete(_root, recursive: true);

    [Theory]
    [InlineData(false, false)]
    [InlineData(false, true)]
    [InlineData(true, false)]
    [InlineData(true, true)]
    public void FreshInstanceRestoresExactPaddedAtlasPixels(bool far, bool maps)
    {
        const int pixels = (8 + 2) * (12 + 2);
        uint[] colors = Enumerable.Range(0, pixels * (far ? 2 : 1))
            .Select(i => unchecked((uint)i * 0x71C4971Bu)).ToArray();
        uint[] surface = maps ? Enumerable.Repeat(0x00FFFF04u, pixels).ToArray() : null;
        new HdMaterialCache(_root).Store(Key, 8, 12, colors, surface, far);
        var reader = new HdMaterialCache(_root);
        Assert.True(reader.TryRead(Key, 8, 12, out var actual, out var data, out var hadFar));
        Assert.Equal(colors, actual);
        Assert.Equal(surface, data);
        Assert.Equal(far, hadFar);
        Assert.False(reader.TryRead(Key, 12, 8, out _, out _, out _));
    }

    [Fact]
    public void KeyTracksRecipeChannelsAndFileContentEvenAtEqualTimestamp()
    {
        var cache = new HdMaterialCache(_root);
        string path = Path.Combine(_root, "test.png");
        Assert.Null(cache.Key(_root, "v1", "test.png"));
        Assert.Null(cache.Key(_root, "v1", "../test.png"));
        File.WriteAllBytes(path, [1, 2]);
        DateTime time = File.GetLastWriteTimeUtc(path);
        string key = cache.Key(_root, "v1", "test.png", null);
        Assert.NotNull(key);
        Assert.NotEqual(key, cache.Key(_root, "v2", "test.png", null));
        Assert.NotEqual(key, cache.Key(_root, "v1", null, "test.png"));
        File.WriteAllBytes(path, [2, 1]);
        File.SetLastWriteTimeUtc(path, time);
        Assert.NotEqual(key, cache.Key(_root, "v1", "test.png", null));
    }

    [Fact]
    public void CorruptEntriesAreMissesAndCanBeReplaced()
    {
        var cache = new HdMaterialCache(_root);
        var pixels = new uint[36];
        cache.Store(Key, 4, 4, pixels, pixels, false);
        string path = Directory.GetFiles(_root, "*.hd", SearchOption.AllDirectories).Single();
        var data = File.ReadAllBytes(path);
        data[1] ^= 1;
        File.WriteAllBytes(path, data);
        Assert.False(cache.TryRead(Key, 4, 4, out var colors, out var maps, out _));
        Assert.Null(colors);
        Assert.Null(maps);
        File.WriteAllBytes(path, data[..5]);
        Assert.False(cache.TryRead(Key, 4, 4, out _, out _, out _));
        cache.Store(Key, 4, 4, pixels, pixels, false);
        Assert.True(cache.TryRead(Key, 4, 4, out _, out _, out _));
    }

    [Fact]
    public void ConcurrentWritersPublishOneCompletePair()
    {
        Parallel.For(0, 8, i =>
        {
            var pixels = Enumerable.Repeat((uint)i, 36).ToArray();
            new HdMaterialCache(_root).Store(Key, 4, 4, pixels, pixels, false);
        });
        Assert.True(new HdMaterialCache(_root).TryRead(Key, 4, 4, out var colors, out var maps, out _));
        Assert.Equal(colors, maps);
        Assert.All(colors, color => Assert.Equal(colors[0], color));
    }

    [Fact]
    public void EvictionHonorsShardBudgetAndPreservesUnrelatedFiles()
    {
        var cache = new HdMaterialCache(_root, shardBytes: 200);
        var pixels = new uint[36];
        cache.Store(Key, 4, 4, pixels, null, false);
        string unrelated = Path.Combine(_root, "A", "notes.hd");
        File.WriteAllText(unrelated, "keep");
        string second = Key[..63] + "B";
        cache.Store(second, 4, 4, pixels, null, false);
        Assert.False(cache.TryRead(Key, 4, 4, out _, out _, out _));
        Assert.True(cache.TryRead(second, 4, 4, out _, out _, out _));
        Assert.Equal("keep", File.ReadAllText(unrelated));
    }
}
