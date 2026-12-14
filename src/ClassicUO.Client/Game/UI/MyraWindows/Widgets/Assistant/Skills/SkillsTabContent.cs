#nullable enable
using System;
using System.Collections.Generic;
using System.Text;
using ClassicUO.Configuration;
using ClassicUO.Game.Data;
using ClassicUO.Game.GameObjects;
using ClassicUO.Game.Managers;
using ClassicUO.Game.UI.Gumps;
using ClassicUO.Network;
using ClassicUO.Utility;
using Myra.Graphics2D.UI;

namespace ClassicUO.Game.UI.MyraWindows.Widgets.Assistant.Skills;

public class SkillsTabContent : VerticalStackPanel
{
    private Action? _resort;
    private Action? _rebuild;
    private MyraLabel? _totalLabel;
    private Skill[]? _skills;

    private int _sortColIndex = 1;
    private bool _sortAscending = true;
    private bool _showGroups;

    public SkillsTabContent() => RefreshLanguage();

    internal void RefreshLanguage()
    {
        Skill[]? skills = World.Instance?.Player?.Skills;
        if (skills == null)
            return;

        Widgets.Clear();
        Spacing = MyraStyle.STANDARD_SPACING;

        _skills = skills;

        PlayerMobile player = World.Instance!.Player!;
        int count = skills.Length;
        int[] sortedIndices = new int[count];
        for (int i = 0; i < count; i++) sortedIndices[i] = i;

        bool zh = TazLang.IsSimplifiedChinese;

        var gridPanel = new VerticalStackPanel();

        void SortSkills() =>
            Array.Sort(sortedIndices, (a, b) =>
            {
                if (a >= skills.Length || b >= skills.Length) return 0;
                Skill? sa = skills[a];
                Skill? sb = skills[b];
                if (sa == null || sb == null) return 0;
                int cmp = _sortColIndex switch
                {
                    1 => string.Compare(sa.Name, sb.Name, StringComparison.OrdinalIgnoreCase),
                    2 => sa.Value.CompareTo(sb.Value),
                    3 => sa.Base.CompareTo(sb.Base),
                    4 => sa.Cap.CompareTo(sb.Cap),
                    5 => (sa.Base - sa.BaseAtLogin).CompareTo(sb.Base - sb.BaseAtLogin),
                    6 => ((byte)sa.Lock).CompareTo((byte)sb.Lock),
                    _ => 0
                };
                return _sortAscending ? cmp : -cmp;
            });

        void AddSkillRow(Skill? skill, int row, MyraGrid grid)
        {
            if (skill == null) return;
            string displayName = SkillDisplay.Name(skill.Name);

            if (skill.IsClickable)
            {
                int capturedIdx = skill.Index;
                grid.AddWidget(
                    new MyraButton(zh ? "使用" : "Use", () => GameActions.UseSkill(capturedIdx))
                        { Tooltip = zh ? $"使用「{displayName}」" : $"Use {displayName}" },
                    row, 0);
            }

            var name = new MyraLabel(displayName, MyraLabel.TextStyle.P);
            if (skill.IsClickable)
            {
                name.TouchDoubleClick += (_, _) => UIManager.Add(new SkillButtonGump(World.Instance, skill,
                    Input.Mouse.Position.X, Input.Mouse.Position.Y));
                name.Tooltip = zh ? $"双击创建「{displayName}」快捷按钮" : $"Double click to create a skill button for {displayName}";
            }
            grid.AddWidget(name, row, 1);
            grid.AddWidget(new MyraLabel(skill.Value.ToString("F1"), MyraLabel.TextStyle.P), row, 2);
            grid.AddWidget(new MyraLabel(skill.Base.ToString("F1"), MyraLabel.TextStyle.P), row, 3);
            grid.AddWidget(new MyraLabel(skill.Cap.ToString("F1"), MyraLabel.TextStyle.P), row, 4);

            float delta = skill.Base - skill.BaseAtLogin;
            string deltaStr;
            if (delta > 0f)       deltaStr = $"+{delta:F1}";
            else if (delta < 0f)  deltaStr = $"{delta:F1}";
            else                  deltaStr = "0.0";
            grid.AddWidget(new MyraLabel(deltaStr, MyraLabel.TextStyle.P), row, 5);

            var lockWrapper = new HorizontalStackPanel();
            void BuildLockBtn()
            {
                lockWrapper.Widgets.Clear();
                int capturedSkillIdx = skill.Index;

                var btn = new MyraButton("", () =>
                {
                    byte nextLock = (byte)(((byte)skill.Lock + 1) % 3);
                    GameActions.ChangeSkillLockStatus((ushort)capturedSkillIdx, nextLock);
                    skill.Lock = (Lock)nextLock;
                    AsyncNetClient.Socket.Send_SkillsRequest(player.Serial);
                    BuildLockBtn();
                });
                btn.Tooltip = zh ? skill.Lock switch
                {
                    Lock.Up => "允许上升，点击切换为下降",
                    Lock.Down => "允许下降，点击锁定",
                    _ => "已锁定，点击切换为上升"
                } : $"Lock: {skill.Lock}. Click to cycle.";
                lockWrapper.Widgets.Add(MyraStyle.ApplySkillButtonStyle(btn, skill.Lock));
            }
            BuildLockBtn();
            grid.AddWidget(lockWrapper, row, 6);
        }

        void BuildGroupedRows(MyraGrid mainGrid)
        {
            List<SkillsGroup>? groups = World.Instance?.SkillsGroupManager?.Groups;
            if (groups == null) return;

            int skillCount = skills.Length;
            int dataRow = 1;

            foreach (SkillsGroup group in groups)
            {
                var groupIndices = new List<int>(group.Count);
                float groupTotal = 0f;

                for (int gi = 0; gi < group.Count; gi++)
                {
                    byte skillIdx = group.GetSkill(gi);
                    if (skillIdx == 0xFF || skillIdx >= skillCount) continue;
                    Skill? skill = skills[skillIdx];
                    if (skill == null) continue;
                    groupIndices.Add(skillIdx);
                    groupTotal += skill.Base;
                }

                groupIndices.Sort((a, b) =>
                {
                    Skill? sa = skills[a];
                    Skill? sb = skills[b];
                    if (sa == null || sb == null) return 0;
                    int cmp = _sortColIndex switch
                    {
                        1 => string.Compare(sa.Name, sb.Name, StringComparison.OrdinalIgnoreCase),
                        2 => sa.Value.CompareTo(sb.Value),
                        3 => sa.Base.CompareTo(sb.Base),
                        4 => sa.Cap.CompareTo(sb.Cap),
                        5 => (sa.Base - sa.BaseAtLogin).CompareTo(sb.Base - sb.BaseAtLogin),
                        6 => ((byte)sa.Lock).CompareTo((byte)sb.Lock),
                        _ => 0
                    };
                    return _sortAscending ? cmp : -cmp;
                });

                var groupHeader = new MyraLabel($"── {SkillDisplay.GroupName(group.Name)} ({groupTotal:F1}) ──", MyraLabel.TextStyle.H3);
                mainGrid.AddWidget(groupHeader, dataRow, 0);
                Grid.SetColumnSpan(groupHeader, 7);
                dataRow++;

                foreach (int idx in groupIndices)
                {
                    AddSkillRow(skills[idx], dataRow, mainGrid);
                    dataRow++;
                }
            }
        }

        void BuildGrid()
        {
            gridPanel.Widgets.Clear();

            var grid = new MyraGrid();
            grid.AddColumn();
            grid.AddColumn(new Proportion(ProportionType.Fill));
            grid.AddColumn(null, 5);
            MyraStyle.ApplyStandardGridStyling(grid);

            grid.AddWidget(new MyraLabel(zh ? "使用" : "Use", MyraLabel.TextStyle.TableHeader), 0, 0);

            void AddSortHeader(string name, int col, int gridCol)
            {
                string indicator = _sortColIndex == col ? (_sortAscending ? " ↑" : " ↓") : "";
                grid.AddWidget(new MyraButton(name + indicator, () =>
                {
                    if (_sortColIndex == col) _sortAscending = !_sortAscending;
                    else { _sortColIndex = col; _sortAscending = true; }
                    SortSkills();
                    BuildGrid();
                }), 0, gridCol);
            }

            AddSortHeader(zh ? "技能名称" : "Name",  1, 1);
            AddSortHeader(zh ? "当前" : "Value", 2, 2);
            AddSortHeader(zh ? "基础" : "Base",  3, 3);
            AddSortHeader(zh ? "上限" : "Cap",   4, 4);
            AddSortHeader("+/-",   5, 5);
            AddSortHeader(zh ? "锁定" : "Lock",  6, 6);

            if (_showGroups)
                BuildGroupedRows(grid);
            else
                for (int i = 0; i < sortedIndices.Length; i++)
                    AddSkillRow(skills[sortedIndices[i]], i + 1, grid);

            gridPanel.Widgets.Add(grid);
        }

        // ── Toolbar ─────────────────────────────────────────────────────────
        var toolbar = new HorizontalStackPanel { Spacing = 4 };

        toolbar.Widgets.Add(new MyraButton(zh ? "全升" : "All Up", () =>
        {
            for (int i = 0; i < skills.Length; i++)
                if(skills[i].Lock != Lock.Up)
                    GameActions.ChangeSkillLockStatus((ushort)i, (byte)Lock.Up);
            AsyncNetClient.Socket.Send_SkillsRequest(player.Serial);
        }));

        toolbar.Widgets.Add(new MyraButton(zh ? "全降" : "All Down", () =>
        {
            for (int i = 0; i < skills.Length; i++)
                if(skills[i].Lock != Lock.Down)
                    GameActions.ChangeSkillLockStatus((ushort)i, (byte)Lock.Down);
            AsyncNetClient.Socket.Send_SkillsRequest(player.Serial);
        }));

        toolbar.Widgets.Add(new MyraButton(zh ? "全锁" : "All Lock", () =>
        {
            for (int i = 0; i < skills.Length; i++)
                if(skills[i].Lock != Lock.Locked)
                    GameActions.ChangeSkillLockStatus((ushort)i, (byte)Lock.Locked);
            AsyncNetClient.Socket.Send_SkillsRequest(player.Serial);
        }));

        toolbar.Widgets.Add(new MyraLabel("|", MyraLabel.TextStyle.P));

        toolbar.Widgets.Add(new MyraButton(zh ? "重置增减" : "Reset +/-", () =>
        {
            for (int i = 0; i < skills.Length; i++)
                if (skills[i] != null) skills[i].BaseAtLogin = skills[i].Base;
            BuildGrid();
        }) { Tooltip = zh ? "以当前基础值为基准，重新统计技能增减" : "Reset the +/- column baseline to current values" });

        toolbar.Widgets.Add(new MyraButton(zh ? "复制全部" : "Copy All", () =>
        {
            var sb = new StringBuilder();
            sb.AppendLine("Name\tValue\tBase\tCap\t+/-\tLock");
            for (int i = 0; i < sortedIndices.Length; i++)
            {
                int idx = sortedIndices[i];
                if (idx >= skills.Length) continue;
                Skill? skill = skills[idx];
                if (skill == null) continue;
                float d = skill.Base - skill.BaseAtLogin;
                string lockStr = skill.Lock switch
                {
                    Lock.Up     => "Up",
                    Lock.Down   => "Down",
                    Lock.Locked => "Locked",
                    _           => "?"
                };
                sb.AppendLine($"{skill.Name}\t{skill.Value:F1}\t{skill.Base:F1}\t{skill.Cap:F1}\t{d:F1}\t{lockStr}");
            }
            sb.ToString().CopyToClipboard();
            GameActions.Print(zh ? "技能已复制到剪贴板。" : "Skills copied to clipboard.", Constants.HUE_SUCCESS);
        }) { Tooltip = zh ? "以制表符分隔的英文格式复制全部技能" : "Copy all skills to clipboard as tab-separated text" });

        toolbar.Widgets.Add(new MyraLabel("|", MyraLabel.TextStyle.P));

        toolbar.Widgets.Add(MyraCheckButton.CreateWithCallback(_showGroups, b =>
        {
            _showGroups = b;
            BuildGrid();
        }, zh ? "显示分组" : "Show Groups"));

        toolbar.Widgets.Add(new MyraLabel("|", MyraLabel.TextStyle.P));

        _resort = SortSkills;
        _rebuild = BuildGrid;

        SortSkills();
        BuildGrid();

        float baseSum = 0f, capSum = 0f;
        for (int i = 0; i < skills.Length; i++)
            if (skills[i] != null) { baseSum += skills[i].Base; capSum += skills[i].Cap; }
        _totalLabel = new MyraLabel(Total(baseSum, capSum), MyraLabel.TextStyle.P);
        toolbar.Widgets.Add(_totalLabel);

        Widgets.Add(toolbar);
        Widgets.Add(new ScrollViewer { MaxHeight = 500, Content = gridPanel });
    }

    private static string Total(float value, float cap) =>
        TazLang.IsSimplifiedChinese ? $"合计 {value:F1} / {cap:F1}" : $"Total: {value:F1} / {cap:F1}";

    public void UpdateSkills()
    {
        _resort?.Invoke();
        _rebuild?.Invoke();

        if (_totalLabel != null && _skills != null)
        {
            float baseSum = 0f, capSum = 0f;
            for (int i = 0; i < _skills.Length; i++)
                if (_skills[i] != null) { baseSum += _skills[i].Base; capSum += _skills[i].Cap; }
            _totalLabel.Text = Total(baseSum, capSum);
        }
    }
}
