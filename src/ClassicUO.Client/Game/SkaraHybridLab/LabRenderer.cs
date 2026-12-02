// SPDX-License-Identifier: BSD-2-Clause

using System;
using System.Collections.Generic;
using System.IO;
using ClassicUO.Renderer;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace ClassicUO.Game.SkaraHybridLab;

internal sealed class LabRenderer : IDisposable
{
    internal static readonly short[] Quad = { 0, 1, 2, 0, 2, 3 };
    private const int ShadowSize = 1024;
    private readonly GraphicsDevice _device;
    private readonly Effect _effect;
    private readonly RenderTarget2D _shadow;
    private readonly Texture2D _white;
    private readonly List<Texture2D> _owned = new();
    private Matrix _camera, _light;
    internal readonly List<DrawPart> Opaque = new();
    internal readonly List<DrawPart> Casters = new();
    internal readonly List<DrawPart> RotatedTerrain = new();
    internal int VisibleMask = -1;
    internal bool UseScissor;
    private readonly RasterizerState _scissorRasterizer = new() { CullMode = CullMode.None, ScissorTestEnable = true };
    private Vector4[] _roomLights = new Vector4[6];
    private int _roomLightCount;
    internal sealed class DrawPart
    {
        internal VertexPositionNormalTexture[] Vertices;
        internal short[] Indices;
        internal VertexBuffer Buffer;
        internal int VertexCount;
        internal Surface Surface;
        internal Matrix Model = Matrix.Identity;
        internal string Body;
        internal bool Roof;
        internal bool Wrap;
        internal bool Water;
        internal int Layer;
        internal Vector3 Tint = Vector3.One;
    }

    internal readonly record struct Surface(Texture2D Color, Texture2D Normal = null, Texture2D Orm = null,
        int Mode = 0, float Roughness = .8f, Texture2D Hue = null, bool PartialHue = false);

    private readonly LightingPreview _defaultSun = new() { OverrideTime = true, Minute = 9 * 60 };

    internal LabRenderer(GraphicsDevice device, string folder)
    {
        _device = device;
        _effect = new Effect(device, File.ReadAllBytes(Path.Combine(folder, "HybridWorld.fxc")));
        _shadow = new RenderTarget2D(device, ShadowSize, ShadowSize, false, SurfaceFormat.Color, DepthFormat.Depth24);
        _white = new Texture2D(device, 1, 1);
        _white.SetData(new[] { Color.White });
    }

    internal Texture2D Texture(Stream stream)
    {
        var texture = Texture2D.FromStream(_device, stream);
        _owned.Add(texture);
        return texture;
    }

    internal void DrawMobile(Matrix camera, Matrix model, DrawPart[] parts, LightingPreview lighting)
    {
        _camera = camera;
        _light = Matrix.Identity;
        var sun = lighting.SunDirection;
        _effect.Parameters["SunDirection"].SetValue(Vector3.Normalize(new Vector3(sun.X, Math.Max(.18f, sun.Z), -.31f)));
        _effect.Parameters["AmbientColor"].SetValue(Vector3.One);
        _effect.Parameters["Lighting"].SetValue(new Vector4(.60f, .65f, 1f, 0f));
        _effect.Parameters["ShadowMap"].SetValue(_white);
        ApplyStates();
        foreach (var part in parts)
        {
            part.Model = model;
            DrawPartWith(part, null, "World");
        }
    }

    internal Texture2D Texture(string path)
    {
        using var stream = File.OpenRead(path);
        var texture = Texture2D.FromStream(_device, stream);
        _owned.Add(texture);
        return texture;
    }

    internal Texture2D Palette(Func<ushort, uint> color)
    {
        var texture = new Texture2D(_device, 32, 1);
        var pixels = new Color[32];
        for (ushort i = 0; i < pixels.Length; i++)
            pixels[i].PackedValue = color(i) | 0xFF000000u;
        texture.SetData(pixels);
        _owned.Add(texture);
        return texture;
    }

    internal Texture2D CreateWaterTexture()
    {
        const int size = 64;
        var texture = new Texture2D(_device, size, size);
        var pixels = new Color[size * size];
        for (int y = 0; y < size; y++)
        for (int x = 0; x < size; x++)
        {
            float u = x * MathHelper.TwoPi / size, v = y * MathHelper.TwoPi / size;
            float band = .5f + .5f * MathF.Sin(2 * u + 5 * v + 1.5f * MathF.Sin(2 * u - v));
            int tone = (int)(14 * MathF.Pow(band, 5) + 3 * MathF.Cos(9 * u + 8 * v));
            pixels[y * size + x] = new Color(24 + tone, 91 + tone, 134 + tone);
        }
        texture.SetData(pixels);
        _owned.Add(texture);
        return texture;
    }

    internal static void QuadVertices(VertexPositionNormalTexture[] output, Vector3 a, Vector3 b, Vector3 c, Vector3 d,
        Vector3 normal, SpriteInfo sprite, bool mirror = false, bool diamond = false)
    {
        var uv = sprite.UV;
        float l = (uv.Left + .05f) / sprite.Texture.Width, r = (uv.Right - .05f) / sprite.Texture.Width;
        float t = (uv.Top + .05f) / sprite.Texture.Height, bottom = (uv.Bottom - .05f) / sprite.Texture.Height;
        if (mirror)
            (l, r) = (r, l);
        if (diamond)
        {
            output[0] = new(a, normal, new Vector2((l + r) / 2, t));
            output[1] = new(b, normal, new Vector2(r, (t + bottom) / 2));
            output[2] = new(c, normal, new Vector2((l + r) / 2, bottom));
            output[3] = new(d, normal, new Vector2(l, (t + bottom) / 2));
            return;
        }
        output[0] = new(a, normal, new Vector2(l, t));
        output[1] = new(b, normal, new Vector2(r, t));
        output[2] = new(c, normal, new Vector2(r, bottom));
        output[3] = new(d, normal, new Vector2(l, bottom));
    }

    internal void PrepareShadows(LabPhysics physics, LightingPreview preview, bool shadows, bool roof)
    {
        LightingPreview sunLighting = preview;
        if (!preview.OverrideTime)
        {
            _defaultSun.Update(0, null);
            sunLighting = _defaultSun;
        }
        var sun = SunDirection = Vector3.Normalize(new Vector3(sunLighting.SunDirection.X, Math.Max(.18f, sunLighting.SunDirection.Z), -.31f));
        var center = new Vector3(1, 0, 2);
        _light = Matrix.CreateLookAt(center + sun * 26, center, Vector3.Up) *
            Matrix.CreateOrthographic(22, 22, .1f, 60);
        float intensity = sunLighting.TerrainLightStrength;
        var previous = _device.GetRenderTargets();
        var viewport = _device.Viewport;
        try
        {
            // Unbind last frame's color-pass texture before using it as a target.
            Unbind(_shadow);
            _device.SetRenderTarget(_shadow);
            _device.Clear(ClearOptions.Target | ClearOptions.DepthBuffer, Color.White, 1, 0);
            ApplyStates();
            if (shadows && intensity > .01f)
                foreach (var part in Casters)
                    if (Visible(part) && (roof || !part.Roof))
                        DrawPartWith(part, physics, "Shadow");
        }
        finally
        {
            _device.SetRenderTargets(previous);
            _device.Viewport = viewport;
        }
        _effect.Parameters["SunDirection"].SetValue(sun);
        // GameScene composites server darkness and local lights over the
        // same world target. Keep material lighting in the pre-composite range.
        _effect.Parameters["AmbientColor"].SetValue(Vector3.One);
        _effect.Parameters["Lighting"].SetValue(new Vector4(.60f, intensity * 1.05f, 1, .85f / ShadowSize));
        _effect.Parameters["ShadowMap"].SetValue(_shadow);
    }

    internal Vector3 SunDirection { get; private set; }

    internal void SetRoomLights(Vector4[] lights, int count)
    {
        _roomLights = lights;
        _roomLightCount = Math.Min(count, 6);
    }

    private bool Visible(DrawPart part) => (VisibleMask & (1 << part.Layer)) != 0;

    internal void DrawWorld(LabPhysics physics, LabLayout layout, Point offset, Matrix worldMatrix, bool roof)
    {
        var viewport = _device.Viewport;
        _camera = layout.GameProjection(offset) * worldMatrix *
            Matrix.CreateOrthographicOffCenter(0, viewport.Width, viewport.Height, 0, -GameObjects.RenderDepth.FarPlane, 0);
        ApplyStates();
        foreach (var part in Opaque)
            if (Visible(part) && (roof || !part.Roof))
                DrawPartWith(part, physics, "World");
    }

    internal void DrawRotated(LabPhysics physics, Matrix projection, bool roof)
    {
        _camera = projection;
        ApplyStates();
        foreach (var part in RotatedTerrain)
            DrawPartWith(part, physics, "World");
        foreach (var part in Opaque)
            if (Visible(part) && (roof || !part.Roof))
                DrawPartWith(part, physics, "World");
    }

    internal void DrawOrbitReceivers(LabPhysics physics, Matrix projection, bool showRoof,
        Vector3 position, Texture2D caster, Vector3 feet, Vector3 right, Vector2 size, Vector2 anchor, Vector4 uv)
    {
        if (caster == null)
            return;
        _camera = projection * Matrix.CreateTranslation(0, 0, -.000003f);
        SetOrbitCaster(position, caster, feet, right, size, anchor, uv);
        _device.DepthStencilState = DepthStencilState.DepthRead;
        _device.BlendState = BlendState.AlphaBlend;
        _device.RasterizerState = UseScissor ? _scissorRasterizer : RasterizerState.CullNone;

        foreach (var part in RotatedTerrain)
            DrawPartWith(part, physics, "OrbitReceiver");
        foreach (var part in Opaque)
            if (Visible(part) && !part.Water && (showRoof || !part.Roof))
                DrawPartWith(part, physics, "OrbitReceiver");
    }

    private readonly VertexPositionNormalTexture[] _spriteShadowPlane = new VertexPositionNormalTexture[6];

    internal void DrawOrbitSpriteShadow(Matrix projection, Vector3 position, Texture2D caster,
        Vector3 feet, Vector3 right, Vector2 size, Vector2 anchor, Vector4 uv)
    {
        SetOrbitCaster(position, caster, feet, right, size, anchor, uv);
        _effect.Parameters["Camera"].SetValue(projection);
        _effect.CurrentTechnique = _effect.Techniques["OrbitSpriteShadow"];
        var a = ShadowCorner(-9, -9);
        var b = ShadowCorner(9, -9);
        var c = ShadowCorner(-9, 9);
        var d = ShadowCorner(9, 9);
        _spriteShadowPlane[0] = a;
        _spriteShadowPlane[1] = b;
        _spriteShadowPlane[2] = c;
        _spriteShadowPlane[3] = b;
        _spriteShadowPlane[4] = d;
        _spriteShadowPlane[5] = c;
        _effect.CurrentTechnique.Passes[0].Apply();
        _device.DrawUserPrimitives(PrimitiveType.TriangleList, _spriteShadowPlane, 0, 2);

        VertexPositionNormalTexture ShadowCorner(float x, float z) =>
            new(feet + new Vector3(x, 0, z), Vector3.Up, Vector2.Zero);
    }

    private void SetOrbitCaster(Vector3 position, Texture2D caster, Vector3 feet, Vector3 right,
        Vector2 size, Vector2 anchor, Vector4 uv)
    {
        _effect.Parameters["OrbitLamp"].SetValue(position);
        _effect.Parameters["ShadowFeet"].SetValue(feet);
        _effect.Parameters["ShadowRight"].SetValue(right);
        _effect.Parameters["ShadowSize"].SetValue(size);
        _effect.Parameters["ShadowAnchor"].SetValue(anchor);
        _effect.Parameters["ShadowUV"].SetValue(uv);
        _effect.Parameters["ShadowCasterTexture"].SetValue(caster);
    }

    private void Unbind(Texture2D target)
    {
        for (int i = 0; i < 5; i++)
            if (_device.Textures[i] == target)
                _device.Textures[i] = null;
    }

    private void ApplyStates()
    {
        _device.BlendState = BlendState.Opaque;
        _device.DepthStencilState = DepthStencilState.Default;
        _device.RasterizerState = UseScissor ? _scissorRasterizer : RasterizerState.CullNone;
        for (int i = 0; i < 5; i++)
            _device.SamplerStates[i] = SamplerState.PointClamp;
    }

    private void DrawPartWith(DrawPart part, LabPhysics physics, string technique)
    {
        if (part.Buffer == null && (part.Vertices == null || part.Vertices.Length < 3))
            return;
        var model = part.Body == null ? part.Model : physics.Transform(part.Body);
        _effect.CurrentTechnique = _effect.Techniques[technique];
        _effect.Parameters["Camera"].SetValue(_camera);
        _effect.Parameters["Model"].SetValue(model);
        _effect.Parameters["NormalMatrix"].SetValue(Matrix.Transpose(Matrix.Invert(model)));
        _effect.Parameters["LightView"].SetValue(_light);
        _effect.Parameters["Albedo"].SetValue(part.Surface.Color ?? _white);
        _effect.Parameters["Detail"].SetValue(part.Surface.Normal ?? _white);
        _effect.Parameters["Orm"].SetValue(part.Surface.Orm ?? _white);
        _effect.Parameters["HuePalette"].SetValue(part.Surface.Hue ?? _white);
        _effect.Parameters["HueMode"].SetValue(part.Surface.Hue == null ? 0f : part.Surface.PartialHue ? 2f : 1f);
        _effect.Parameters["Surface"].SetValue(new Vector4(part.Surface.Mode, part.Surface.Roughness,
            ReferenceEquals(part.Indices, Quad) ? 1f : 0f, 0));
        _effect.Parameters["MaterialTint"].SetValue(part.Tint);
        _effect.Parameters["RoomLightCount"].SetValue(_roomLightCount);
        _effect.Parameters["RoomLights"].SetValue(_roomLights);
        _effect.CurrentTechnique.Passes[0].Apply();
        if (technique != "Shadow")
        {
            var sampler = part.Wrap ? SamplerState.LinearWrap : SamplerState.PointClamp;
            // The orbit pass sets its own filtering for the caster mask.
            int materialSamplers = technique == "OrbitReceiver" ? 1 : 3;
            for (int i = 0; i < materialSamplers; i++)
                _device.SamplerStates[i] = sampler;
        }
        if (part.Buffer != null)
        {
            _device.SetVertexBuffer(part.Buffer);
            _device.DrawPrimitives(PrimitiveType.TriangleList, 0, part.VertexCount / 3);
            _device.SetVertexBuffer(null);
        }
        else
        {
            _device.DrawUserIndexedPrimitives(PrimitiveType.TriangleList, part.Vertices, 0, part.Vertices.Length,
                part.Indices, 0, part.Indices.Length / 3);
        }
    }

    public void Dispose()
    {
        _scissorRasterizer.Dispose();
        _shadow.Dispose();
        _white.Dispose();
        foreach (Texture2D item in _owned)
            item.Dispose();
        _effect.Dispose();
    }
}
