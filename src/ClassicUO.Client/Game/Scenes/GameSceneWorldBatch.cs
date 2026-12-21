// SPDX-License-Identifier: BSD-2-Clause
using System;
using ClassicUO.Configuration;
using ClassicUO.Game.GameObjects;
using ClassicUO.Game.Managers.SpellVisualRange;
using ClassicUO.Game.SkaraHybridLab;
using ClassicUO.Renderer;
using Microsoft.Xna.Framework;

namespace ClassicUO.Game.Scenes;

public partial class GameScene
{
    private static readonly bool BatchWorld = Environment.GetEnvironmentVariable("TAZUO_WORLD_BATCH") != "0";
    private int _batchStatics, _batchLands;

    // Keep the same batch across intervening legacy draws. The batcher owns
    // the cursor and the texture pages, including any flush in a fallback.
    private bool TryReserveWorldBatch(UltimaBatcher2D batcher, int count)
    {
        var profile = ProfileManager.CurrentProfile;
        return BatchWorld && count > 0 && CacheStaticCommands && CacheShadowLand &&
            SkaraHdMaterials.CacheGeometry && _surfaceLighting && UseWorldMaterials &&
            _materials.Dry && !WorldModelsActive && !WorldComparisonActive &&
            !SkaraCameraRotated && !SkaraGroundOnly && _skaraExhibit == null &&
            !profile.DisplayRadius && !profile.NoColorObjectsOutOfRange &&
            !SpellVisualRangeManager.Instance.IsTargetingAfterCasting() &&
            !SkaraHouseModel.Near(_world.MapIndex, _world.Player.X, _world.Player.Y, _world.ClientViewRange) &&
            batcher.TryReserveWorldBatch(count);
    }

    internal static bool PlainWorldObject(GameObject obj, object selected) =>
        obj != selected && obj.AllowedToDraw && !obj.IsDestroyed && obj.Hue == 0 &&
        obj.AlphaHue == byte.MaxValue && !obj.OutlineColor.HasValue;

    private bool TryAppendWorldObject(UltimaBatcher2D batcher, GameObject obj, out bool drawn)
    {
        drawn = false;
        if (obj.Z > _maxGroundZ || !PlainWorldObject(obj, SelectedObject.Object)) return false;

        var pos = obj.RealScreenPosition;
        if (obj is Land land)
        {
            if (land.IsStretched || land.TileData.IsWet) return false;
            if (CacheReceivers && _collectSunShadows && _landDestination == _shadowLand && land.Offset == Vector3.Zero)
                return TryReplayReceiver(batcher, land, out drawn);
            return DrawFlatCommand(batcher, land, pos.X, pos.Y, land.CalculateDepthZ(), true, out drawn);
        }

        // First use goes through Static.Draw. Only replay a command already
        // classified by that path, and never bypass a seasonal emitter.
        if (obj is not Static tile || tile.EmitsStaticLight || _staticCommands[tile.Graphic] == null ||
            !SkaraSample.Hd.CanShareCommand(tile.X, tile.Y)) return false;
        drawn = DrawStaticCommand(batcher, tile, pos.X, pos.Y, Vector3.UnitZ, tile.PlacementDepth(), true);
        return drawn;
    }
}
