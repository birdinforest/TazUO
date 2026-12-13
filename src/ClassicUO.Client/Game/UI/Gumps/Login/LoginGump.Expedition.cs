// SPDX-License-Identifier: BSD-2-Clause

using System;
using ClassicUO.Assets;
using ClassicUO.Configuration;
using ClassicUO.Game.UI.Controls;
using ClassicUO.Input;
using ClassicUO.Renderer;
using ClassicUO.Utility;
using Microsoft.Xna.Framework;

namespace ClassicUO.Game.UI.Gumps.Login
{
    public partial class LoginGump
    {
        private const int LOGIN_WIDTH = 640;
        private const int EXPEDITION_INPUT_WIDTH = 196;
        private const int EXPEDITION_INPUT_HEIGHT = 26;

        private void BuildExpeditionPanel()
        {
            ClientVersion version = Client.Game.UO.Version;
            if (version >= ClientVersion.CV_706400)
            {
                Add(new GumpPic(0, 0, 0x014E, 0) { AcceptMouseInput = false, AcceptKeyboardInput = false });
            }
            else
            {
                if (version >= ClientVersion.CV_500A)
                    Add(new GumpPic(0, 0, 0x2329, 0) { AcceptMouseInput = false, AcceptKeyboardInput = false });

                Add(new GumpPic(0, 4, 0x15A0, 0) { AcceptMouseInput = false, AcceptKeyboardInput = false });
            }

            Add(new ExpeditionPanel(148, 253, 332, 190, ExpeditionPalette.Panel));
            Add(new AlphaBlendControl(1f) { X = 177, Y = 277, Width = 36, Height = 1, BaseColor = ExpeditionPalette.Border });
            Add(new AlphaBlendControl(1f) { X = 415, Y = 277, Width = 36, Height = 1, BaseColor = ExpeditionPalette.Border });
            AddExpeditionText(TazLang.Get("logingump_login_to_ultima_online"), 148, 265, 332, 25,
                ExpeditionPalette.Text, centered: true);
            AddExpeditionText(TazLang.Get("account"), 166, 306, 94, 17, ExpeditionPalette.Text);
            AddExpeditionText(TazLang.Get("password"), 166, 340, 94, 17, ExpeditionPalette.Text);
            Add(new ExpeditionButton(197, 400, 234, 30, TazLang.Get("logingump_enter_expedition"), primary: true)
            {
                MouseAction = () => OnButtonClick((int)Buttons.NextArrow)
            });

            if (Settings.GlobalSettings.CustomServer == Settings.CustomServers.Eventine)
                AddExpeditionText(TazLang.Get("eventineshard"), 160, 12, 330, 16, ExpeditionPalette.Text, centered: true);
        }

        private Checkbox CreateExpeditionCheckbox(string text, int x, int y)
        {
            var checkbox = new ExpeditionCheckbox(text) { X = x, Y = y };
            Add(checkbox);
            return checkbox;
        }

        private static TextBox CreateExpeditionText(string text, int? width, int size, Color color, bool centered = false)
        {
            string font = TazLang.IsSimplifiedChinese ? EmbeddedFontNames.NOTO_SANS_CJK_SC : EmbeddedFontNames.IBM_PLEX;
            TextBox.RTLOptions options = centered ? TextBox.RTLOptions.DefaultCentered(width) : TextBox.RTLOptions.Default(width);
            options.SupportsCommands = false;
            options.ConvertHtmlColors = false;
            return TextBox.GetOne(text, font, size, color, options);
        }

        private void AddExpeditionText(string text, int x, int y, int width, int size, Color color, bool centered = false)
        {
            TextBox label = CreateExpeditionText(text, width, size, color, centered);
            label.X = x;
            label.Y = y;
            Add(label);
        }

        private static void DrawExpeditionFrame(UltimaBatcher2D batcher, Rectangle bounds, Color background, Color border)
        {
            Vector3 hue = ShaderHueTranslator.GetHueVector(0);
            batcher.Draw(SolidColorTextureCache.GetTexture(background), bounds, hue);
            batcher.DrawRectangle(SolidColorTextureCache.GetTexture(border), bounds.X, bounds.Y, bounds.Width, bounds.Height, hue);
        }

        private sealed class ExpeditionCheckbox : Checkbox
        {
            private const int CHECKBOX_SIZE = 14;
            private readonly TextBox _label;

            public ExpeditionCheckbox(string text) : base(0x00D2, 0x00D3)
            {
                _label = CreateExpeditionText(text, null, 17, ExpeditionPalette.Text);
                _label.X = CHECKBOX_SIZE + 7;
                Height = Math.Max(CHECKBOX_SIZE, _label.Height);
                _label.Y = (Height - _label.Height) / 2;
                Width = _label.X + _label.Width;
                WantUpdateSize = false;
            }

            public override bool Draw(UltimaBatcher2D batcher, int x, int y)
            {
                if (IsDisposed)
                    return false;

                int boxY = y + (Height - CHECKBOX_SIZE) / 2;
                Color border = MouseIsOver || IsChecked ? ExpeditionPalette.Emphasis : ExpeditionPalette.Border;
                Color fill = IsChecked ? ExpeditionPalette.Selected : ExpeditionPalette.Field;
                DrawExpeditionFrame(batcher, new Rectangle(x, boxY, CHECKBOX_SIZE, CHECKBOX_SIZE), fill, border);

                if (IsChecked)
                {
                    var stroke = SolidColorTextureCache.GetTexture(ExpeditionPalette.Text);
                    Vector3 hue = ShaderHueTranslator.GetHueVector(0);
                    var join = new Vector2(x + 6, boxY + 10);
                    batcher.DrawLine(stroke, new Vector2(x + 3, boxY + 7), join, hue, 1.5f, 0f);
                    batcher.DrawLine(stroke, join, new Vector2(x + 11, boxY + 4), hue, 1.5f, 0f);
                }

                return _label.Draw(batcher, x + _label.X, y + _label.Y);
            }

            public override void Dispose()
            {
                _label?.Dispose();
                base.Dispose();
            }
        }

        private class ExpeditionPanel : Control
        {
            private readonly Color _background;
            private readonly Func<bool> _hasFocus;
            public Action FocusInput { get; init; }

            public ExpeditionPanel(int x, int y, int width, int height, Color background, Func<bool> hasFocus = null)
            {
                X = x;
                Y = y;
                Width = width;
                Height = height;
                WantUpdateSize = false;
                AcceptMouseInput = hasFocus != null;
                _background = background;
                _hasFocus = hasFocus;
            }

            public override void OnMouseDown(int x, int y, MouseButtonType button)
            {
                if (button == MouseButtonType.Left)
                    FocusInput?.Invoke();
                base.OnMouseDown(x, y, button);
            }

            protected virtual Color Background => _background;
            protected virtual Color Border => _hasFocus?.Invoke() == true ? ExpeditionPalette.Emphasis : ExpeditionPalette.Border;

            public override bool Draw(UltimaBatcher2D batcher, int x, int y)
            {
                if (IsDisposed)
                    return false;

                DrawExpeditionFrame(batcher, new Rectangle(x, y, Width, Height), Background, Border);
                return base.Draw(batcher, x, y);
            }
        }

        private sealed class ExpeditionButton : ExpeditionPanel
        {
            private readonly bool _primary;
            private bool _pressed;
            public Action MouseAction { get; init; }

            public ExpeditionButton(int x, int y, int width, int height, string text, bool primary)
                : base(x, y, width, height, ExpeditionPalette.Panel)
            {
                _primary = primary;
                AcceptMouseInput = true;
                var label = CreateExpeditionText(text, width, primary ? 21 : 17, ExpeditionPalette.Text, centered: true);
                label.Y = (height - label.Height) / 2;
                Add(label);
            }

            protected override Color Background => (_pressed && MouseIsOver, MouseIsOver, _primary) switch
            {
                (true, _, _) => ExpeditionPalette.Field,
                (_, true, true) => new Color(113, 78, 36),
                (_, true, false) or (_, _, true) => ExpeditionPalette.Selected,
                _ => base.Background
            };

            protected override Color Border => _primary || MouseIsOver ? ExpeditionPalette.Emphasis : base.Border;

            public override void OnMouseDown(int x, int y, MouseButtonType button)
            {
                if (button == MouseButtonType.Left)
                    _pressed = true;
                base.OnMouseDown(x, y, button);
            }

            public override void OnMouseUp(int x, int y, MouseButtonType button)
            {
                if (button == MouseButtonType.Left)
                {
                    bool activate = _pressed && MouseIsOver;
                    _pressed = false;
                    if (activate)
                        MouseAction?.Invoke();
                }

                base.OnMouseUp(x, y, button);
            }
        }
    }
}
