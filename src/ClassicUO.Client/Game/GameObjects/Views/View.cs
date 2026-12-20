// SPDX-License-Identifier: BSD-2-Clause

using System;
using System.Runtime.CompilerServices;
using ClassicUO.Configuration;
using ClassicUO.IO;
using ClassicUO.Assets;
using ClassicUO.Renderer;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace ClassicUO.Game.GameObjects
{
    public enum ObjectHandlesStatus
    {
        NONE,
        OPEN,
        CLOSED,
        DISPLAYING
    }

    public abstract partial class GameObject
    {
        // Constants for tile positioning and depth calculations
        private const int TILE_CENTER_OFFSET = 22;
        private const int TILE_HEIGHT_OFFSET = 44;
        private const int ART_STATIC_OFFSET = 0x4000;
        // Sub-tile depth bands live in RenderDepth. Aliases kept for readability at the call sites below.
        private const float DEPTH_RENDER_OFFSET = RenderDepth.Surface;
        private const float DEPTH_WET_BASE_OFFSET = RenderDepth.SurfaceWetBase;
        private const float DEPTH_SHADOW_OFFSET = RenderDepth.ObjectShadow;

        // Water animation caching for performance
        private static float _cachedWaterSin;
        private static float _cachedWaterCos;
        private static uint _lastWaterAnimTicks;

        public byte AlphaHue;
        public bool AllowedToDraw = true;
        public ObjectHandlesStatus ObjectHandlesStatus;
        public Rectangle FrameInfo;
        public Color? OutlineColor = null;
        protected bool IsFlipped;

        public abstract bool Draw(UltimaBatcher2D batcher, int posX, int posY, float depth);

        [MethodImpl(MethodImplOptions.AggressiveInlining)]
        public float CalculateDepthZ()
        {
            int x = X;
            int y = Y;
            int z = PriorityZ;

            // Offsets are in SCREEN coordinates
            // if (Offset.X > 0 && Offset.Y < 0)
            // {
            //     // North
            // }
            // else
            if (Offset.X > 0 && Offset.Y == 0)
            {
                // Northeast
                x++;
            }
            else if (Offset.X > 0 && Offset.Y > 0)
            {
                // East
                z += Math.Max(0, (int)Offset.Z);
                x++;
            }
            else if (Offset.X == 0 && Offset.Y > 0)
            {
                // Southeast
                x++;
                y++;
            }
            else if (Offset.X < 0 && Offset.Y > 0)
            {
                // South
                z += Math.Max(0, (int)Offset.Z);
                y++;
            }
            else if (Offset.X < 0 && Offset.Y == 0)
            {
                // Southwest
                y++;
            }
            // else if (Offset.X < 0 && Offset.Y < 0)
            // {
            //     // West
            // }
            // else if (Offset.X == 0 && Offset.Y < 0)
            // {
            //     // Northwest
            // }

            return RenderDepth.At(x + y, z);
        }

        public Rectangle GetOnScreenRectangle()
        {
            Rectangle prect = Rectangle.Empty;

            prect.X = (int)(RealScreenPosition.X - FrameInfo.X + TILE_CENTER_OFFSET + Offset.X);
            prect.Y = (int)(RealScreenPosition.Y - FrameInfo.Y + TILE_CENTER_OFFSET + (Offset.Y - Offset.Z));
            prect.Width = FrameInfo.Width;
            prect.Height = FrameInfo.Height;

            return prect;
        }

        /// <summary>
        /// Tests if the object is transparent at the given Z coordinate.
        /// Default implementation treats objects as opaque.
        /// </summary>
        /// <param name="z">The Z coordinate to test</param>
        /// <returns>True if transparent at this Z level, false otherwise</returns>
        public virtual bool TransparentTest(int z) => false;

        /// <summary>
        /// Updates cached water animation values if needed and returns the current scale.
        /// </summary>
        [MethodImpl(MethodImplOptions.AggressiveInlining)]
        private static Vector2 GetWaterAnimationScale()
        {
            if (_lastWaterAnimTicks != Time.Ticks)
            {
                _lastWaterAnimTicks = Time.Ticks;
                _cachedWaterSin = (float)Math.Sin(Time.Ticks / 1000f);
                _cachedWaterCos = (float)Math.Cos(Time.Ticks / 1000f);
            }
            return new Vector2(1.1f + _cachedWaterSin * 0.1f, 1.1f + _cachedWaterCos * 0.5f * 0.1f);
        }

        protected static void DrawStatic(
            UltimaBatcher2D batcher,
            ushort graphic,
            int x,
            int y,
            Vector3 hue,
            float depth,
            bool isWet = false,
            Color? outlineColor = null,
            SurfaceLighting surface = default
        )
        {
            ref readonly SpriteInfo artInfo = ref Client.Game.UO.Arts.GetArt(graphic);

            if (artInfo.Texture != null)
            {
                ref UOFileIndex index = ref Client.Game.UO.FileManager.Arts.File.GetValidRefEntry(graphic + ART_STATIC_OFFSET);
                index.Width = (short)((artInfo.UV.Width >> 1) - TILE_CENTER_OFFSET);
                index.Height = (short)(artInfo.UV.Height - TILE_HEIGHT_OFFSET);

                x -= index.Width;
                y -= index.Height;

                var pos = new Vector2(x, y);
                float renderDepth = depth + DEPTH_RENDER_OFFSET;

                if (isWet)
                {
                    // Draw base layer at slightly lower depth to prevent z-fighting
                    batcher.Draw(
                        artInfo.Texture,
                        pos,
                        artInfo.UV,
                        hue,
                        0f,
                        Vector2.Zero,
                        Vector2.One,
                        SpriteEffects.None,
                        depth + DEPTH_WET_BASE_OFFSET,
                        surface: surface
                    );

                    // Draw animated water layer on top
                    Vector2 scale = GetWaterAnimationScale();
                    batcher.Draw(
                        artInfo.Texture,
                        pos,
                        artInfo.UV,
                        hue,
                        0f,
                        Vector2.Zero,
                        scale,
                        SpriteEffects.None,
                        renderDepth,
                        surface: surface
                    );
                }
                else
                {
                    batcher.Draw(
                        artInfo.Texture,
                        pos,
                        artInfo.UV,
                        hue,
                        0f,
                        Vector2.Zero,
                        Vector2.One,
                        SpriteEffects.None,
                        renderDepth,
                        surface: surface
                    );
                }

                if (outlineColor.HasValue)
                {
                    Color oc = outlineColor.Value;
                    var outlineNormal = new Vector3(oc.R / 255f, oc.G / 255f, oc.B / 255f);
                    Vector3 outlineHue = ShaderHueTranslator.GetOutlineHueVector(hue.Z);

                    batcher.DrawOutlined(
                        artInfo.Texture,
                        pos,
                        artInfo.UV,
                        outlineHue,
                        outlineNormal,
                        0f,
                        Vector2.Zero,
                        Vector2.One,
                        SpriteEffects.None,
                        renderDepth - 0.001f
                    );
                }
            }
        }

        protected static void DrawGump(
            UltimaBatcher2D batcher,
            ushort graphic,
            int x,
            int y,
            Vector3 hue,
            float depth
        )
        {
            ref readonly SpriteInfo gumpInfo = ref Client.Game.UO.Gumps.GetGump(graphic);

            if (gumpInfo.Texture != null)
            {
                float renderDepth = depth + DEPTH_RENDER_OFFSET;
                batcher.Draw(
                    gumpInfo.Texture,
                    new Vector2(x, y),
                    gumpInfo.UV,
                    hue,
                    0f,
                    Vector2.Zero,
                    1f,
                    SpriteEffects.None,
                    renderDepth
                );
            }
        }

        protected static void DrawStaticRotated(
            UltimaBatcher2D batcher,
            ushort graphic,
            int x,
            int y,
            float angle,
            Vector3 hue,
            float depth,
            SurfaceLighting surface = default
        )
        {
            ref readonly SpriteInfo artInfo = ref Client.Game.UO.Arts.GetArt(graphic);

            if (artInfo.Texture != null)
            {
                ref UOFileIndex index = ref Client.Game.UO.FileManager.Arts.File.GetValidRefEntry(graphic + ART_STATIC_OFFSET);
                index.Width = (short)((artInfo.UV.Width >> 1) - TILE_CENTER_OFFSET);
                index.Height = (short)(artInfo.UV.Height - TILE_HEIGHT_OFFSET);

                float renderDepth = depth + DEPTH_RENDER_OFFSET;

                batcher.Draw(
                    artInfo.Texture,
                    new Vector2(x - index.Width, y - index.Height),
                    artInfo.UV,
                    hue,
                    angle,
                    Vector2.Zero,
                    Vector2.One,
                    SpriteEffects.None,
                    renderDepth,
                    surface: surface
                );
            }
        }

        protected int ApplyWorldMaterial(ushort graphic, string name, bool wet, bool foliage, ref Vector3 hue)
        {
            if (!Scenes.GameScene.Instance.UseWorldMaterials || hue.Y != ShaderHueTranslator.SHADER_NONE || World.Player.IsDead)
                return 0;

            var materials = Scenes.GameScene.Instance.Materials;
            int mode = materials.Resolve(this, graphic, name, wet, foliage);
            if (mode != 0)
            {
                hue.Y = mode;
                hue.X = materials.Strength(this, graphic, mode);
            }
            return mode;
        }

        private protected static void DrawStaticAnimated(
            UltimaBatcher2D batcher,
            ushort graphic,
            int x,
            int y,
            Vector3 hue,
            bool shadow,
            float depth,
            bool isWet = false,
            Color? outlineColor = null,
            Point? sampleTile = null,
            GameObject sunObject = null
        )
        {
            ref UOFileIndex index = ref Client.Game.UO.FileManager.Arts.File.GetValidRefEntry(graphic + ART_STATIC_OFFSET);

            ushort baseGraphic = graphic;
            graphic = (ushort)(graphic + index.AnimOffset);

            SpriteInfo original = Client.Game.UO.Arts.GetArt(graphic);
            bool selectionTint = sunObject != null && sunObject.Hue == 0 &&
                ReferenceEquals(SelectedObject.Object, sunObject);
            if (sampleTile != null && original.Texture != null && hue.Z == 1f &&
                (hue.Y == ShaderHueTranslator.SHADER_NONE || selectionTint) &&
                Scenes.GameScene.Instance.TryDrawStaticWorldModel(batcher, graphic,
                    new Vector2(x + TILE_CENTER_OFFSET, y + TILE_HEIGHT_OFFSET), depth + DEPTH_RENDER_OFFSET))
            {
                index.Width = (short)((original.UV.Width >> 1) - TILE_CENTER_OFFSET);
                index.Height = (short)(original.UV.Height - TILE_HEIGHT_OFFSET);
                return;
            }
            var materials = Scenes.GameScene.Instance.SkaraSample.Hd;
            bool riftEffect = hue.Y >= WorldMaterials.Rift && hue.Y <= WorldMaterials.PartialRift;
            SpriteInfo artInfo = original;
            StaticQuad quad = null;
            if (!riftEffect && sampleTile is Point tile)
            {
                if (SkaraHdMaterials.CacheGeometry && sunObject is Static placement && !isWet && !shadow &&
                    !outlineColor.HasValue && hue.Y == ShaderHueTranslator.SHADER_NONE && graphic == baseGraphic &&
                    !placement.ItemData.IsAnimated && !placement.ItemData.IsWet && !placement.ItemData.IsFoliage &&
                    !Scenes.GameScene.Instance.SkaraCameraRotated)
                    artInfo = materials.GetPlacedStatic(placement, original, graphic, tile, out quad);
                else
                    artInfo = materials.GetStatic(original, graphic, tile, sunObject?.Z ?? int.MinValue);
            }

            if (artInfo.Texture != null)
            {
                var tileOrigin = new Vector2(x, y);
                index = ref Client.Game.UO.FileManager.Arts.File.GetValidRefEntry(graphic + ART_STATIC_OFFSET);
                index.Width = (short)((original.UV.Width >> 1) - TILE_CENTER_OFFSET);
                index.Height = (short)(original.UV.Height - TILE_HEIGHT_OFFSET);

                x -= index.Width;
                y -= index.Height;

                var pos = new Vector2(x, y);
                float renderDepth = depth + DEPTH_RENDER_OFFSET;
                var logicalScale = new Vector2((float)original.UV.Width / artInfo.UV.Width,
                    (float)original.UV.Height / artInfo.UV.Height);

                var scene = Scenes.GameScene.Instance;
                var preview = scene.LightingPreview;
                SurfaceLighting surface = default;
                if (sunObject != null && !riftEffect)
                {
                    ref var tileData = ref Client.Game.UO.FileManager.TileData.StaticData[baseGraphic];
                    if (preview.OverrideTime)
                        scene.QueueStaticSunShadow(sunObject, graphic, tileData, original, pos, tileOrigin, shadow);
                    if (hue.Y != ShaderHueTranslator.SHADER_SPECTRAL)
                        surface = scene.SpriteLighting(sunObject, graphic, tileData, artInfo, tileOrigin.Y + TILE_HEIGHT_OFFSET);
                }

                if (!preview.OverrideTime && shadow)
                {
                    batcher.DrawShadow(original.Texture, pos, original.UV, false, depth + DEPTH_SHADOW_OFFSET);
                }

                // Keep model selection, sprite lighting and shadow submission above,
                // and the caller's AddLight below, even for fully offscreen art.
                if (sunObject is Static && !isWet && !riftEffect && !outlineColor.HasValue &&
                    scene.SpriteBounds.Outside(x, y, x + original.UV.Width, y + original.UV.Height))
                    return;

                if (quad != null && batcher.TryDrawStatic(artInfo.Texture, quad, pos, hue, renderDepth,
                    materials.FarBlend(artInfo), surface))
                {
                    if (ClassicUO.Utility.Profiler.Enabled)
                    {
                        ClassicUO.Utility.Profiler.Count("StaticQuads");
                        var bounds = quad.Corners;
                        if (bounds.Z - bounds.X < original.UV.Width || bounds.W - bounds.Y < original.UV.Height)
                            ClassicUO.Utility.Profiler.Count("CroppedQuads");
                    }
                    return;
                }

                if (riftEffect)
                {
                    // Local coordinates and logical dimensions for sampling inside this animation frame.
                    var bounds = new Vector3(pos.X, pos.Y, artInfo.UV.Width * 4096 + artInfo.UV.Height);
                    batcher.DrawOutlined(artInfo.Texture, pos, artInfo.UV, hue, bounds, 0f, Vector2.Zero, Vector2.One, SpriteEffects.None, renderDepth);
                }
                else if (isWet)
                {
                    // Draw base layer at slightly lower depth to prevent z-fighting
                    batcher.Draw(
                        artInfo.Texture,
                        pos,
                        artInfo.UV,
                        hue,
                        0f,
                        Vector2.Zero,
                        logicalScale,
                        SpriteEffects.None,
                        depth + DEPTH_WET_BASE_OFFSET,
                        surface: surface
                    );

                    // Draw animated water layer on top
                    Vector2 scale = GetWaterAnimationScale() * logicalScale;
                    batcher.Draw(
                        artInfo.Texture,
                        pos,
                        artInfo.UV,
                        hue,
                        0f,
                        Vector2.Zero,
                        scale,
                        SpriteEffects.None,
                        renderDepth,
                        surface: surface
                    );
                }
                else
                {
                    batcher.Draw(
                        artInfo.Texture,
                        pos,
                        artInfo.UV,
                        hue,
                        0f,
                        Vector2.Zero,
                        logicalScale,
                        SpriteEffects.None,
                        renderDepth,
                        materials.FarBlend(artInfo),
                        surface
                    );
                }

                if (outlineColor.HasValue)
                {
                    Color oc = outlineColor.Value;
                    var outlineNormal = new Vector3(oc.R / 255f, oc.G / 255f, oc.B / 255f);
                    Vector3 outlineHue = ShaderHueTranslator.GetOutlineHueVector(hue.Z);

                    batcher.DrawOutlined(
                        original.Texture,
                        pos,
                        original.UV,
                        outlineHue,
                        outlineNormal,
                        0f,
                        Vector2.Zero,
                        Vector2.One,
                        SpriteEffects.None,
                        renderDepth - 0.001f
                    );
                }
            }
        }
    }
}
