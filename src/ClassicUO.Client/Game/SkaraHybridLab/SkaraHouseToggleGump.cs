// SPDX-License-Identifier: BSD-2-Clause

using System;
using ClassicUO.Game.UI.Controls;
using ClassicUO.Game.UI.Gumps;
using Microsoft.Xna.Framework;

namespace ClassicUO.Game.SkaraHybridLab;

internal sealed class SkaraHouseToggleGump : Gump
{
    internal const int ButtonWidth = 132;
    private readonly Action _toggle;
    private readonly NiceButton _button;
    private bool? _threeD;

    internal SkaraHouseToggleGump(World world, Action toggle) : base(world, 0, 0)
    {
        _toggle = toggle;
        _button = new NiceButton(0, 0, ButtonWidth, 24, ButtonAction.Activate, "House: 2D")
        {
            ButtonParameter = 0,
            BackgroundColor = new Color(48, 42, 29),
            DisplayBorder = true,
            IsSelectable = false
        };
        Add(_button);
    }

    internal void SetThreeD(bool enabled)
    {
        if (_threeD == enabled)
            return;
        _threeD = enabled;
        _button.TextLabel.Text = enabled ? "House: 3D" : "House: 2D";
        _button.BackgroundColor = enabled ? new Color(51, 82, 49) : new Color(48, 42, 29);
    }

    public override bool ShouldBeSaved => false;
    public override void OnButtonClick(int buttonID) => _toggle();
}
