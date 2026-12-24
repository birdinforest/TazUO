// SPDX-License-Identifier: BSD-2-Clause

using System;
using ClassicUO.Configuration;
using ClassicUO.Game.Scenes;
using ClassicUO.Game.UI.Controls;
using ClassicUO.Input;
using ClassicUO.Renderer;
using Microsoft.Xna.Framework;

namespace ClassicUO.Game.UI.Gumps;

internal sealed class SiegeChartGump : Gump
{
    private static readonly Color Brass = new(180, 146, 92);
    private static readonly Color Aqua = new(102, 209, 190);
    private static readonly Color Ember = new(241, 129, 90);
    private static readonly Color Ivory = new(248, 229, 181);
    private static readonly Color Ink = new(26, 26, 24);
    private readonly Label _title, _key, _fort, _pier, _north;
    private bool _manual, _large, _collapsed;
    private (int Wave, int Count, int Integrity, bool Live, bool Zh, int Seconds) _last;

    internal SiegeChartGump(World world) : base(world, 0, 0)
    {
        CanMove = AcceptMouseInput = true;
        CanCloseWithEsc = CanCloseWithRightClick = CanBeLocked = false;
        _title = Caption(16);
        _key = Caption(14);
        _fort = Caption(13);
        _pier = Caption(13);
        _north = Caption(13);
        ApplyLayout(SiegeState.Wave == 0 && SiegeState.ElapsedSeconds < 8, true);
    }

    private Label Caption(int size) => Add(new Label("", true, 0x0481, clientUi: true, clientUiSize: size));

    private void ApplyLayout(bool large, bool initial = false)
    {
        int right = X + Width;
        _large = large && !_collapsed;
        Width = _large ? 320 : 200;
        Height = _collapsed ? 30 : _large ? 260 : 200;
        WantUpdateSize = false;
        if (initial)
        {
            Rectangle vp = GameScene.Instance.Camera.Bounds;
            right = vp.Right - 12;
            Y = vp.Top + 38;
            var profile = ProfileManager.CurrentProfile;
            var hud = new Rectangle(
                vp.X + (profile.NavalStatusHudX < 0 ? (vp.Width - 204) / 2 : profile.NavalStatusHudX),
                vp.Y + (profile.NavalStatusHudY < 0 ? 12 : profile.NavalStatusHudY), 204, 104);
            if (hud.Intersects(new Rectangle(right - Width, Y, Width, Height)))
                Y = hud.Bottom + 8;
        }

        X = right - Width;
        _title.X = 9;
        _title.Y = 5;
        _key.X = 9;
        _key.Y = Height - 24;
        _key.IsVisible = _north.IsVisible = !_collapsed;
        _fort.IsVisible = _pier.IsVisible = _large;
        _north.X = Width - 30;
        _north.Y = Height - 55;
        _fort.X = 10;
        _fort.Y = MapY(956);
        _pier.X = MapX(3035) - 42;
        _pier.Y = MapY(992) - 8;
        _last = default;
    }

    public override void OnMouseUp(int x, int y, MouseButtonType button)
    {
        base.OnMouseUp(x, y, button);
        if (button != MouseButtonType.Left || y < 0 || y >= 30 || x < Width - 56 || x >= Width ||
            Math.Abs(Mouse.LDragOffset.X) > 3 || Math.Abs(Mouse.LDragOffset.Y) > 3)
            return;
        _manual = true;
        bool toggleSize = x < Width - 28 && !_collapsed;
        _collapsed = !toggleSize && !_collapsed;
        ApplyLayout(toggleSize ? !_large : _large);
    }

    public override void Update()
    {
        if (!SiegeState.InArea)
        {
            SiegeState.Reset();
            return;
        }
        if (!_manual && _large && (SiegeState.Wave != 0 || SiegeState.ElapsedSeconds >= 8))
            ApplyLayout(false);
        X = Math.Clamp(X, 0, Math.Max(0, ScaleHelper.LogicalWindowWidth - Width));
        Y = Math.Clamp(Y, 0, Math.Max(0, ScaleHelper.LogicalWindowHeight - Height));
        bool live = SiegeState.Active;
        bool zh = TazLang.IsSimplifiedChinese;
        int wave = SiegeState.Wave;
        int count = SiegeState.ShipCount;
        int hp = (int)(100 * SiegeState.Integrity);
        int seconds = wave == 0 ? Math.Max(0, 45 - (int)SiegeState.ElapsedSeconds) : 0;
        var state = (wave, count, hp, live, zh, seconds);
        if (state != _last)
        {
            _last = state;
            _title.Text = !live ? (zh ? "海防 · 情报过期" : "Signal lost") :
                wave == 0 ? (zh ? $"海防预警  {seconds}s" : $"Alert  {seconds}s") :
                zh ? $"第{wave}波  敌舰 {count}" : $"Wave {wave}   × {count}";
            _key.Text = !live ? (zh ? "等待战区更新" : "Awaiting update") :
                wave == 0 ? (zh ? "虚线 · 预计航线" : "Projected routes") :
                zh ? $"东墙 {hp}%   双箭头登陆" : $"Wall {hp}%   « Landing";
            _fort.Text = zh ? "城堡" : "Fort";
            _pier.Text = zh ? "码头" : "Pier";
            _north.Text = zh ? "北" : "N";
        }
        WantUpdateSize = false;
        base.Update();
    }

    private int MapX(float x) => 6 + (int)((x - 2990) * (Width - 12) / 140);
    private int MapY(float y) => 30 + (int)((y - 902) * (Height - 58) / 108);

    public override bool Draw(UltimaBatcher2D batcher, int x, int y)
    {
        if (!IsVisible || IsDisposed)
            return false;

        Vector3 hue = ShaderHueTranslator.GetHueVector(0, false, Alpha);
        void Fill(Color c, int left, int top, int w, int h) =>
            batcher.Draw(SolidColorTextureCache.GetTexture(c), new Rectangle(x + left, y + top, w, h), hue);
        void Line(Color c, int x1, int y1, int x2, int y2, int size = 1) =>
            batcher.DrawLine(SolidColorTextureCache.GetTexture(c), new Vector2(x + x1, y + y1),
                new Vector2(x + x2, y + y2), hue, size, 0f);

        Fill(Ink, 0, 0, Width, Height);
        Fill(Brass, 1, 0, Width - 2, 1);
        Fill(Brass, 1, Height - 1, Width - 2, 1);
        Fill(Ivory, Width - 21, 14, 13, 2);
        if (_collapsed)
        {
            Fill(Ivory, Width - 15, 9, 2, 12);
            return base.Draw(batcher, x, y);
        }

        Fill(Brass, Width - 49, 9, 14, 12);
        Fill(Ink, Width - 47, 11, 10, 8);
        if (_large)
            Fill(Brass, Width - 45, 13, 6, 4);
        Fill(new Color(28, 54, 61), 6, 30, Width - 12, Height - 58);

        var coast = SiegeState.Coast;
        for (int i = 0; i < coast.Length;)
        {
            int start = i++;
            while (i < coast.Length && coast[i] == coast[start])
                ++i;
            int top = MapY(902 + 2 * start);
            int h = MapY(902 + 2 * i) - top;
            int edge = MapX(2990 + coast[start]);
            Fill(new Color(82, 76, 57), 6, top, edge - 6, h);
            Fill(new Color(139, 121, 80), edge, top, 2, h);
        }

        for (int gx = 3010; gx < 3130; gx += 20)
            Fill(new Color(54, 78, 76), MapX(gx), 30, 1, Height - 58);
        for (int gy = 922; gy < 1010; gy += 20)
            Fill(new Color(54, 78, 76), 6, MapY(gy), Width - 12, 1);

        int nx = _north.X + 6, ny = _north.Y - 3;
        Line(Ivory, nx, ny, nx, ny - 14);
        Line(Ivory, nx - 4, ny - 8, nx, ny - 14);
        Line(Ivory, nx + 4, ny - 8, nx, ny - 14);

        void Battery(int bx, int by) => Fill(Aqua, MapX(bx) - 2, MapY(by) - 2, 5, 5);
        Battery(3032, 932);
        Battery(3034, 945);
        Battery(3036, 962);
        Battery(3038, 996);
        Fill(Brass, MapX(3035), MapY(992), 14, 3);
        int gate = MapX(3025);
        Fill(Ivory, gate - 2, MapY(934), 4, MapY(962) - MapY(934));
        Fill(Brass, gate - 5, MapY(950) - 4, 10, 8);

        if (SiegeState.Active)
        {
            if (SiegeState.Wave == 0)
            {
                // Forecast only. These are the first-wave spawn/station pairs in SpawnWave.
                void Forecast(int sx, int sy, int tx, int ty)
                {
                    double progress = Math.Clamp((SiegeState.ElapsedSeconds - 2) / 3, 0, 1);
                    for (float t = 0; t < progress; t += .12f)
                        Fill(Brass, MapX(sx + (tx - sx) * t), MapY(sy + (ty - sy) * t), 4, 2);
                }
                Forecast(3106, 921, 3070, 929);
                Forecast(3108, 937, 3046, 933);
                if (SiegeState.ElapsedSeconds >= 5)
                {
                    Line(Brass, MapX(3046), MapY(933), MapX(3051), MapY(929), 2);
                    Line(Brass, MapX(3046), MapY(933), MapX(3051), MapY(937), 2);
                }
            }
            for (int i = 0; i < SiegeState.ShipCount; i++)
            {
                var ship = SiegeState.GetShip(i);
                int sx = MapX(ship.Position.X), sy = MapY(ship.Position.Y);
                if (sx < 14 || sx > Width - 14 || sy < 38 || sy > Height - 38)
                    continue;
                float angle = ship.Heading * MathF.PI / 4;
                Line(Ivory, sx, sy, sx + (int)(MathF.Sin(angle) * 8), sy - (int)(MathF.Cos(angle) * 8));
                if (ship.Role == 2)
                {
                    Fill(Brass, sx - 6, sy - 1, 13, 5);
                    for (int k = -5; k <= 5; k += 5)
                        Fill(Ivory, sx + k - 1, sy - 5, 3, 5);
                }
                else if (ship.Role == 1)
                {
                    for (int k = -5; k <= 0; k += 5)
                    {
                        Line(Ember, sx + k, sy, sx + k + 5, sy - 4, 2);
                        Line(Ember, sx + k, sy, sx + k + 5, sy + 4, 2);
                    }
                }
                else
                {
                    Fill(Ember, sx - 4, sy - 3, 9, 7);
                    Fill(Ink, sx - 1, sy - 1, 3, 3);
                }
                Fill(Ink, sx - 6, sy + 6, 12, 2);
                Fill(Ember, sx - 6, sy + 6, Math.Max(1, 12 * ship.Hull / ship.MaxHull), 2);
            }
            if (SiegeState.Integrity < 1)
                Fill(Ember, 6, Height - 28, (int)((Width - 12) * SiegeState.Integrity), 2);
        }

        var player = World.Player;
        if (player != null && player.X is >= 2994 and < 3126 && player.Y is >= 906 and < 1006)
        {
            int px = MapX(player.X), py = MapY(player.Y);
            Fill(Ivory, px - 4, py - 1, 9, 3);
            Fill(Ivory, px - 1, py - 4, 3, 9);
        }
        return base.Draw(batcher, x, y);
    }
}
