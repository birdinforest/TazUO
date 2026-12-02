// SPDX-License-Identifier: BSD-2-Clause

using System;
using ClassicUO.Game.UI.Controls;
using ClassicUO.Game.UI.Gumps;
using Microsoft.Xna.Framework;

namespace ClassicUO.Game.SkaraHybridLab;

internal sealed class SkaraCameraGump : Gump
{
    internal const int ToolbarWidth = 310;
    internal const int ClassicButton = 0, SwingButton = 1, ProjectionButton = 2;
    internal const int OrbitLightButton = 4, GroundOnlyButton = 5;
    internal const int OrbitDistanceBase = 1000, OrbitHeightBase = 2000;
    internal const float DefaultYaw = MathHelper.PiOver4;
    internal const float DefaultPitch = .60f;
    private readonly Action<int> _change;
    private readonly NiceButton _projection;
    private readonly NiceButton _orbitLight, _groundOnly;

    internal SkaraCameraGump(World world, Action<int> change) : base(world, 0, 0)
    {
        _change = change;
        string[] captions = { "Classic", "Preview Swing", "View: Orthographic" };
        int[] widths = { 58, 108, 132 };
        for (int i = 0, x = 0; i < captions.Length; i++)
        {
            int width = widths[i];
            var button = new NiceButton(x, 0, width - 2, 24, ButtonAction.Activate, captions[i])
            {
                ButtonParameter = i, BackgroundColor = new Color(48, 42, 29), DisplayBorder = true, IsSelectable = false
            };
            Add(button);
            if (i == ProjectionButton) _projection = button;
            x += width;
        }
        const int lampControlsX = 0;
        _orbitLight = AddToggle(lampControlsX, OrbitLightButton, "Orbit light: On");
        _groundOnly = AddToggle(lampControlsX + 135, GroundOnlyButton, "2D: Show all");
        var distance = new HSliderBar(lampControlsX, 50, 280, 8, 50, 22, HSliderBarStyle.MetalWidgetRecessedBar);
        var height = new HSliderBar(lampControlsX, 94, 280, 10, 70, 31, HSliderBarStyle.MetalWidgetRecessedBar);
        var distanceLabel = new Label("Orbit distance: 2.2", true, 0x0481) { X = lampControlsX, Y = 29 };
        var heightLabel = new Label("Orbit height: 3.1", true, 0x0481) { X = lampControlsX, Y = 73 };
        Add(distanceLabel);
        Add(distance);
        Add(heightLabel);
        Add(height);
        distance.ValueChanged += (_, _) =>
        {
            distanceLabel.Text = $"Orbit distance: {distance.Value / 10f:0.0}";
            _change(OrbitDistanceBase + distance.Value);
        };
        height.ValueChanged += (_, _) =>
        {
            heightLabel.Text = $"Orbit height: {height.Value / 10f:0.0}";
            _change(OrbitHeightBase + height.Value);
        };
    }

    private NiceButton AddToggle(int x, int command, string label)
    {
        var button = new NiceButton(x, 116, 133, 24, ButtonAction.Activate, label)
        {
            ButtonParameter = command, DisplayBorder = true, IsSelectable = false
        };
        Add(button);
        return button;
    }

    internal void SetWorldToggles(bool orbitLight, bool groundOnly)
    {
        SetToggle(_orbitLight, orbitLight ? "Orbit light: On" : "Orbit light: Off", orbitLight);
        SetToggle(_groundOnly, groundOnly ? "2D: Ground only" : "2D: Show all", groundOnly);
    }

    private static void SetToggle(NiceButton button, string text, bool enabled)
    {
        button.SetText(text);
        button.BackgroundColor = enabled ? new Color(51, 82, 49) : new Color(48, 42, 29);
        button.AlwaysShowBackground = enabled;
    }

    internal void SetProjection(bool perspective)
    {
        _projection.TextLabel.Text = perspective ? "View: Perspective" : "View: Orthographic";
        _projection.BackgroundColor = perspective ? new Color(51, 82, 49) : new Color(48, 42, 29);
        _projection.AlwaysShowBackground = perspective;
    }

    public override bool ShouldBeSaved => false;
    public override void OnButtonClick(int buttonID) => _change(buttonID);
}
