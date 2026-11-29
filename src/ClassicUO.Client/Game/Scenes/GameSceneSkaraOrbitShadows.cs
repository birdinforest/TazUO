// SPDX-License-Identifier: BSD-2-Clause

using System;
using System.Collections.Generic;
using ClassicUO.Configuration;
using ClassicUO.Game.GameObjects;
using ClassicUO.Renderer;
using ClassicUO.Utility.Logging;
using Microsoft.Xna.Framework.Graphics;

namespace ClassicUO.Game.Scenes;

public partial class GameScene
{
    private const int OrbitReceiverBit = 2;
    private static readonly Dictionary<(DepthStencilState, bool), DepthStencilState> OrbitReceiverStates = new();
    private static readonly DepthStencilState OrbitReceiverRead = new()
    {
        DepthBufferEnable = false,
        DepthBufferWriteEnable = false,
        StencilEnable = true,
        StencilMask = OrbitReceiverBit,
        StencilWriteMask = 0,
        ReferenceStencil = OrbitReceiverBit,
        StencilFunction = CompareFunction.Equal
    };

    private bool MarkSkaraShadowReceivers => _skaraSpriteLamp.W != 0 && !SkaraGroundOnly &&
        ProfileManager.CurrentProfile.ShadowsEnabled;

    private DepthStencilState SkaraReceiverStencil(DepthStencilState stencil, GameObject obj)
    {
        // Rugs and the boards beneath them can differ by a small Z offset.
        // Both belong to the same visible floor. Other floors and objects clear the mask.
        bool receiver = Math.Abs(obj.Z - _world.Player.Z) <= 2 &&
            HasSkaraSpriteLight(obj) && IsSkaraGroundSprite(obj);
        if (!OrbitReceiverStates.TryGetValue((stencil, receiver), out var state))
        {
            state = new DepthStencilState
            {
                DepthBufferEnable = stencil.DepthBufferEnable,
                DepthBufferWriteEnable = stencil.DepthBufferWriteEnable,
                DepthBufferFunction = stencil.DepthBufferFunction,
                StencilEnable = true,
                StencilWriteMask = OrbitReceiverBit | (stencil.StencilEnable ? 1 : 0),
                ReferenceStencil = (receiver ? OrbitReceiverBit : 0) |
                    (stencil.StencilEnable && stencil.StencilPass == StencilOperation.Replace ? stencil.ReferenceStencil : 0),
                StencilPass = StencilOperation.Replace
            };
            OrbitReceiverStates.Add((stencil, receiver), state);
        }
        return state;
    }

    private void SetSkaraReceiverStencil(UltimaBatcher2D batcher, DepthStencilState stencil, GameObject obj,
        ref DepthStencilState current)
    {
        var state = SkaraReceiverStencil(stencil, obj);
        if (current != state)
            batcher.SetStencil(current = state);
    }

    private void DrawSkaraNativeOrbitShadow(UltimaBatcher2D batcher)
    {
        if (!MarkSkaraShadowReceivers || _skaraLamp?.HasOrbitShadow != true)
            return;

        batcher.FlushBatch();
        var device = batcher.GraphicsDevice;
        var oldStencil = device.DepthStencilState;
        var oldBlend = device.BlendState;
        var oldRasterizer = device.RasterizerState;
        try
        {
            device.DepthStencilState = OrbitReceiverRead;
            device.BlendState = BlendState.AlphaBlend;
            device.RasterizerState = RasterizerState.CullNone;
            _skaraLamp.DrawNativeShadow(device, _skaraExhibit);
        }
        catch (Exception error)
        {
            Log.Error($"Skara 2D orbit shadow unavailable: {error}");
            _skaraLamp.DisableOrbitLight();
        }
        finally
        {
            device.DepthStencilState = oldStencil;
            device.BlendState = oldBlend;
            device.RasterizerState = oldRasterizer;
        }
    }
}
