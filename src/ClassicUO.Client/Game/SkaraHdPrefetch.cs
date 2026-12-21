// SPDX-License-Identifier: BSD-2-Clause

using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Text.Json;
using System.Threading.Tasks;
using ClassicUO.Game.GameObjects;
using ClassicUO.Renderer;
using ClassicUO.Utility;
using ClassicUO.Utility.Logging;
using Microsoft.Xna.Framework;

namespace ClassicUO.Game;

internal sealed partial class SkaraHdMaterials
{
    private readonly record struct SpriteKey(string Material, int Graphic, bool Slope, int X, int Y,
        int Pixels, int Variant, bool Tinted, bool Half = false)
    {
        internal int Density => Half ? Scale / 2 : Scale;
    }

    private sealed record Prepared(int Width, int Height, uint[] Albedo, uint[] Surface, bool Far)
    {
        internal Rectangle Ink;
        internal int Bytes => (Albedo.Length + (Surface?.Length ?? 0)) * sizeof(uint);
    }

    private sealed class Request(Tile tile, SpriteKey key, int priority)
    {
        internal readonly Tile Tile = tile;
        internal readonly SpriteKey Key = key;
        internal int Priority = priority;
        internal int Reserved => (Tile.Width * Key.Density + 2) * (Tile.Height * Key.Density + 2) * 12;
        internal TaskCompletionSource<Prepared> Ready;
        internal double Duration;
        internal int GraceFrames;
        internal volatile bool Cancelled;
    }

    private static readonly bool PrefetchEnabled = Environment.GetEnvironmentVariable("TAZUO_HD_PREFETCH") != "0";
    private static readonly bool IncrementalPrefetch = Environment.GetEnvironmentVariable("TAZUO_INCREMENTAL_PREFETCH") != "0";
    private object _prefetchGeneration;
    private readonly Dictionary<SpriteKey, Request> _requests = new();
    private readonly List<Request> _ordered = new();
    private readonly HdMaterialCache _disk = new();
    private SkaraHdMaterials[] _workers;
    private Task[] _jobs;
    private Point _lastPlayer;
    private Vector2 _lastView;
    private long _lastMove;
    private int _rescan;
    private Request _activeRequest;
    private double _prepareMs = 12;
    private bool _readFailed;
    private long _frameStart;

    // Only immutable manifest data is shared. Each CPU worker owns its swatches,
    // PNG cache and tint snapshot. It never reads the map, atlas or graphics device.
    private SkaraHdMaterials CreateWorker()
    {
        var worker = new SkaraHdMaterials
        {
            _directory = _directory, _groundVariant = _groundVariant, _liveTint = _liveTint,
            _tintMaterial = _tintMaterial, _roadRelief = _roadRelief
        };
        foreach (var pair in _materials) worker._materials.Add(pair.Key, pair.Value);
        // Reuse immutable swatches already decoded during scene entry.
        foreach (var pair in _landSwatches) worker._landSwatches.Add(pair.Key, pair.Value);
        foreach (var pair in _landSurfaceSwatches) worker._landSurfaceSwatches.Add(pair.Key, pair.Value);
        return worker;
    }

    private void ResetPrefetch()
    {
        foreach (var r in _requests.Values) r.Cancelled = true;
        _requests.Clear();
        _ordered.Clear();
        _workers = null;
        _jobs = null;
        _prefetchGeneration = null;
        _lastMove = 0;
        _rescan = 0;
    }

    private void CancelStaticRequests()
    {
        foreach (var request in _ordered)
        {
            if (request.Key.Pixels != 0) continue;
            request.Cancelled = true;
            _requests.Remove(request.Key);
        }
        _ordered.RemoveAll(r => r.Key.Pixels == 0);
        _prefetchGeneration = null;
        _lastMove = 0;
    }

    // Priority zero is reserved for a visible 2x -> 4x transition. Predict may
    // skip stationary frames, so also update the active work list here.
    private void QueueUpgrade(Tile tile, SpriteKey key)
    {
        // At most two workers. Don't let a whole viewport of new upgrades
        // displace in-flight work every frame on a memory-constrained device.
        int slot = _ordered.Count > 0 && _ordered[0].Priority == 0 ? 1 : 0;
        if (slot == 1 && _ordered.Count > 1 && _ordered[1].Priority == 0) return;
        if (_requests.TryGetValue(key, out var pending))
        {
            if (pending.Priority == 0) return;
            pending.Priority = 0;
            _ordered.Remove(pending);
        }
        else
        {
            pending = new Request(tile, key, 0);
            _requests.Add(key, pending);
        }
        _ordered.Insert(slot, pending);
    }

    private Prepared Prepare(Tile tile, SpriteKey key) => key.Pixels == 0
        ? PrepareStatic(tile, key.Variant - 1, key.Tinted, key.Density)
        : PrepareLand(tile, key.X, key.Y, key.Slope, key.Pixels, key.Variant);

    private void PrepareAhead(Request request)
    {
        long start = Stopwatch.GetTimestamp();
        var tile = request.Tile;
        var key = request.Key;
        Prepared image = null;
        string id = null;
        try
        {
            // Bound retained worker scratch independently of the render thread's land cache.
            if (_pixels.Count > 32)
            {
                _pixels.Clear();
                _landSwatches.Clear();
                _landSurfaceSwatches.Clear();
            }
            _activeRequest = request;
            if (request.Cancelled) return;
            _readFailed = false;
            if (key.Pixels != 0)
            {
                image = Prepare(tile, key);
                return;
            }

            int width = tile.Width * key.Density, height = tile.Height * key.Density;
            var basis = key.Variant == 0 ? tile.FaceNormals : tile.InstanceFaceOverrides[key.Variant - 1].FaceNormals;
            string recipe = JsonSerializer.Serialize(new
            {
                version = key.Half ? 2 : 1, key.Material, width, height, basis, key.Variant,
                tint = key.Tinted ? new[] { _liveTint.X, _liveTint.Y, _liveTint.Z } : null
            });
            id = _disk.Key(_directory, recipe, tile.Albedo, tile.Height * Scale <= 1022 ? tile.FarAlbedo : null,
                tile.Normal, tile.Roughness, tile.Occlusion, tile.Faces);
            if (id != null && _disk.TryRead(id, width, height, out var color, out var maps, out bool far))
            {
                image = new(width, height, color, maps, far);
                if (CacheGeometry && CropGeometry) image.Ink = InkBounds(color, width, height, far, key.Density);
                return;
            }

            image = Prepare(tile, key);
        }
        catch (OperationCanceledException) when (request.Cancelled) { }
        catch (Exception error)
        {
            Log.Warn($"HD prefetch {tile.Graphic:X4}: {error.Message}");
        }
        finally
        {
            _activeRequest = null;
            request.Duration = Stopwatch.GetElapsedTime(start).TotalMilliseconds;
            request.Ready.SetResult(_readFailed ? null : image);
        }

        // A demand arriving late can consume the pixels without waiting for disk writes.
        if (!request.Cancelled && id != null && image != null && !_readFailed)
            _disk.Store(id, image.Width, image.Height, image.Albedo, image.Surface, image.Far);
    }

    private SpriteInfo Resolve(SpriteInfo original, Tile tile, SpriteKey key)
    {
        Prepared image = null;
        if (_requests.Remove(key, out var request) && request.Ready != null)
        {
            if (request.Ready.Task.IsCompletedSuccessfully)
                image = request.Ready.Task.Result;
            else
            {
                // Revoke speculative ownership. A native decode already in progress
                // can finish, but no stale worker result can reach the atlas.
                request.Cancelled = true;
                Profiler.Count("HdPrefetchLate");
            }
        }
        if (image == null)
        {
            Profiler.Count("HdDemandBuild");
            image = Prepare(tile, key);
        }
        if (image == null) return default;
        var sprite = Publish(key, image);
        sprite.Center = original.Center;
        return sprite;
    }

    private SpriteInfo Publish(SpriteKey key, Prepared image)
    {
        var sprite = Upload(image, key.Tinted);
        if (key.Pixels == 0) Profiler.Count(key.Half ? "HdStatic2xUploads" : "HdStatic4xUploads");
        if (CacheGeometry && key.Pixels == 0) CacheQuad(key, sprite, image);
        (key.Tinted ? _tintedSprites : _sprites).Add(key, sprite);
        return sprite;
    }

    internal static int EdgePriority(int x, int y, int dx, int dy, int lead)
    {
        // Signed distances outside the projected viewport. Allow a small halo for turns.
        int distance = Math.Max(Math.Abs(x), Math.Abs(y));
        if (distance == 0) return -1;
        if (dx == 0 && dy == 0) return distance <= 132 ? distance : -1;
        bool ahead = (x == 0 || x * dx > 0) && (y == 0 || y * dy > 0);
        return ahead && distance <= lead * 22 ? distance :
            distance <= 66 ? distance + 66 : -1;
    }

    private void Predict(World world, Point minTile, Point maxTile, Point offset, Vector2 min, Vector2 max)
    {
        var player = new Point(world.Player.X, world.Player.Y);
        if (_lastMove != 0 && player == _lastPlayer && max == _lastView)
        {
            // The first frame can precede asynchronous chunk publication.
            if (_rescan == 0 || --_rescan % 30 != 0) return;
        }
        else if (_lastMove == 0 || max != _lastView ||
            Math.Abs(player.X - _lastPlayer.X) + Math.Abs(player.Y - _lastPlayer.Y) > 2)
            _rescan = 120;
        long now = Environment.TickCount64;
        int dx = _lastMove == 0 ? 0 : player.X - _lastPlayer.X;
        int dy = _lastMove == 0 ? 0 : player.Y - _lastPlayer.Y;
        int lead = Math.Clamp(7 + (int)Math.Ceiling(_prepareMs * 8 / Math.Max(30, now - _lastMove)), 8, 14);
        _lastMove = now;
        _lastPlayer = player;
        _lastView = max;

        foreach (var r in _requests.Values)
        {
            if (r.Priority == 0) continue;
            // A static crossing the edge can be suppressed by an alpha fade
            // or occlusion for several draws. Keep its ready CPU pixels briefly.
            if (r.Priority != int.MaxValue && r.Ready != null) r.GraceFrames = 18;
            r.Priority = int.MaxValue;
        }
        _prefetchGeneration ??= new object();
        int rows = Client.Game.UO.FileManager.Maps.MapBlocksSize[world.MapIndex, 1];
        for (int bx = minTile.X >> 3; bx <= maxTile.X >> 3; bx++)
        for (int by = minTile.Y >> 3; by <= maxTile.Y >> 3; by++)
        {
            int left = (bx - by) * 176 - offset.X - 22;
            if (left < min.X - 154 - lead * 22 || left > max.X + 154 + lead * 22) continue;
            // Each chunk spans 14 diagonals. The signed map elevation is
            // bounded to [-128,127]. Skip blocks outside even those extrema.
            int top = (bx + by) * 176 - offset.Y - 22;
            int bottom = top + 14 * 22;
            if (top - 508 > max.Y + lead * 22 || bottom + 512 < min.Y - lead * 22) continue;
            if (left - 154 >= min.X && left + 154 <= max.X && top - 508 >= min.Y && bottom + 512 <= max.Y)
                continue;
            var chunk = world.Map.GetChunk(bx * rows + by);
            if (chunk == null) continue;
            if (chunk.IsLoading)
            {
                // The player may stop before this edge is published. Revisit
                // it at the stationary cadence even after the initial fade.
                if (IncrementalPrefetch && _rescan < 30) _rescan = 30;
                continue;
            }
            if (chunk.IsDestroyed || chunk.X != bx || chunk.Y != by) continue;
            ulong candidates = IncrementalPrefetch
                ? chunk.PrefetchCandidates(_prefetchGeneration, left, top, min, max, lead * 22)
                : ulong.MaxValue;
            while (candidates != 0)
            {
                int i = System.Numerics.BitOperations.TrailingZeroCount(candidates);
                candidates &= candidates - 1;
                int x = i & 7, y = i >> 3;
                int sx = left + (x - y) * 22;
                int outsideX = sx - Math.Clamp(sx, (int)min.X, (int)max.X);
                if (Math.Abs(outsideX) > lead * 22) continue;
                int sy = top + (x + y) * 22;
                if (outsideX == 0 && sy - 508 >= min.Y && sy + 512 <= max.Y) continue;
                bool resident = IncrementalPrefetch;
                for (var obj = chunk.GetHeadObject(x, y); obj != null; obj = obj.TNext)
                {
                    int py = sy - obj.Z * 4;
                    int outsideY = py - Math.Clamp(py, (int)min.Y, (int)max.Y);
                    int priority = EdgePriority(outsideX, outsideY, dx - dy, dx + dy, lead);
                    if (obj.IsDestroyed || priority < 0 && !resident) continue;
                    var point = new Point(obj.X, obj.Y);
                    Tile tile;
                    SpriteKey key;
                    if (obj is Static item)
                    {
                        var frame = Client.Game.UO.FileManager.Arts.File.GetValidRefEntry(item.Graphic + 0x4000).AnimOffset;
                        if (frame != 0 || item.ItemData.IsAnimated) resident = false;
                        ushort graphic = (ushort)(item.Graphic + frame);
                        if (!TryTile("static", graphic, point, out tile)) continue;
                        key = StaticKey(tile, point, obj.Z);
                    }
                    else if (obj is Land land && TryTile("land", land.Graphic, point, out tile))
                    {
                        if (land.IsStretched && (tile.TexId == 0 || tile.TexId != land.TileData.TexID)) continue;
                        int corners = InSample(point) ? _grassBlendCorners.GetValueOrDefault((land.Graphic, point)) : 0;
                        key = LandKey(tile, land.IsStretched, point.X % Period, point.Y % Period, corners);
                    }
                    else continue;
                    if ((key.Tinted ? _tintedSprites : _sprites).ContainsKey(key)) continue;
                    // Pending, cancelled and failed loads must all be eligible
                    // for reprioritisation or retry on the next prediction.
                    resident = false;
                    if (priority < 0) continue;
                    if (_requests.TryGetValue(key, out var pending))
                        pending.Priority = Math.Min(priority, pending.Priority);
                    else
                        _requests.Add(key, new Request(tile, key, priority));
                }
                if (resident) chunk.MarkResident(i);
            }
        }
        _ordered.Clear();
        _ordered.AddRange(_requests.Values);
        _ordered.Sort((a, b) => a.Priority.CompareTo(b.Priority));
    }

    internal void Prefetch(World world, Point minTile, Point maxTile, Point offset, Vector2 min, Vector2 max)
    {
        if (!PrefetchEnabled || !_enabled || DrawOriginal || world.Player == null) return;
        using var scope = Profiler.Measure("HdPrefetch");
        Predict(world, minTile, maxTile, offset, min, max);
        if (_requests.Count == 0)
        {
            _ordered.Clear();
            return;
        }
        var memory = GC.GetGCMemoryInfo();
        bool small = memory.TotalAvailableMemoryBytes <= 8L << 30 ||
            memory.MemoryLoadBytes > memory.HighMemoryLoadThresholdBytes * .85 || Environment.ProcessorCount < 4;
        int parallelism = small ? 1 : 2;
        _workers ??= new SkaraHdMaterials[2];
        _jobs ??= new Task[2];
        int remaining = (small ? 8 : 32) << 20;
        // A complete large tree can exceed 4 MiB once both gutters and
        // its surface map are included. Never publish a partial atlas pair.
        int uploadLimit = (small ? 1 : 6) << 20;
        int uploads = uploadLimit;
        int slots = small ? 24 : 96;
        long start = Stopwatch.GetTimestamp();
        double slack = 1000d / Math.Max(1, ClassicUO.Configuration.Settings.GlobalSettings.FPS) -
            Stopwatch.GetElapsedTime(_frameStart, start).TotalMilliseconds;
        // Make progress even when already GPU-bound, but keep the queue on
        // the CPU if a speculative upload cannot fit into this frame.
        double budget = Math.Clamp(slack, .08, small ? .25 : .65);
        foreach (var r in _ordered)
        {
            if (!_requests.ContainsKey(r.Key)) continue;
            if (r.Priority == int.MaxValue && r.GraceFrames-- > 0 && r.Reserved <= remaining && slots > 0)
            {
                remaining -= r.Reserved;
                slots--;
                continue;
            }
            // The first visible upgrade may exceed a small device's budget
            // by itself. Admit it alone, just like a synchronous demand.
            bool firstUpgrade = r.Priority == 0 && r == _ordered[0];
            if (r.Priority == int.MaxValue || --slots < 0 || (!firstUpgrade && r.Reserved > remaining))
            {
                r.Cancelled = true;
                _requests.Remove(r.Key);
                continue;
            }
            remaining -= r.Reserved;
            if (r.Ready == null)
            {
                for (int i = 0; i < parallelism; i++)
                {
                    if (_jobs[i] is { IsCompleted: false }) continue;
                    var worker = _workers[i] ??= CreateWorker();
                    r.Ready = new(TaskCreationOptions.RunContinuationsAsynchronously);
                    _jobs[i] = Task.Run(() => worker.PrepareAhead(r));
                    break;
                }
                continue;
            }
            if (!r.Ready.Task.IsCompleted) continue;
            var image = r.Ready.Task.Result;
            if (r.Duration > 0)
            {
                _prepareMs = .875 * _prepareMs + .125 * r.Duration;
                r.Duration = 0;
            }
            if (image == null)
            {
                _requests.Remove(r.Key);
                continue;
            }
            // Never evict in-use pages or grow the atlas speculatively past the device budget.
            long bytes = (long)(_textures.Count + _tintedTextures.Count + 1) * _atlasPageSize * _atlasPageSize * 8;
            if (r.Priority != 0 && bytes > (small ? 384L : 2048L) << 20) continue;
            if ((r.Priority != 0 || uploads != uploadLimit) &&
                (image.Bytes > uploads || Stopwatch.GetElapsedTime(start).TotalMilliseconds > budget)) continue;
            Publish(r.Key, image);
            Profiler.Count("HdPrefetchUploads");
            uploads -= image.Bytes;
            _requests.Remove(r.Key);
        }
        if (_requests.Count != _ordered.Count)
            _ordered.RemoveAll(r => !_requests.ContainsKey(r.Key));
    }
}
