// SPDX-License-Identifier: BSD-2-Clause

using System;
using System.Collections.Generic;
using ClassicUO.Configuration;
using ClassicUO.Game.Managers;
using ClassicUO.Game.Scenes;
using ClassicUO.Game.UI.Controls;
using ClassicUO.Input;
using ClassicUO.Network;
using ClassicUO.Renderer;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace ClassicUO.Game.UI.Gumps;

/// <summary>
/// V2.2 rift HUD: restrained copper Chinese chrome, one interrupt bar,
/// and a spectator line that never issues combat orders.
/// </summary>
internal sealed class RiftExpeditionHudGump : Gump
{
    private static readonly Color Charcoal = new(36, 30, 25, 214);
    private static readonly Color Copper = new(128, 103, 71, 230);
    private static readonly Color Wine = new(126, 30, 34, 235);
    private static readonly Color Amber = new(255, 198, 106, 240);
    private static readonly Color Bone = new(229, 215, 184, 235);

    private readonly Dictionary<string, RenderedText> _textCache = new();
    private Rectangle _btnCheerRect;
    private Rectangle _btnJoinRect;
    private Rectangle _btnWarpRect;
    private Rectangle _btnToggleMapRect;
    private bool _exploreMapOpen = true;
    private bool _bossMapOpen;

    public RiftExpeditionHudGump(World world) : base(world, 0, 0)
    {
        CanMove = false;
        CanCloseWithRightClick = false;
        CanCloseWithEsc = false;
        AcceptMouseInput = true;
        AcceptKeyboardInput = false;
        LayerOrder = UILayer.Under;
    }

    private static string L(string zh, string en) => TazLang.IsSimplifiedChinese ? zh : en;

    private RenderedText GetText(string text, int size = 14, ushort hue = 0x0035)
    {
        string key = $"{size}:{hue}:{text}";
        if (!_textCache.TryGetValue(key, out RenderedText rt))
        {
            if (_textCache.Count > 96)
            {
                foreach (var old in _textCache.Values)
                    old.Destroy();
                _textCache.Clear();
            }

            rt = RenderedText.Create(
                text ?? string.Empty,
                hue,
                1,
                isunicode: true,
                style: FontStyle.BlackBorder,
                clientUi: true,
                clientUiSize: size);
            _textCache[key] = rt;
        }

        return rt;
    }

    public override void Update()
    {
        base.Update();
        var scene = GameScene.Instance;
        if (scene == null)
            return;

        Rectangle cam = scene.Camera.Bounds;
        X = cam.X;
        Y = cam.Y;
        Width = cam.Width;
        Height = cam.Height;
    }

    public override bool Contains(int x, int y)
    {
        int sx = X + x;
        int sy = Y + y;
        if (_btnCheerRect.Contains(sx, sy)
            || _btnJoinRect.Contains(sx, sy)
            || _btnWarpRect.Contains(sx, sy)
            || _btnToggleMapRect.Contains(sx, sy))
            return true;

        var scene = GameScene.Instance;
        if (scene == null)
            return false;

        for (int i = scene.RiftLootLabelHitboxes.Count - 1; i >= 0; i--)
        {
            if (scene.RiftLootLabelHitboxes[i].Rect.Contains(sx, sy))
                return true;
        }

        return false;
    }

    public override void OnMouseUp(int x, int y, MouseButtonType button)
    {
        base.OnMouseUp(x, y, button);
        if (button != MouseButtonType.Left)
            return;

        var scene = GameScene.Instance;
        if (scene == null)
            return;

        int sx = X + x;
        int sy = Y + y;

        if (_btnToggleMapRect.Contains(sx, sy))
        {
            if (scene.RiftBossHud.Active)
                _bossMapOpen = !_bossMapOpen;
            else
                _exploreMapOpen = !_exploreMapOpen;
            return;
        }

        for (int i = scene.RiftLootLabelHitboxes.Count - 1; i >= 0; i--)
        {
            var hit = scene.RiftLootLabelHitboxes[i];
            if (hit.Rect.Contains(sx, sy))
            {
                GameActions.DoubleClick(World, hit.Serial);
                return;
            }
        }

        GameScene.RiftViewerRole role = scene.RiftViewerRoleNow();
        if (role != GameScene.RiftViewerRole.SpectatorLocked && role != GameScene.RiftViewerRole.SpectatorOpen)
            return;
        if (!scene.RiftFogGate.Active)
            return;

        if (_btnCheerRect.Contains(sx, sy))
            AsyncNetClient.Socket.SendRiftExpeditionAction(RiftExpeditionPacket.ClientActionCheer, scene.RiftFogGate.GateSerial);
        else if (_btnJoinRect.Contains(sx, sy) && role == GameScene.RiftViewerRole.SpectatorOpen)
            AsyncNetClient.Socket.SendRiftExpeditionAction(RiftExpeditionPacket.ClientActionRequestJoin, scene.RiftFogGate.GateSerial);
        else if (_btnWarpRect.Contains(sx, sy))
            AsyncNetClient.Socket.SendRiftExpeditionAction(RiftExpeditionPacket.ClientActionWarpFreeSlice, scene.RiftFogGate.GateSerial);
    }

    public override bool Draw(UltimaBatcher2D batcher, int x, int y)
    {
        var scene = GameScene.Instance;
        if (scene == null)
            return false;

        _btnCheerRect = Rectangle.Empty;
        _btnJoinRect = Rectangle.Empty;
        _btnWarpRect = Rectangle.Empty;
        _btnToggleMapRect = Rectangle.Empty;

        Vector3 neutral = ShaderHueTranslator.GetHueVector(0);
        GameScene.RiftViewerRole role = scene.RiftViewerRoleNow();

        if (role == GameScene.RiftViewerRole.Participant && scene.RiftState.Active)
        {
            if (scene.RiftBossHud.Active)
                DrawCombatStatusLine(batcher, scene, x + 12, y + 46);
            else
                DrawExplorePanel(batcher, scene, x + 12, y + 52, neutral);

            DrawMap(batcher, scene, x + Width - (scene.RiftBossHud.Active && !_bossMapOpen ? 46 : 168), y + 46, neutral);
        }

        if (scene.RiftBossHud.Active || role == GameScene.RiftViewerRole.SpectatorLocked || role == GameScene.RiftViewerRole.SpectatorOpen)
            DrawBossBar(batcher, scene, role, x + Width / 2, y + 36, neutral);

        if (role == GameScene.RiftViewerRole.SpectatorLocked || role == GameScene.RiftViewerRole.SpectatorOpen)
            DrawSpectatorLine(batcher, scene, role, x + Width / 2, y + Height - 42, neutral);

        return true;
    }

    private void DrawCombatStatusLine(UltimaBatcher2D batcher, GameScene scene, int px, int py)
    {
        var st = scene.RiftState;
        string place = GameScene.FormatRiftPlaceName(st.SliceName);
        string line = $"{place} {st.Depth}/{st.MaxDepth} · {L("击败首领", "Defeat the lord")}";
        RenderedText rt = GetText(line, 14);
        int w = Math.Min(228, rt.Width + 20);
        Vector3 neutral = ShaderHueTranslator.GetHueVector(0);
        DrawCopperPlate(batcher, px, py, w, 26, neutral);
        rt.Draw(batcher, px + 10, py + 4);
    }

    private void DrawExplorePanel(UltimaBatcher2D batcher, GameScene scene, int px, int py, Vector3 neutral)
    {
        var st = scene.RiftState;
        const int w = 228;
        const int h = 68;
        DrawCopperPlate(batcher, px, py, w, h, neutral);

        string place = GameScene.FormatRiftPlaceName(st.SliceName);
        GetText($"{place}  {st.Depth}/{st.MaxDepth}", 14).Draw(batcher, px + 8, py + 6);

        string mut = GameScene.FormatRiftMutationsInline(st.Mutations);
        if (!string.IsNullOrEmpty(mut) && mut != "NONE" && mut != L("无", "NONE"))
            GetText(mut, 13).Draw(batcher, px + 8, py + 26);

        string goal = GameScene.FormatRiftObjective(st.ObjectiveText, st.ObjDone, st.ObjTotal, bossAlive: false);
        GetText(goal, 13).Draw(batcher, px + 8, py + 44);
    }

    private void DrawBossBar(UltimaBatcher2D batcher, GameScene scene, GameScene.RiftViewerRole role, int centerX, int topY, Vector3 neutral)
    {
        var b = scene.RiftBossHud;
        bool participant = role == GameScene.RiftViewerRole.Participant;
        bool showCast = GameScene.RiftShowsInterrupt(role, b.Interruptible, b.CastRemainSec, b.CastTotalSec);
        int w = Math.Min(360, Math.Max(320, Width - 280));
        int px = centerX - w / 2;
        const int plateH = 46;
        DrawCopperPlate(batcher, px, topY, w, plateH, neutral);

        string name = b.Active
            ? GameScene.FormatRiftBossName(b.BossName)
            : L("试炼首领", "Trial lord");
        byte hp = b.Active ? b.HpPct : scene.RiftFogGate.BossHpPct;
        RenderedText nameRt = GetText(name, 15);
        RenderedText pctRt = GetText($"{hp}%", 15);
        nameRt.Draw(batcher, px + 12, topY + 6);
        pctRt.Draw(batcher, px + w - 12 - pctRt.Width, topY + 6);

        int barX = px + 12;
        int barY = topY + 28;
        int barW = w - 24;
        const int barH = 11;
        batcher.Draw(SolidColorTextureCache.GetTexture(new Color(22, 14, 14, 235)), new Rectangle(barX, barY, barW, barH), neutral);
        int shown = participant && b.Active ? b.HpPct : hp;
        int hpW = (int)((barW - 2) * Math.Clamp(shown / 100f, 0f, 1f));
        if (participant && b.Active && b.DisplayLagPct > b.HpPct)
        {
            int lagW = (int)((barW - 2) * Math.Clamp(b.DisplayLagPct / 100f, 0f, 1f));
            batcher.Draw(SolidColorTextureCache.GetTexture(new Color(92, 64, 42, 160)), new Rectangle(barX + 1, barY + 1, lagW, barH - 2), neutral);
        }
        batcher.Draw(SolidColorTextureCache.GetTexture(Wine), new Rectangle(barX + 1, barY + 1, Math.Max(0, hpW), barH - 2), neutral);
        batcher.DrawRectangle(SolidColorTextureCache.GetTexture(Copper), barX, barY, barW, barH, neutral);
        Texture2D notch = SolidColorTextureCache.GetTexture(new Color(229, 215, 184, 160));
        batcher.Draw(notch, new Rectangle(barX + (int)(barW * 0.33f), barY, 2, barH), neutral);
        batcher.Draw(notch, new Rectangle(barX + (int)(barW * 0.66f), barY, 2, barH), neutral);

        if (!showCast)
            return;

        int castY = topY + plateH + 4;
        const int castH = 24;
        DrawCopperPlate(batcher, px, castY, w, castH, neutral);
        DrawBrokenSword(batcher, px + 8, castY + 4, neutral);

        int fillX = px + 28;
        int fillW = w - 38;
        float ratio = 1f - Math.Clamp(b.CastRemainSec / b.CastTotalSec, 0f, 1f);
        batcher.Draw(SolidColorTextureCache.GetTexture(new Color(28, 20, 12, 230)), new Rectangle(fillX, castY + 4, fillW, 16), neutral);
        int fill = Math.Max(0, (int)(fillW * ratio));
        if (fill > 0)
            batcher.Draw(SolidColorTextureCache.GetTexture(Amber), new Rectangle(fillX, castY + 4, fill, 16), neutral);

        string cast = $"{L("打断", "Interrupt")} · {GameScene.FormatRiftCastName(b.CastName)}  {b.CastRemainSec:0.0}{L(" 秒", "s")}";
        RenderedText ct = GetText(cast, 16, 0xFFFF);
        ct.Draw(batcher, fillX + (fillW - ct.Width) / 2, castY + 3);
    }

    private void DrawCopperPlate(UltimaBatcher2D batcher, int x, int y, int w, int h, Vector3 neutral)
    {
        Texture2D fill = SolidColorTextureCache.GetTexture(Charcoal);
        Texture2D edge = SolidColorTextureCache.GetTexture(Copper);
        Texture2D hi = SolidColorTextureCache.GetTexture(new Color(196, 164, 112, 170));
        batcher.Draw(fill, new Rectangle(x, y, w, h), neutral);
        batcher.DrawRectangle(edge, x, y, w, h, neutral);
        batcher.DrawRectangle(edge, x + 1, y + 1, Math.Max(1, w - 2), Math.Max(1, h - 2), neutral);
        const int corner = 8;
        if (w < corner * 2 || h < corner)
            return;
        batcher.Draw(hi, new Rectangle(x, y, corner, 2), neutral);
        batcher.Draw(hi, new Rectangle(x + w - corner, y, corner, 2), neutral);
        batcher.Draw(hi, new Rectangle(x, y + h - 2, corner, 2), neutral);
        batcher.Draw(hi, new Rectangle(x + w - corner, y + h - 2, corner, 2), neutral);
        batcher.Draw(hi, new Rectangle(x, y, 2, corner), neutral);
        batcher.Draw(hi, new Rectangle(x + w - 2, y, 2, corner), neutral);
        batcher.Draw(hi, new Rectangle(x, y + h - corner, 2, corner), neutral);
        batcher.Draw(hi, new Rectangle(x + w - 2, y + h - corner, 2, corner), neutral);
    }

    private void DrawBrokenSword(UltimaBatcher2D batcher, int x, int y, Vector3 neutral)
    {
        Texture2D bone = SolidColorTextureCache.GetTexture(new Color(229, 215, 184, 235));
        batcher.Draw(bone, new Rectangle(x + 6, y, 2, 5), neutral);
        batcher.Draw(bone, new Rectangle(x + 8, y + 6, 2, 4), neutral);
        batcher.Draw(bone, new Rectangle(x + 2, y + 10, 10, 2), neutral);
        batcher.Draw(bone, new Rectangle(x + 6, y + 12, 2, 4), neutral);
    }

    private void DrawMap(UltimaBatcher2D batcher, GameScene scene, int px, int py, Vector3 neutral)
    {
        bool boss = scene.RiftBossHud.Active;
        bool open = boss ? _bossMapOpen : _exploreMapOpen;
        int size = boss && !open ? 34 : (boss ? 148 : 156);
        _btnToggleMapRect = new Rectangle(px, py, size, open || !boss ? size : 34);

        DrawCopperPlate(batcher, px, py, size, size, neutral);

        if (!open && boss)
        {
            int cx = px + size / 2;
            int cy = py + size / 2;
            batcher.Draw(SolidColorTextureCache.GetTexture(Copper), new Rectangle(cx - 1, py + 6, 2, size - 12), neutral);
            batcher.Draw(SolidColorTextureCache.GetTexture(Copper), new Rectangle(px + 6, cy - 1, size - 12, 2), neutral);
            batcher.Draw(SolidColorTextureCache.GetTexture(Bone), new Rectangle(cx - 2, cy - 2, 4, 4), neutral);
            return;
        }

        var st = scene.RiftState;
        int mapX = px + 6;
        int mapY = py + 6;
        int mapS = size - 12;
        int spanX = Math.Max(1, st.MaxX - st.MinX);
        int spanY = Math.Max(1, st.MaxY - st.MinY);
        Texture2D explored = SolidColorTextureCache.GetTexture(new Color(92, 78, 62, 170));
        int cellPx = Math.Max(2, mapS / Math.Max(spanX, spanY));
        foreach (int key in scene.RiftExploredCells)
        {
            int tx = key >> 16;
            int ty = key & 0xFFFF;
            int gx = mapX + (tx - st.MinX) * mapS / spanX;
            int gy = mapY + (ty - st.MinY) * mapS / spanY;
            batcher.Draw(explored, new Rectangle(gx, gy, cellPx, cellPx), neutral);
        }

        foreach (var poi in scene.RiftAutomapPois.Values)
        {
            int gx = mapX + Math.Clamp((poi.X - st.MinX) * mapS / spanX, 2, mapS - 4);
            int gy = mapY + Math.Clamp((poi.Y - st.MinY) * mapS / spanY, 2, mapS - 4);
            Color c = poi.PoiType == 2
                ? new Color(126, 30, 34, 220)
                : new Color(196, 168, 120, 200);
            batcher.Draw(SolidColorTextureCache.GetTexture(c), new Rectangle(gx - 2, gy - 2, 4, 4), neutral);
        }

        if (World?.Player != null)
        {
            int gx = mapX + Math.Clamp((World.Player.X - st.MinX) * mapS / spanX, 2, mapS - 4);
            int gy = mapY + Math.Clamp((World.Player.Y - st.MinY) * mapS / spanY, 2, mapS - 4);
            batcher.Draw(SolidColorTextureCache.GetTexture(Bone), new Rectangle(gx - 2, gy - 2, 4, 4), neutral);
        }
    }

    private void DrawSpectatorLine(UltimaBatcher2D batcher, GameScene scene, GameScene.RiftViewerRole role, int centerX, int topY, Vector3 neutral)
    {
        bool open = role == GameScene.RiftViewerRole.SpectatorOpen;
        string line = open
            ? L("协战窗口开放 · 可申请加入", "Co-op window open")
            : L("观战中 · 试炼已锁定（无法造成伤害）", "Watching · trial locked");
        RenderedText rt = GetText(line, 14);
        int btnW = 88;
        int gap = 8;
        int buttons = open ? 3 : 2;
        int w = rt.Width + 24 + buttons * (btnW + gap);
        w = Math.Min(w, Math.Max(280, Width - 24));
        int px = centerX - w / 2;
        const int h = 32;
        DrawCopperPlate(batcher, px, topY, w, h, neutral);
        rt.Draw(batcher, px + 10, topY + 6);

        int bx = px + w - 8 - btnW;
        _btnWarpRect = new Rectangle(bx, topY + 4, btnW, 24);
        DrawButton(batcher, _btnWarpRect, L("空闲区域", "Open area"), neutral);
        bx -= btnW + gap;
        _btnCheerRect = new Rectangle(bx, topY + 4, btnW, 24);
        DrawButton(batcher, _btnCheerRect, L("助威", "Cheer"), neutral);
        if (open)
        {
            bx -= btnW + gap;
            _btnJoinRect = new Rectangle(bx, topY + 4, btnW, 24);
            DrawButton(batcher, _btnJoinRect, L("申请协战", "Request"), neutral);
        }
    }

    private void DrawButton(UltimaBatcher2D batcher, Rectangle rect, string label, Vector3 neutral)
    {
        DrawCopperPlate(batcher, rect.X, rect.Y, rect.Width, rect.Height, neutral);
        RenderedText rt = GetText(label, 13);
        rt.Draw(batcher, rect.X + Math.Max(4, (rect.Width - rt.Width) / 2), rect.Y + 3);
    }

    public override void Dispose()
    {
        foreach (var rt in _textCache.Values)
            rt.Destroy();
        _textCache.Clear();
        base.Dispose();
    }
}
