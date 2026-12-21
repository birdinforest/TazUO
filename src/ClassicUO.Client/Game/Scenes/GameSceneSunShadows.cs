using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using ClassicUO.Assets;
using ClassicUO.Configuration;
using ClassicUO.Game.Data;
using ClassicUO.Game.GameObjects;
using ClassicUO.Renderer;
using Microsoft.Xna.Framework;

namespace ClassicUO.Game.Scenes;

public partial class GameScene
{
    private readonly record struct BuildingColumn(Vector2 Ground, int GroundZ, int TopZ);
    private readonly Dictionary<LightCell, BuildingColumn> _buildingShadowColumns = new();
    private static readonly bool CullShadowFaces = Environment.GetEnvironmentVariable("TAZUO_SHADOW_OCCLUSION") != "0";
    private int _hiddenFaces, _coveredFaces;
    private bool _collectSunShadows;

    private readonly ShadowCoverage[] _coverage = new ShadowCoverage[ShadowCoverage.Slots];

    private static readonly bool CacheSunShadows = Environment.GetEnvironmentVariable("TAZUO_SHADOW_CACHE") != "0";

    private int ShadowGroundZ(GameObject obj) => CacheSunShadows
        ? _world.Map.GetShadowGroundZ(obj.X, obj.Y)
        : _world.Map.GetTileZ(obj.X, obj.Y);

    // A caster can be outside the view while its shadow still reaches the
    // viewport. Test the whole swept footprint, including the far end.
    internal static bool ShadowOutside(in WorldSpriteBounds bounds, Vector2 origin, Vector2 extent, Vector2 delta) =>
        bounds.Outside(origin.X - extent.X + Math.Min(0f, delta.X),
            origin.Y - extent.Y + Math.Min(0f, delta.Y),
            origin.X + extent.X + Math.Max(0f, delta.X),
            origin.Y + extent.Y + Math.Max(0f, delta.Y));

    private static bool IsStructure(in StaticTiles data) =>
        data.IsRoof || data.IsWall && (data.IsNoShoot || data.IsImpassable) && data.Height >= 12;

    private static bool IsTreeTrunk(ushort graphic, in StaticTiles data) =>
        !data.IsFoliage && (StaticFilters.IsTree(graphic, out _) || NamedTrunk(data.Name));

    private static bool NamedTrunk(string name) =>
        string.Equals(name, "tree", StringComparison.OrdinalIgnoreCase) ||
        name?.EndsWith(" tree", StringComparison.OrdinalIgnoreCase) == true ||
        name?.EndsWith(" trunk", StringComparison.OrdinalIgnoreCase) == true;

    internal void QueueStaticSunShadow(GameObject obj, ushort graphic, in StaticTiles data,
        SpriteInfo art, Vector2 sprite, Vector2 tileOrigin, bool legacyCaster)
    {
        var preview = LightingPreview;
        if (!_collectSunShadows || preview.ShadowOpacity <= 0 || !ProfileManager.CurrentProfile.ShadowsStatics ||
            data.IsWet || data.IsInternal ||
            data.IsTranslucent || obj.AlphaHue == 0 || art.Texture == null)
            return;

        CollectCaster(preview, obj, graphic, data, art, sprite, tileOrigin, legacyCaster);
    }

    private void CollectCaster(LightingPreview preview, GameObject obj, ushort graphic, in StaticTiles data,
        SpriteInfo art, Vector2 sprite, Vector2 tileOrigin, bool legacyCaster)
    {
        if (IsStructure(data))
        {
            var tile = new LightCell(obj.X, obj.Y);
            int top = obj.Z + Math.Max(1, (int)data.Height);
            // Keep the highest *visible* roof or wall per cell each frame.
            // House changes and roof hiding can change the winner at any time.
            ref var column = ref CollectionsMarshal.GetValueRefOrAddDefault(_buildingShadowColumns, tile, out bool found);
            if (found)
            {
                if (top > column.TopZ)
                    column = column with { TopZ = top };
            }
            else
            {
                int groundZ = ShadowGroundZ(obj);
                if (groundZ <= -125) groundZ = obj.Z;
                var ground = tileOrigin + new Vector2(22, 22 + (obj.Z - groundZ) * 4);
                column = new BuildingColumn(ground, groundZ, top);
            }
            return;
        }

        CasterShape shape = null;
        if (IncrementalShadows && obj is Static && graphic == obj.Graphic &&
            !data.IsAnimated && !data.IsFoliage && !SkaraCameraRotated)
            shape = _casterShapes[graphic] ??= new CasterShape(data.Name);

        bool trunk = shape == null ? IsTreeTrunk(graphic, data)
            : StaticFilters.IsTree(graphic, out _) || shape.IsTrunk(data.Name);
        if (data.IsTransparent || !trunk && !legacyCaster && !data.IsFoliage && !data.IsContainer && data.Height < 3)
            return;

        // The atlas rectangle includes transparent padding. Crop to the art
        // so padding below a trunk does not push its shadow away from the root.
        Rectangle bounds = ShadowArtBounds(graphic, art);
        var source = new Rectangle(art.UV.X + bounds.X, art.UV.Y + bounds.Y, bounds.Width, bounds.Height);
        Vector2 topLeft = sprite + new Vector2(bounds.X, bounds.Y);
        float rootY = sprite.Y + bounds.Bottom;
        if (data.IsFoliage && TryGetTreeRootY(obj, graphic, tileOrigin, out float sharedRoot))
            rootY = sharedRoot;
        else if (!trunk && !data.IsFoliage && graphic != Constants.TREE_REPLACE_GRAPHIC)
        {
            int ground = ShadowGroundZ(obj);
            if (ground > -125)
                rootY += Math.Max(0, obj.Z - ground) * 4;
        }

        Vector2 direction = preview.GetShadowTop(1);
        bool hit = false;
        var projection = shape == null
            ? LightingPreview.ProjectStaticShadow(topLeft, bounds.Width, bounds.Height, rootY, direction)
            : shape.Project(topLeft, bounds.Width, bounds.Height, rootY, direction, out hit);
        if (hit) ++_shadowCasterHits;
        var halfWidth = projection.Right * .5f;
        if (CacheSunShadows && ShadowOutside(SpriteBounds, projection.Origin + halfWidth, halfWidth, projection.Top))
            return;
        _projectedShadows.Add(new(art.Texture, source, projection.Origin, false, projection.Top,
            preview.ShadowOpacity, 1f, projection.Origin.Y, projection.Right));
    }

    private static Rectangle ShadowArtBounds(ushort graphic, SpriteInfo art)
    {
        var bounds = Client.Game.UO.Arts.GetRealArtBounds(graphic);
        return bounds.Width > 0 && bounds.Height > 0
            ? new Rectangle(bounds.X, bounds.Y, bounds.Width + 1, bounds.Height + 1)
            : new Rectangle(0, 0, art.UV.Width, art.UV.Height);
    }

    private bool TryGetTreeRootY(GameObject canopy, ushort graphic, Vector2 tileOrigin, out float rootY)
    {
        // Split tree art places the leaf graphic immediately after its trunk
        // graphic. Select the matching trunk in the same map cell and level.
        for (GameObject candidate = _world.Map.GetTile(canopy.X, canopy.Y, false);
            candidate != null; candidate = candidate.TNext)
        {
            if (candidate.IsDestroyed || candidate.Z != canopy.Z || candidate.Graphic + 1 != graphic)
                continue;
            if (candidate is not (Static or Multi or Item))
                continue;
            var data = Client.Game.UO.FileManager.TileData.StaticData[candidate.Graphic];
            if (!IsTreeTrunk(candidate.Graphic, data)) continue;

            var art = Client.Game.UO.Arts.GetArt(candidate.Graphic);
            if (art.Texture == null) continue;
            var bounds = ShadowArtBounds(candidate.Graphic, art);
            rootY = tileOrigin.Y + 44 - art.UV.Height + bounds.Bottom;
            return true;
        }
        rootY = 0;
        return false;
    }

    private void DrawSunShadows(UltimaBatcher2D batcher, LightingPreview preview = null)
    {
        preview ??= LightingPreview;
        if (_projectedShadows.Count == 0 && _buildingShadowColumns.Count == 0) return;
        batcher.SetStencil(_drawGroundShadow);

        // The first opaque silhouette consumes this pixel's ground mask.
        // Prioritize the stronger contact shadow during very low sunlight.
        float sunOpacity = preview.ShadowOpacity;
        foreach (var shadow in _projectedShadows)
            if (shadow.Opacity > sunOpacity)
                DrawProjected(shadow);

        bool cullFaces = CullShadowFaces && !SkaraCameraRotated && _skaraExhibit == null &&
            _buildingShadowColumns.Count > 0 && sunOpacity > 0;
        if (cullFaces) Array.Clear(_coverage);
        if (_buildingShadowColumns.Count > 0)
        {
            var white = SolidColorTextureCache.GetTexture(Color.White);
            var pixel = new Rectangle(0, 0, 1, 1);
            Span<SunShadowQuad> quads = stackalloc SunShadowQuad[4];
            foreach (var column in _buildingShadowColumns.Values)
            {
                int height = column.TopZ - column.GroundZ;
                if (height <= 0) continue;
                Vector2 delta = preview.ShadowPerPixel * (height * 4);
                if (CacheSunShadows && ShadowOutside(SpriteBounds, column.Ground, new Vector2(22, 22), delta))
                    continue;
                if (IncrementalShadows && height < _columnShapes.Length && !SkaraCameraRotated)
                {
                    var shape = _columnShapes[height] ??= new ColumnShape();
                    var corner = column.Ground - new Vector2(0, 22);
                    var local = shape.Get(delta, out bool hit);
                    if (hit) ++_shadowColumnHits;
                    for (int i = 0; i < local.Length; i++)
                    {
                        ref readonly var quad = ref local[i];
                        var position = corner + quad.Origin;
                        if (cullFaces)
                        {
                            var center = position + (quad.Right + quad.Top) * .5f;
                            var half = new Vector2(Math.Abs(quad.Right.X) + Math.Abs(quad.Top.X),
                                Math.Abs(quad.Right.Y) + Math.Abs(quad.Top.Y)) * .5f;
                            if (SpriteBounds.Outside(center.X - half.X, center.Y - half.Y, center.X + half.X, center.Y + half.Y))
                            {
                                ++_hiddenFaces;
                                continue;
                            }
                            if (i == 3 && ShadowCoverage.Contains(_coverage, position, quad.Right, quad.Top))
                            {
                                ++_coveredFaces;
                                ++_hiddenFaces;
                                continue;
                            }
                        }
                        batcher.DrawShadow(white, position, pixel, false, 0,
                            quad.Top, sunOpacity, 1f, position.Y, quad.Right);
                        if (cullFaces && i == 2) ShadowCoverage.Record(_coverage, position, delta);
                    }
                    continue;
                }
                LightingPreview.ProjectBuildingColumn(column.Ground, delta, quads);
                foreach (var quad in quads)
                    batcher.DrawShadow(white, quad.Origin, pixel, false, 0,
                        quad.Top, sunOpacity, 1f, quad.Origin.Y, quad.Right);
            }
        }

        foreach (var shadow in _projectedShadows)
            if (shadow.Opacity <= sunOpacity)
            {
                // A previous white face consumed every covered stencil pixel.
                if (cullFaces && shadow.Right is Vector2 right && ShadowCoverage.Contains(_coverage,
                    new Vector2(shadow.Position.X, shadow.GroundY), right, shadow.Top))
                {
                    ++_coveredFaces;
                    ++_hiddenFaces;
                    continue;
                }
                DrawProjected(shadow);
            }

        _buildingShadowColumns.Clear();
        _projectedShadows.Clear();

        void DrawProjected(ProjectedShadow shadow) =>
            batcher.DrawShadow(shadow.Texture, shadow.Position, shadow.Source, shadow.Flip, 0,
                shadow.Top, shadow.Opacity, shadow.Scale, shadow.GroundY, shadow.Right);
    }
}
