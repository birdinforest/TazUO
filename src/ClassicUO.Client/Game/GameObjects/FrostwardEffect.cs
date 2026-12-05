// SPDX-License-Identifier: BSD-2-Clause

using System;
using System.IO;
using ClassicUO.Game.Managers;
using ClassicUO.Renderer;
using ClassicUO.Utility.Logging;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace ClassicUO.Game.GameObjects;

internal sealed class FrostwardEffect : GameEffect
{
    internal const ushort EffectGraphic = 0x7818;

    private readonly FrostwardAssets _assets;
    private readonly bool _mesh;
    private readonly long _started = Time.Ticks;

    internal FrostwardEffect(World world, EffectManager manager, FrostwardAssets assets, bool mesh)
        : base(world, manager, EffectGraphic, 0, assets.Duration(mesh), 0)
    {
        _assets = assets;
        _mesh = mesh && assets.HasMesh;
        string visual = _mesh
            ? (assets.HasAtlas ? "3D + legacy" : "3D")
            : (assets.HasAtlas ? "legacy" : "fallback");
        Log.Info($"Frostward activation visual: {visual}");
    }

    public override bool Draw(UltimaBatcher2D batcher, int posX, int posY, float depth)
    {
        if (IsDestroyed)
            return false;

        var origin = new Vector2(posX + 22, posY + 44);
        int elapsed = (int)(Time.Ticks - _started);
        if (_mesh || _assets.HasAtlas)
        {
            float effectDepth = depth + 2f;
            bool drawn = _mesh && _assets.DrawMesh(batcher, origin, elapsed, effectDepth);
            if (_assets.HasAtlas && _assets.DrawAtlas(batcher, origin, elapsed, effectDepth))
                drawn = true;
            return drawn;
        }

        return base.Draw(batcher, posX, posY, depth);
    }
}

internal sealed class FrostwardAssets : IDisposable
{
    private const int AtlasColumns = 10;
    private const int AtlasFrames = 97;
    private const int AtlasFps = 30;
    private const int FrameWidth = 140;
    private const int FrameHeight = 120;
    private static readonly Vector2 Pivot = new(70, 106);
    private const float AtlasScale = 0.65f;

    private readonly record struct Triangle(Vector3 A, Vector3 B, Vector3 C, Color Color);

    private Texture2D _atlas;
    private Texture2D _whitePixel;
    private Triangle[][] _frames;
    private int _meshFps;

    internal bool HasAtlas => _atlas != null;
    internal bool HasMesh => _frames != null;

    internal int Duration(bool mesh)
    {
        int atlasDuration = HasAtlas ? (AtlasFrames * 1000 + AtlasFps - 1) / AtlasFps : 0;
        int meshDuration = mesh && HasMesh ? (_frames.Length * 1000 + _meshFps - 1) / _meshFps : 0;
        return atlasDuration == 0 && meshDuration == 0 ? 750 : Math.Max(atlasDuration, meshDuration);
    }

    internal static FrostwardAssets Load(GraphicsDevice graphics)
    {
        var assets = new FrostwardAssets();
        string folder = Path.Combine(AppContext.BaseDirectory, "Data", "Frostward");
        try
        {
            using var png = File.OpenRead(Path.Combine(folder, "snowflake-burst.png"));
            assets._atlas = Texture2D.FromStream(graphics, png);
            if (assets._atlas.Width != AtlasColumns * FrameWidth ||
                assets._atlas.Height != ((AtlasFrames + AtlasColumns - 1) / AtlasColumns) * FrameHeight)
                throw new InvalidDataException("Unexpected legacy PixelFX atlas size.");
        }
        catch (Exception ex)
        {
            assets._atlas?.Dispose();
            assets._atlas = null;
            Log.Warn($"Frostward legacy 2D asset: {ex.Message}");
        }

        try
        {
            using var mesh = new BinaryReader(File.OpenRead(Path.Combine(folder, "frostward.mesh")));
            assets.ReadMesh(mesh);
            assets._whitePixel = new Texture2D(graphics, 1, 1);
            assets._whitePixel.SetData(new[] { Color.White });
        }
        catch (Exception ex)
        {
            assets._whitePixel?.Dispose();
            assets._whitePixel = null;
            assets._frames = null;
            Log.Warn($"Frostward 3D asset: {ex.Message}");
        }

        return assets;
    }

    private void ReadMesh(BinaryReader input)
    {
        if (input.ReadUInt32() != 0x31575246) // FRW1
            throw new InvalidDataException("Unknown Frostward mesh format.");
        _meshFps = input.ReadUInt16();
        int count = input.ReadUInt16();
        if (_meshFps is < 1 or > 60 || count is < 1 or > 120)
            throw new InvalidDataException("Invalid Frostward mesh timing.");
        var frames = new Triangle[count][];
        for (int frame = 0; frame < count; frame++)
        {
            int size = input.ReadUInt16();
            if (size > 4096)
                throw new InvalidDataException("Invalid Frostward mesh frame size.");
            var triangles = new Triangle[size];
            for (int i = 0; i < size; i++)
                triangles[i] = new Triangle(ReadPoint(input), ReadPoint(input), ReadPoint(input),
                    new Color(input.ReadByte(), input.ReadByte(), input.ReadByte(), input.ReadByte()));
            Array.Sort(triangles, (a, b) => CameraDepth(a).CompareTo(CameraDepth(b)));
            frames[frame] = triangles;
        }

        if (input.BaseStream.Position != input.BaseStream.Length)
            throw new InvalidDataException("Unexpected trailing Frostward mesh data.");
        _frames = frames;
    }

    private static Vector3 ReadPoint(BinaryReader input)
    {
        var point = new Vector3(input.ReadSingle(), input.ReadSingle(), input.ReadSingle());
        if (!float.IsFinite(point.LengthSquared()) || point.LengthSquared() > 16)
            throw new InvalidDataException("Invalid Frostward mesh vertex.");
        return point;
    }

    private static float CameraDepth(Triangle t)
    {
        Vector3 sum = t.A + t.B + t.C;
        return sum.X + sum.Y + sum.Z;
    }

    internal bool DrawAtlas(UltimaBatcher2D batcher, Vector2 origin, int time, float depth)
    {
        int frame = time * AtlasFps / 1000;
        if ((uint)frame >= AtlasFrames)
            return false;
        var rect = new Rectangle(frame % AtlasColumns * FrameWidth, frame / AtlasColumns * FrameHeight,
            FrameWidth, FrameHeight);
        batcher.Draw(_atlas, origin - Pivot * AtlasScale, rect,
            ShaderHueTranslator.GetHueVector(0, false, 1f, effect: true), 0f, Vector2.Zero,
            new Vector2(AtlasScale), SpriteEffects.None, depth);
        return true;
    }

    internal bool DrawMesh(UltimaBatcher2D batcher, Vector2 origin, int time, float depth)
    {
        int frame = time * _meshFps / 1000;
        if ((uint)frame >= _frames.Length)
            return false;
        foreach (var t in _frames[frame])
            batcher.DrawSolidTriangle(_whitePixel, origin + Project(t.A), origin + Project(t.B),
                origin + Project(t.C), t.Color, depth);
        return true;
    }

    private static Vector2 Project(Vector3 vertex) =>
        new(78f * (vertex.X - vertex.Y), 78f * (vertex.X + vertex.Y) - 106f * vertex.Z);

    public void Dispose()
    {
        _atlas?.Dispose();
        _whitePixel?.Dispose();
    }
}
