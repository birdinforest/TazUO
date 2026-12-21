// SPDX-License-Identifier: BSD-2-Clause

using ClassicUO.Renderer;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using System;
using ClassicUO.Game.Managers.SpellVisualRange;
using ClassicUO.Game.SkaraHybridLab;

namespace ClassicUO.Game.GameObjects
{
    public sealed partial class Land
    {
        // Land sits below statics within a tile cell so ground decals/effects can be layered between them.
        private const float LAND_DEPTH_OFFSET = RenderDepth.Land;
        private const int Z_TO_PIXEL_MULTIPLIER = 4;

        private static float _cachedWaterSin;
        private static float _cachedWaterCos;
        private static uint _lastWaterAnimTicks;

        public override bool Draw(UltimaBatcher2D batcher, int posX, int posY, float depth)
        {
            if (!AllowedToDraw || IsDestroyed)
            {
                return false;
            }

            ushort hue = Hue;
            bool isSelected = SelectedObject.Object == this;

            if (isSelected && _profile.HighlightGameObjects)
            {
                hue = Constants.HIGHLIGHT_CURRENT_OBJECT_HUE;
            }
            else if (
                _profile.NoColorObjectsOutOfRange
                && Distance > World.ClientViewRange
            )
            {
                hue = Constants.OUT_RANGE_COLOR;
            }
            else if (World.Player != null && World.Player.IsDead && _profile.EnableBlackWhiteEffect)
            {
                hue = Constants.DEAD_RANGE_COLOR;
            }

            if (isSelected)
            {
                SpellVisualRangeManager.Instance.LastCursorTileLoc = new Vector2(X, Y);
            }

            if (SpellVisualRangeManager.Instance.IsTargetingAfterCasting())
            {
                hue = SpellVisualRangeManager.Instance.ProcessHueForTile(hue, this);
            }

            if (_profile.DisplayRadius && Distance == _profile.DisplayRadiusDistance)
            {
                hue = _profile.DisplayRadiusHue;
            }


            Vector3 hueVec;
            hueVec.Z = 1f;

            if (hue != 0)
            {
                hueVec.X = hue - 1;
                hueVec.Y = IsStretched
                    ? ShaderHueTranslator.SHADER_LAND_HUED
                    : ShaderHueTranslator.SHADER_HUED;
            }
            else
            {
                hueVec.X = 0;
                hueVec.Y = IsStretched
                    ? ShaderHueTranslator.SHADER_LAND
                    : ShaderHueTranslator.SHADER_NONE;
            }

            var scene = Scenes.GameScene.Instance;
            bool geometricDepth = scene.UsesSkaraTerrainDepth(this);
            if (!IsStretched && hue == 0 && !geometricDepth &&
                scene.TryDrawShadowLand(batcher, this, posX, posY, depth, out bool drawn))
                return drawn;

            bool enhancedWater = false;
            if (scene.UseWorldMaterials && hue == 0 && !World.Player.IsDead)
            {
                var materials = scene.Materials;
                int mode = materials.Resolve(this, Graphic, TileData.Name, TileData.IsWet, false);
                if (mode != 0)
                {
                    enhancedWater = mode == WorldMaterials.Water;
                    hueVec.X = materials.Strength(this, Graphic, mode);
                    hueVec.Y = mode + (IsStretched ? WorldMaterials.SlopeOffset : 0);
                }
            }
            // Keep atlas insertion order even for offscreen tiles. Moving the HD
            // lookup past culling changes UV rounding on visible neighbours.
            var sample = scene.SkaraSample;
            if (IsStretched)
            {
                posY += Z * Z_TO_PIXEL_MULTIPLIER;

                SpriteInfo texmapInfo = Client.Game.UO.Texmaps.GetTexmap(
                    Client.Game.UO.FileManager.TileData.LandData[Graphic].TexID
                );

                if (texmapInfo.Texture != null)
                {
                    var originalTexmap = texmapInfo.Texture;
                    if (hue == 0)
                        texmapInfo = sample.Hd.GetLand(texmapInfo, this, true);
                    var preview = scene.LightingPreview;
                    var top = NormalTop;
                    var right = NormalRight;
                    var left = NormalLeft;
                    var bottom = NormalBottom;
                    var surface = scene.LandLighting(this, texmapInfo, true);
                    // Classic grass TexMaps are brighter than land art to compensate for
                    // get_light(). Surface lighting bypasses that attenuation, even on
                    // level tiles marked stretched because a neighbouring corner slopes.
                    bool projectedGrass = false;
                    if (UseOriginalGrassArt(Graphic, TileData.TexID, surface.Roughness,
                        texmapInfo.Texture != originalTexmap))
                    {
                        ref readonly var grass = ref Client.Game.UO.Arts.GetLand(Graphic);
                        if (grass.Texture != null && grass.UV.Width == 44 && grass.UV.Height == 44)
                        {
                            texmapInfo = grass;
                            projectedGrass = true;
                        }
                    }

                    // Bound all four projected corners, including steep slopes.
                    int rightY = 22 - YOffsets.Right, leftY = 22 - YOffsets.Left;
                    int topY = -YOffsets.Top, bottomY = 44 - YOffsets.Bottom;
                    if (scene.SpriteBounds.Outside(posX,
                        posY + Math.Min(Math.Min(topY, bottomY), Math.Min(leftY, rightY)), posX + 44,
                        posY + Math.Max(Math.Max(topY, bottomY), Math.Max(leftY, rightY))))
                        return false;

                    if (surface.Roughness > 0)
                    {
                        top = ToMapNormal(top);
                        right = ToMapNormal(right);
                        left = ToMapNormal(left);
                        bottom = ToMapNormal(bottom);
                    }
                    else if (preview.OverrideTime)
                    {
                        top = Vector3.Transform(top, preview.TerrainNormalRotation);
                        right = Vector3.Transform(right, preview.TerrainNormalRotation);
                        left = Vector3.Transform(left, preview.TerrainNormalRotation);
                        bottom = Vector3.Transform(bottom, preview.TerrainNormalRotation);
                    }

                    batcher.DrawStretchedLand(
                        texmapInfo.Texture,
                        new Vector2(posX, posY),
                        texmapInfo.UV,
                        ref YOffsets,
                        ref top,
                        ref right,
                        ref left,
                        ref bottom,
                        hueVec,
                        depth + LAND_DEPTH_OFFSET,
                        sample.Hd.FarBlend(texmapInfo),
                        surface,
                        flatArtScale: null,
                        vertexDepths: geometricDepth
                            ? LabLayout.TerrainCornerDepths(X, Y, Z,
                                YOffsets.Right / (float)Z_TO_PIXEL_MULTIPLIER,
                                YOffsets.Left / (float)Z_TO_PIXEL_MULTIPLIER,
                                YOffsets.Bottom / (float)Z_TO_PIXEL_MULTIPLIER)
                            : null,
                        projectedSlope: projectedGrass
                    );
                }
                else
                {
                    DrawStatic(
                        batcher,
                        Graphic,
                        posX,
                        posY,
                        hueVec,
                        depth,
                        !enhancedWater && _profile.AnimatedWaterEffect && TileData.IsWet,
                        surface: scene.LandLighting(this, default, false)
                    );
                }
            }
            else
            {
                SpriteInfo original = Client.Game.UO.Arts.GetLand(Graphic);
                SpriteInfo artInfo = hue == 0 ? sample.Hd.GetLand(original, this, false) : original;
                // Animated water can grow from its top-left anchor by up to 20%.
                float extent = _profile.AnimatedWaterEffect && TileData.IsWet ? 1.2f : 1f;
                if (scene.SpriteBounds.Outside(posX, posY, posX + original.UV.Width * extent,
                    posY + original.UV.Height * extent))
                    return false;

                if (artInfo.Texture != null)
                {
                    var surface = scene.LandLighting(this, artInfo, false);
                    var pos = new Vector2(posX, posY);
                    Vector2 scale = Vector2.One;
                    float renderDepth = depth + LAND_DEPTH_OFFSET;
                    float farBlend = sample.Hd.FarBlend(artInfo);
                    Vector4? depths = geometricDepth ? LabLayout.TerrainCornerDepths(X, Y, Z, Z, Z, Z) : null;

                    if (!enhancedWater && _profile.AnimatedWaterEffect && TileData.IsWet)
                    {
                        // Draw base water layer for depth effect
                        DrawFlatLand();

                        // Cache trig calculations per frame to avoid repeated expensive operations
                        if (_lastWaterAnimTicks != Time.Ticks)
                        {
                            _lastWaterAnimTicks = Time.Ticks;
                            _cachedWaterSin = (float)Math.Sin(Time.Ticks / 1000f);
                            _cachedWaterCos = (float)Math.Cos(Time.Ticks / 1000f);
                        }

                        // Calculate animated scale for water surface layer
                        scale *= new Vector2(1.1f + _cachedWaterSin * 0.1f, 1.1f + _cachedWaterCos * 0.5f * 0.1f);
                    }

                    DrawFlatLand();

                    void DrawFlatLand()
                    {
                        if (artInfo.Texture != original.Texture)
                        {
                            var offsets = default(UltimaBatcher2D.YOffsets);
                            var up = Vector3.UnitZ;
                            batcher.DrawStretchedLand(artInfo.Texture, pos, artInfo.UV, ref offsets,
                                ref up, ref up, ref up, ref up, hueVec, renderDepth, farBlend, surface, scale, depths);
                        }
                        else
                        {
                            batcher.Draw(artInfo.Texture, pos, artInfo.UV, hueVec, 0f, Vector2.Zero, scale,
                                SpriteEffects.None, renderDepth, farBlend, surface,
                                depths is Vector4 diamond ? new Vector4(diamond.X, diamond.X, diamond.W, diamond.W) : null);
                        }
                    }
                }
            }

            return true;
        }

        internal static bool UseOriginalGrassArt(ushort graphic, ushort texId, float roughness, bool hasHdSlope) =>
            !hasHdSlope && roughness > 0 && graphic is >= 3 and <= 6 && texId == graphic;

        private static Vector3 ToMapNormal(Vector3 n) =>
            new((n.X + n.Y) * .70710678f, (n.Y - n.X) * .70710678f, n.Z);

        public override bool CheckMouseSelection()
        {
            if (IsStretched)
            {
                return SelectedObject.IsPointInStretchedLand(
                    ref YOffsets,
                    RealScreenPosition.X,
                    RealScreenPosition.Y + (Z * Z_TO_PIXEL_MULTIPLIER)
                );
            }

            return SelectedObject.IsPointInLand(RealScreenPosition.X, RealScreenPosition.Y);
        }
    }
}
