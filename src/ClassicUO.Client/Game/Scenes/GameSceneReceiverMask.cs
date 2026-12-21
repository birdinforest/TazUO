// SPDX-License-Identifier: BSD-2-Clause
using System;
using ClassicUO.Game.GameObjects;
using ClassicUO.Renderer;
using Microsoft.Xna.Framework;

namespace ClassicUO.Game.Scenes;

public partial class GameScene
{
    // Stencil bits are consumed by the sun pass. Retain the ordered pass's
    // inputs only: neither old stencil values nor old lighting may be reused.
    private static readonly bool CacheReceivers =
        Environment.GetEnvironmentVariable("TAZUO_RECEIVER_MASK") == "1";
    private Receiver[] _receivers;
    private object _receiverAtlas;
    private WorldSpriteBounds _receiverBounds;
    private int _receiverHits;

    internal readonly record struct ReceiverKey(ushort X, ushort Y, ushort Graphic, short Priority)
    {
        internal int Slot => (Y & 127) * 128 + (X & 127);
    }

    private readonly record struct Receiver(ReceiverKey Key, SkaraHdMaterials.LandCommand Command,
        float Depth, Point Screen, bool Outside);

    private void BeginReceiverMask()
    {
        var generation = SkaraSample.Hd.ReceiverGeneration;
        if (_receivers == null)
            _receivers = new Receiver[128 * 128];
        else if (_receiverAtlas != generation || !_receiverBounds.Equals(SpriteBounds))
            Array.Clear(_receivers);
        _receiverBounds = SpriteBounds;
        _receiverAtlas = generation;
    }

    private bool TryReplayReceiver(UltimaBatcher2D batcher, Land land, out bool drawn)
    {
        drawn = false;
        var hd = SkaraSample.Hd;
        if (!hd.CanShareCommand(land.X, land.Y)) return false;
        var p = land.RealScreenPosition;
        var key = new ReceiverKey(land.X, land.Y, land.Graphic, land.PriorityZ);
        ref var entry = ref _receivers[key.Slot];
        if (entry.Key != key || entry.Command == null || entry.Command.Sprite.Texture.IsDisposed)
        {
            var command = hd.FlatCommand(land, _materials, out bool hit);
            if (command == null) return false;
            if (hit) ++_landCommandHits;
            var next = new Receiver(key, command, land.CalculateDepthZ(), p,
                SpriteBounds.Outside(p.X, p.Y, p.X + 44, p.Y + 44));
            if (!command.Retry) entry = next;
            else return SubmitReceiver(batcher, land, next, out drawn);
        }
        else
        {
            if (entry.Screen != p)
                entry = entry with { Screen = p, Outside = SpriteBounds.Outside(p.X, p.Y, p.X + 44, p.Y + 44) };
            ++_receiverHits;
            ++_landCommandHits;
        }
        return SubmitReceiver(batcher, land, entry, out drawn);
    }

    private bool SubmitReceiver(UltimaBatcher2D batcher, Land land, in Receiver entry, out bool drawn)
    {
        drawn = !entry.Outside;
        if (drawn)
            AppendFlat(batcher, land, entry.Command, new Vector2(entry.Screen.X, entry.Screen.Y), entry.Depth);
        return true;
    }
}
