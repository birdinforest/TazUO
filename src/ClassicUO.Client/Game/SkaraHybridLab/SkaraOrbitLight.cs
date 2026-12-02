// SPDX-License-Identifier: BSD-2-Clause

using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using ClassicUO.Game.GameObjects;
using ClassicUO.Renderer;
using ClassicUO.Utility;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using MathHelper = Microsoft.Xna.Framework.MathHelper;

namespace ClassicUO.Game.SkaraHybridLab;

internal sealed class SkaraOrbitLight : IDisposable
{
    private const float OrbitRadius = 2.2f;
    private const float OrbitHeight = 3.1f;
    private const float OrbitPeriod = 16f;
    private float _orbitRadius = OrbitRadius, _orbitHeight = OrbitHeight;
    private readonly record struct ShadowLayer(ulong MaskKey, byte Frame, bool Mirror, Rectangle Bounds);
    private readonly List<ShadowLayer> _shadowLayers = new();
    private readonly List<ShadowLayer> _uploadedShadowLayers = new();
    private Texture2D _shadowTexture, _emptyShadowTexture;
    private uint[] _shadowPixels = Array.Empty<uint>();
    private byte _shadowDirection, _shadowFrame;
    private bool _shadowMirror;
    private float _shadowPhase;
    private Vector3 _shadowFeet, _shadowRight;
    private Vector2 _shadowSize, _shadowAnchor;
    private Vector4 _shadowUV;
    private readonly VertexPositionColor[] _lampVertices = new VertexPositionColor[24];
    private Vector3 _lampPosition;
    private Matrix _orbitProjection;
    private bool _orbitDisabled, _orbitReady;
    internal bool HasOrbitShadow => _orbitReady && _shadowLayers.Count > 0;

    internal SkaraOrbitLight(GraphicsDevice device) =>
        _effect = new BasicEffect(device) { VertexColorEnabled = true };

    private readonly BasicEffect _effect;

    internal void BeginWorldFrame()
    {
        _orbitReady = false;
        _shadowLayers.Clear();
    }

    internal static byte FrameAtPhase(float phase, int frameCount) =>
        (byte)Math.Clamp((int)(phase * frameCount), 0, Math.Clamp(frameCount - 1, 0, byte.MaxValue));

    public void Dispose()
    {
        _shadowTexture?.Dispose();
        _emptyShadowTexture?.Dispose();
        _effect.Dispose();
    }


    internal static Vector3 OrbitPosition(Vector3 feet, float seconds)
        => OrbitPosition(feet, seconds, OrbitRadius, OrbitHeight);

    internal static Vector3 OrbitPosition(Vector3 feet, float seconds, float radius, float height)
    {
        float angle = seconds % OrbitPeriod * (MathHelper.TwoPi / OrbitPeriod);
        return feet + new Vector3(radius * MathF.Cos(angle), height, radius * MathF.Sin(angle));
    }

    internal void SetOrbit(float radius, float height)
    {
        _orbitRadius = Math.Clamp(radius, .8f, 5f);
        _orbitHeight = Math.Clamp(height, 1f, 7f);
    }

    internal static byte FacingForLamp(Vector3 feet, Vector3 lamp)
    {
        Vector3 relative = lamp - feet;
        return (byte)(((int)MathF.Round(MathF.Atan2(relative.X, -relative.Z) * 4 / MathF.PI) + 8) % 8);
    }

    // Native directions are drawn from the classic camera at +X, +Z (direction 3).
    internal static byte ShadowFrameFacing(byte facing, Vector3 feet, Vector3 lamp) =>
        (byte)((facing + 3 - FacingForLamp(feet, lamp)) & 7);

    internal bool PrepareOrbitLight(Vector3 feet, Matrix clip, out Vector3 lamp)
    {
        lamp = default;
        if (_orbitDisabled)
            return false;
        lamp = _lampPosition = OrbitPosition(feet, Time.Ticks / 1000f, _orbitRadius, _orbitHeight);
        _orbitProjection = clip;
        _shadowFeet = feet;
        _shadowRight = Vector3.Normalize(Vector3.Cross(Vector3.Up, lamp - feet));
        _orbitReady = true;
        return true;
    }

    internal void CaptureOrbitShadow(Mobile player, byte facing, byte action, byte frame, float swingPhase)
    {
        if (!_orbitReady || player.Mount != null || player.IsFlying || player.Scale != 1f ||
            player.TryGetSittingInfo(out _))
            return;
        _shadowDirection = ShadowFrameFacing(facing, _shadowFeet, _lampPosition);
        _shadowMirror = false;
        Client.Game.UO.Animations.GetAnimDirection(ref _shadowDirection, ref _shadowMirror);
        _shadowFrame = frame;
        _shadowPhase = swingPhase;
        AddShadowLayer(player.GetGraphicForAnimation(), action, isEquip: false);
    }

    internal void AddEquipmentShadow(ushort graphic, byte action)
    {
        if (HasOrbitShadow)
            AddShadowLayer(graphic, action, isEquip: true);
    }

    private void AddShadowLayer(ushort graphic, byte action, bool isEquip)
    {
        var frames = Client.Game.UO.Animations.GetAnimationFrames(graphic, action, _shadowDirection,
            out _, out _, out ulong maskKey, isEquip);
        if (frames.IsEmpty)
            return;
        byte index = _shadowPhase >= 0 ? FrameAtPhase(_shadowPhase, frames.Length)
            : (byte)Math.Min(_shadowFrame, frames.Length - 1);
        var frame = frames[index];
        if (frame.Texture == null || frame.UV.IsEmpty)
            return;
        int left = _shadowMirror ? frame.Center.X - frame.UV.Width : -frame.Center.X;
        var bounds = new Rectangle(left, -frame.UV.Height - frame.Center.Y, frame.UV.Width, frame.UV.Height);
        _shadowLayers.Add(new ShadowLayer(maskKey, index, _shadowMirror, bounds));
    }

    private Texture2D OrbitCaster(GraphicsDevice device, bool shadowsEnabled)
    {
        if (!shadowsEnabled || _shadowLayers.Count == 0)
        {
            if (_emptyShadowTexture == null)
            {
                _emptyShadowTexture = new Texture2D(device, 1, 1);
                _emptyShadowTexture.SetData(new[] { Color.Transparent });
            }
            return _emptyShadowTexture;
        }

        if (CollectionsMarshal.AsSpan(_shadowLayers).SequenceEqual(CollectionsMarshal.AsSpan(_uploadedShadowLayers)))
            return _shadowTexture;

        Rectangle bounds = _shadowLayers[0].Bounds;
        foreach (var layer in _shadowLayers)
            bounds = Rectangle.Union(bounds, layer.Bounds);
        bounds.Inflate(1, 1); // Transparent border for linear sampling.

        // Frames share a foot anchor. Union their opaque runs so overlapping clothes
        // cast one shadow and do not darken the receiver again for every layer.
        int pixelCount = bounds.Width * bounds.Height;
        if (_shadowPixels.Length < pixelCount)
            _shadowPixels = new uint[pixelCount];
        else
            Array.Clear(_shadowPixels, 0, pixelCount);
        foreach (var layer in _shadowLayers)
        {
            Point offset = layer.Bounds.Location - bounds.Location;
            Client.Game.UO.Animations.OverlayFrameMask(layer.MaskKey, layer.Frame, layer.Mirror,
                _shadowPixels, bounds.Width, offset.X, offset.Y);
        }

        if (_shadowTexture == null || _shadowTexture.Width < bounds.Width || _shadowTexture.Height < bounds.Height)
        {
            int width = Math.Max(bounds.Width, _shadowTexture?.Width ?? 0);
            int height = Math.Max(bounds.Height, _shadowTexture?.Height ?? 0);
            _shadowTexture?.Dispose();
            _shadowTexture = new Texture2D(device, width, height);
        }
        _shadowTexture.SetData(0, new Rectangle(0, 0, bounds.Width, bounds.Height), _shadowPixels, 0, pixelCount);
        _shadowSize = new Vector2(bounds.Width, bounds.Height) / LabLayout.PixelsPerHeight;
        _shadowAnchor = new Vector2(-bounds.Left / (float)bounds.Width, -bounds.Top / (float)bounds.Height);
        _shadowUV = new Vector4(0, 0, (bounds.Width - .5f) / _shadowTexture.Width, (bounds.Height - .5f) / _shadowTexture.Height);
        _uploadedShadowLayers.Clear();
        _uploadedShadowLayers.AddRange(_shadowLayers);
        return _shadowTexture;
    }

    internal void DisableOrbitLight()
    {
        _orbitDisabled = true;
        _orbitReady = false;
    }

    internal void DrawNativeShadow(GraphicsDevice device, SkaraHybridExhibit exhibit)
    {
        Texture2D caster = OrbitCaster(device, shadowsEnabled: true);
        exhibit.DrawOrbitSpriteShadow(_orbitProjection, _lampPosition, caster,
            _shadowFeet, _shadowRight, _shadowSize, _shadowAnchor, _shadowUV);
    }

    internal void DrawOrbitLight(UltimaBatcher2D batcher, SkaraHybridExhibit exhibit,
        SkaraHouseModel house, SkaraHouseView houseMode, bool showRoof, bool shadowsEnabled)
    {
        if (!_orbitReady)
            return;

        batcher.FlushBatch();
        var device = batcher.GraphicsDevice;
        var oldBlend = device.BlendState;
        var oldDepth = device.DepthStencilState;
        var oldRasterizer = device.RasterizerState;
        var oldScissor = device.ScissorRectangle;
        try
        {
            Texture2D caster = OrbitCaster(device, shadowsEnabled);
            Vector2 size = caster == _emptyShadowTexture ? Vector2.One : _shadowSize;
            Vector4 uv = caster == _emptyShadowTexture ? new Vector4(0, 0, 1, 1) : _shadowUV;
            exhibit.DrawOrbitReceivers(_orbitProjection, showRoof, _lampPosition, caster,
                _shadowFeet, _shadowRight, size, _shadowAnchor, uv);
            if (house != null && houseMode != SkaraHouseView.Inactive)
                house.DrawOrbitReceivers(_orbitProjection, houseMode, _lampPosition, caster,
                    _shadowFeet, _shadowRight, size, _shadowAnchor, uv, false);
            device.RasterizerState = RasterizerState.CullNone;
            device.DepthStencilState = DepthStencilState.Default;
            device.BlendState = BlendState.Opaque;
            _effect.Projection = _orbitProjection;
            BuildLamp();
            _effect.CurrentTechnique.Passes[0].Apply();
            device.DrawUserPrimitives(PrimitiveType.TriangleList, _lampVertices, 0, _lampVertices.Length / 3);
        }
        finally
        {
            device.ScissorRectangle = oldScissor;
            device.RasterizerState = oldRasterizer;
            device.DepthStencilState = oldDepth;
            device.BlendState = oldBlend;
        }
    }

    private void BuildLamp()
    {
        const float radius = .18f;
        var top = new VertexPositionColor(_lampPosition + Vector3.Up * .25f, new Color(255, 249, 207));
        var bottom = new VertexPositionColor(_lampPosition + Vector3.Down * .25f, new Color(238, 114, 34));
        var gold = new Color(255, 190, 77);
        Span<Vector3> rim = stackalloc Vector3[] { Vector3.UnitX, Vector3.UnitZ, -Vector3.UnitX, -Vector3.UnitZ };
        for (int i = 0; i < rim.Length; i++)
        {
            var a = new VertexPositionColor(_lampPosition + rim[i] * radius, gold);
            var b = new VertexPositionColor(_lampPosition + rim[(i + 1) % rim.Length] * radius, gold);
            int offset = i * 6;
            _lampVertices[offset] = top;
            _lampVertices[offset + 1] = a;
            _lampVertices[offset + 2] = b;
            _lampVertices[offset + 3] = bottom;
            _lampVertices[offset + 4] = b;
            _lampVertices[offset + 5] = a;
        }
    }
}
