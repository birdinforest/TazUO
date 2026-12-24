// SPDX-License-Identifier: BSD-2-Clause

using System;
using ClassicUO.Configuration;
using ClassicUO.Game.Managers;
using ClassicUO.Game.UI.Controls;
using ClassicUO.Game.UI.MyraWindows;
using ClassicUO.Game.UI.MyraWindows.Widgets;
using ClassicUO.Game.UI.MyraWindows.Widgets.Search;
using Myra.Graphics2D.UI;

namespace ClassicUO.Game.UI.Gumps;

internal static class RiftDebugMenu
{
    // Wire IDs from RiftSliceCatalog and RiftDebugGump. Never send translated labels.
    private static readonly string[] Slices =
        ["vordo_crypt", "clues_shrine", "tower_brass", "clues_lava", "frozen_depths", "ancient_pyramid", "poseidon_cavern", "dungeon_wrong"];
    private static readonly string[] Families = ["balgrath", "malakor", "ignis", "vexis", "kazar"];
    private static readonly string[] Sounds =
        ["entrance", "ambient", "voice", "cast", "impact", "phase", "phase2", "doom", "death", "shield", "enrage", "weak", "interrupt"];

    private static string Label(string id) => TazLang.Get("debug_rift_" + id, id);
    private static void Send(string command) => GameActions.Say(command, 0);

    internal static ContextMenuItemEntry Create()
    {
        var menu = new ContextMenuItemEntry(TazLang.Get("debug_rift", "Rift Debug (GM)"));
        menu.Add(new(Label("panel"), () => Send("[RiftDebug")));
        menu.Add(new(Label("obelisk"), () => Confirm("obelisk", "[RiftObelisk")));
        menu.Add(new(Label("go"), () => ChoosePair("go", Slices, ["none", .. Families],
            (slice, boss) => boss == "none" ? $"[RiftGo {slice}" : $"[RiftGo {slice} {boss}")));
        menu.Add(new(Label("wager"), () => Confirm("wager", "[RiftWager")));
        menu.Add(new(Label("boss"), () => Send("[RiftBoss")));

        var health = new ContextMenuItemEntry(Label("health"));
        foreach (int percent in new[] { 100, 66, 33, 10 })
            health.Add(new($"{percent}%", () => Send($"[RiftPhase {percent}")));
        health.Add(new(Label("custom"), CustomHealth));
        menu.Add(health);

        menu.Add(new(Label("sound"), () => ChoosePair("sound", Families, Sounds,
            (family, sound) => $"[RiftSound {family} {sound}")));
        return menu;
    }

    private static void Confirm(string id, string command) =>
        Show(id, new MyraLabel(Label(id + "_warning"), 0), () => Send(command));

    private static void CustomHealth()
    {
        var input = new IntegerInputBox { MinValue = 1, MaxValue = 100, Value = 66 };
        Show("custom", input, () =>
        {
            if (int.TryParse(input.Text, out int percent) && percent is >= 1 and <= 100)
                Send($"[RiftPhase {percent}");
        });
    }

    // The choice is read only when the dialog is confirmed.
    private static ContainsLevenshteinComboBox CreatePicker(string[] ids)
    {
        var picker = new ContainsLevenshteinComboBox();
        foreach (string id in ids)
            picker.Items.Add(Label(id));
        picker.SelectedIndex = 0;
        return picker;
    }

    private static void ChoosePair(string id, string[] first, string[] second, Func<string, string, string> command)
    {
        var panel = new VerticalStackPanel { Spacing = 6 };
        if (id == "go")
            panel.Widgets.Add(new MyraLabel(Label("go_warning"), 0));

        var a = CreatePicker(first);
        var b = CreatePicker(second);
        panel.Widgets.Add(a);
        panel.Widgets.Add(b);
        Show(id, panel, () =>
        {
            if (a.SelectedIndex is int i && i >= 0 && b.SelectedIndex is int j && j >= 0)
                Send(command(first[i], second[j]));
        });
    }

    private static void Show(string id, Widget content, Action apply) =>
        UIManager.Add(new ConfirmationModal(Label(id), content, confirmed =>
        {
            if (confirmed)
                apply();
        }, Label("confirm"), TazLang.Get("uicommons_cancel", "Cancel")));
}
