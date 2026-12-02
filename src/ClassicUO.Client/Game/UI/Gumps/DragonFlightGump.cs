// SPDX-License-Identifier: BSD-2-Clause

using System;
using ClassicUO.Configuration;
using ClassicUO.Game.UI.Controls;
using ClassicUO.Game.WorldModels;
using Microsoft.Xna.Framework;

namespace ClassicUO.Game.UI.Gumps;

internal sealed class DragonFlightGump : Gump
{
    private const int ButtonHeight = 26;
    private const int FlightWidth = 328;
    private const int GestureWidth = 460;
    private const int GestureStart = 100;
    private readonly Action<DragonFlightCommand> _send;
    private readonly Action<DragonGesture> _perform;
    private readonly NiceButton[] _buttons = new NiceButton[4];
    private readonly NiceButton[] _gestures = new NiceButton[5];

    internal DragonFlightGump(World world, Action<DragonFlightCommand> send, Action<DragonGesture> perform) : base(world, 0, 0)
    {
        _send = send;
        _perform = perform;
        CanMove = false;
        CanCloseWithRightClick = false;
        Width = FlightWidth;
        Height = ButtonHeight;

        string[] names =
        [
            TazLang.Get("dragon_flight_takeoff", "Take off"),
            TazLang.Get("dragon_flight_ascend", "Ascend"),
            TazLang.Get("dragon_flight_descend", "Descend"),
            TazLang.Get("dragon_flight_land", "Land")
        ];
        for (int i = 0; i < _buttons.Length; i++)
            Add(_buttons[i] = MakeButton(i * 82, 0, 80, names[i], i + (int)DragonFlightCommand.Takeoff));

        string[] gestures =
        [
            TazLang.Get("dragon_gesture_roar", "Roar"),
            TazLang.Get("dragon_gesture_look", "Look around"),
            TazLang.Get("dragon_gesture_stretch", "Stretch"),
            TazLang.Get("dragon_gesture_wings", "Shake wings"),
            TazLang.Get("dragon_gesture_fire", "Fire pose")
        ];
        for (int i = 0; i < _gestures.Length; i++)
            Add(_gestures[i] = MakeButton(i * 92, ButtonHeight + 2, 90, gestures[i], GestureStart + i + 1));
    }

    private static NiceButton MakeButton(int x, int y, int width, string caption, int parameter) =>
        new(x, y, width, ButtonHeight, ButtonAction.Activate, caption)
        {
            ButtonParameter = parameter,
            IsSelectable = false,
            DisplayBorder = true,
            BackgroundColor = new Color(48, 42, 29)
        };

    internal void SetState(DragonFlightState state, bool hasGestures)
    {
        Width = hasGestures ? GestureWidth : FlightWidth;
        Height = hasGestures ? ButtonHeight * 2 + 2 : ButtonHeight;
        foreach (var button in _buttons)
            button.IsEnabled = state.CanUseFlightControl((DragonFlightCommand)button.ButtonParameter);
        foreach (var button in _gestures)
        {
            button.IsVisible = hasGestures;
            button.IsEnabled = hasGestures && state.CanPerform((DragonGesture)(button.ButtonParameter - GestureStart));
        }
    }

    public override void OnButtonClick(int buttonId)
    {
        if (buttonId > GestureStart)
            _perform((DragonGesture)(buttonId - GestureStart));
        else
            _send((DragonFlightCommand)buttonId);
    }
}
