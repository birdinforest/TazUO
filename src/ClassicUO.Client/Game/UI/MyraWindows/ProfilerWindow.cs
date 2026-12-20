using System;
using System.Collections.Generic;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using ClassicUO.Game.Managers;
using ClassicUO.Game.UI.Controls;
using ClassicUO.Game.UI.MyraWindows.Widgets;
using ClassicUO.Utility;
using Myra.Graphics2D;
using Myra.Graphics2D.UI;

namespace ClassicUO.Game.UI.MyraWindows
{
    public class ProfilerWindow : MyraControl
    {
        private const uint UPDATE_INTERVAL = 1000;
        private const int PageSize = 8;
        private readonly List<Profiler.ProfileData> _rows = new();
        private readonly StringBuilder _text = new(640);
        private int _page;
        private static readonly string[] SortFields = ["Avg", "Peak", "Last", "Name"];
        private readonly MyraButton _sortButton;
        private readonly MyraButton _orderButton;
        private int _sortField;
        private bool _ascending;

        private readonly MyraLabel _display;
        private readonly MyraButton _toggleButton;
        private readonly MyraLabel _statsLabel;
        private readonly MyraLabel _queueLabel;
        private uint _lastUpdate;

        private readonly CancellationTokenSource _cpuCts = new();
        private static volatile float _cpuPercent;

        // The command path never constructs a Myra desktop. Freeze before
        // formatting or writing a snapshot so the export cannot pollute it.
        internal static void Command(World world, string[] args)
        {
            string mode = args.Length > 1 ? args[1].ToLowerInvariant() : "help";
            switch (mode)
            {
                case "start":
                case "detail":
                    foreach (IGui g in UIManager.Gumps)
                        if (g is ProfilerWindow window)
                        {
                            window.Dispose();
                            break;
                        }
                    Profiler.Start(mode == "detail");
                    GameActions.Print(world, $"Profiler started ({mode}). Use -profileframes save to finish.");
                    return;
                case "stop":
                    Profiler.Enabled = false;
                    GameActions.Print(world, "Profiler paused.");
                    return;
                case "reset":
                    Profiler.Reset();
                    return;
                case "show":
                    Show();
                    return;
                case "save":
                    if (Profiler.FrameCount == 0)
                    {
                        GameActions.Print(world, "No complete frames.");
                        return;
                    }
                    Profiler.Enabled = false;
                    try
                    {
                        string folder = System.IO.Path.Combine(Configuration.ProfileManager.ProfilePath, "Profiler");
                        System.IO.Directory.CreateDirectory(folder);
                        string file = System.IO.Path.Combine(folder, $"frames-{DateTime.UtcNow:yyyyMMdd-HHmmss-fff}.txt");
                        System.IO.File.WriteAllText(file, $"TazUO Profiler Output\nMemory: {Environment.WorkingSet / 1048576d:F1} MB\n{Profiler.Report()}");
                        GameActions.Print(world, $"Profiler saved: {file}");
                    }
                    catch (Exception e) when (e is System.IO.IOException or UnauthorizedAccessException)
                    {
                        GameActions.Print(world, $"Profiler export failed: {e.Message}");
                    }
                    return;
                default:
                    GameActions.Print(world, "Usage: -profileframes start|detail|reset|stop|save|show");
                    return;
            }
        }

        public static void Show()
        {
            foreach (IGui g in UIManager.Gumps)
            {
                if (g is ProfilerWindow w)
                {
                    w.BringOnTop();
                    return;
                }
            }
            UIManager.Add(new ProfilerWindow());
        }

        public ProfilerWindow() : base("Profiler")
        {
            _toggleButton = new MyraButton(GetToggleLabel(), OnToggle);

            var buttons = new HorizontalStackPanel { Spacing = MyraStyle.STANDARD_SPACING };
            buttons.Widgets.Add(_toggleButton);
            buttons.Widgets.Add(new MyraButton("Reset", () => { Profiler.Reset(); ShowPage(0); }));
            buttons.Widgets.Add(new MyraButton("Clear Action Queue", () => ObjectActionQueue.Instance.Clear()));
            buttons.Widgets.Add(new MyraButton("Copy Output", CopyToClipboard));

            _statsLabel = new MyraLabel(GetStatsLabel(), MyraLabel.TextStyle.P);
            _queueLabel = new MyraLabel(GetQueueLabel(), MyraLabel.TextStyle.P);

            // Only one persistent text widget for timings. Building one widget per
            // cell also made the cost of measuring a scene grow with its scope count.
            _display = new MyraLabel(string.Empty, MyraLabel.TextStyle.P) { Width = 540 };
            var navigation = new HorizontalStackPanel { Spacing = MyraStyle.STANDARD_SPACING };
            navigation.Widgets.Add(new MyraButton("Summary", () => ShowPage(0)));
            navigation.Widgets.Add(new MyraButton("Details", () => ShowPage(1)));
            navigation.Widgets.Add(new MyraButton("Previous", () => ShowPage(_page - 1)));
            navigation.Widgets.Add(new MyraButton("Next", () => ShowPage(_page + 1)));

            _sortButton = new MyraButton("Sort: Avg", ChangeSort);
            _orderButton = new MyraButton("Desc", ReverseSort);
            navigation.Widgets.Add(_sortButton);
            navigation.Widgets.Add(_orderButton);

            var root = new VerticalStackPanel
            {
                Spacing = MyraStyle.STANDARD_SPACING,
                Padding = new Thickness(4),
            };
            root.Widgets.Add(buttons);
            root.Widgets.Add(_statsLabel);
            root.Widgets.Add(_queueLabel);
            root.Widgets.Add(navigation);
            root.Widgets.Add(_display);

            UpdateDisplay();
            SetRootContent(root);
            CenterInViewPort();

            _ = MonitorCpuAsync(_cpuCts.Token);
        }

        /// <summary>
        /// Continuously samples CPU usage in the background. The loop ends when the
        /// window is disposed and its <see cref="CancellationTokenSource"/> is cancelled,
        /// so no task is left running after the window closes.
        /// </summary>
        private async Task MonitorCpuAsync(CancellationToken token)
        {
            const int sampleWindowMs = 500;

            while (!token.IsCancellationRequested)
            {
                try
                {
                    Environment.ProcessCpuUsage startSnapshot = Environment.CpuUsage;
                    DateTime startTime = DateTime.UtcNow;

                    await Task.Delay(sampleWindowMs, token);

                    Environment.ProcessCpuUsage endSnapshot = Environment.CpuUsage;
                    DateTime endTime = DateTime.UtcNow;

                    TimeSpan cpuTimeUsed = endSnapshot.TotalTime - startSnapshot.TotalTime;
                    TimeSpan realTimeElapsed = endTime - startTime;

                    double cpuPercent = realTimeElapsed.TotalMilliseconds > 0
                        ? (cpuTimeUsed.TotalMilliseconds / realTimeElapsed.TotalMilliseconds) / Environment.ProcessorCount * 100
                        : 0.0;

                    _cpuPercent = (float)Math.Clamp(Math.Round(cpuPercent, 2), 0.0, 100.0);
                }
                catch (OperationCanceledException)
                {
                    break;
                }
            }
        }

        private static string GetStatsLabel()
        {
            double memoryMb = Environment.WorkingSet / (1024.0 * 1024.0);
            return $"Memory: {memoryMb:F1} MB    CPU: {_cpuPercent:F2}%";
        }

        private static string GetQueueLabel() =>
            $"Global Action Queue: {ObjectActionQueue.Instance.GetCurrentQueuedCount}    Main Thread Queue: {MainThreadQueue.Count}";

        private void OnToggle()
        {
            Profiler.Enabled = !Profiler.Enabled;
            ShowPage(0);
        }

        private static string GetToggleLabel() =>
            Profiler.Enabled ? "Disable Profiler" : "Enable Profiler";

        private static void CopyToClipboard()
        {
            Clipboard.SetClipboardText($"TazUO Profiler Output\n{GetStatsLabel()}\n{Profiler.Report()}");
            GameActions.Print("Copied to clipboard!", Constants.HUE_SUCCESS);
        }

        public override void Update()
        {
            base.Update();

            // The close button (X) disposes through the base class without routing
            // through Dispose(), so stop the CPU monitor here too once disposed.
            if (IsDisposed)
            {
                StopCpuMonitor();
                return;
            }

            if (Time.Ticks - _lastUpdate > UPDATE_INTERVAL)
            {
                _lastUpdate = Time.Ticks;
                using var refresh = Profiler.Measure("ProfilerRefresh");
                _statsLabel.Text = GetStatsLabel();
                _queueLabel.Text = GetQueueLabel();
                UpdateDisplay();
            }
        }

        public override void Dispose()
        {
            StopCpuMonitor();
            base.Dispose();
        }

        private void StopCpuMonitor()
        {
            if (_cpuCts.IsCancellationRequested)
                return;

            _cpuCts.Cancel();
            _cpuCts.Dispose();
        }

        private void ChangeSort()
        {
            _sortField = (_sortField + 1) % SortFields.Length;
            _sortButton.Text = "Sort: " + SortFields[_sortField];
            ShowPage(1);
        }

        private void ReverseSort()
        {
            _ascending = !_ascending;
            _orderButton.Text = _ascending ? "Asc" : "Desc";
            ShowPage(1);
        }

        private int CompareRows(Profiler.ProfileData a, Profiler.ProfileData b)
        {
            int result = _sortField switch
            {
                1 => a.PeakTime.CompareTo(b.PeakTime),
                2 => a.LastTime.CompareTo(b.LastTime),
                3 => string.CompareOrdinal(a.Context[^1], b.Context[^1]),
                _ => a.AverageTime.CompareTo(b.AverageTime)
            };
            return _ascending ? result : -result;
        }

        private void ShowPage(int page)
        {
            _page = Math.Max(0, page);
            UpdateDisplay();
        }

        private void UpdateDisplay()
        {
            _toggleButton.Text = GetToggleLabel();
            var data = Profiler.AllFrameData;
            if (Profiler.FrameCount == 0)
            {
                _display.Text = Profiler.Enabled ? "Waiting for a complete frame." : "Profiler is disabled.";
                return;
            }

            _text.Clear();
            if (!Profiler.Enabled) _text.Append("Paused   ");
            _text.AppendLine($"Frame avg {Profiler.AverageFrameTime:F2} ms    Last {Profiler.LastFrameTimeMS:F2} ms    Frames {Profiler.FrameCount}");
            int pages = (data.Count + PageSize - 1) / PageSize;
            _page = Math.Min(_page, pages);
            if (_page == 0)
            {
                _text.AppendLine($"Draw {Profiler.GetContext("Draw").AverageTime:F2} ms    World {Profiler.GetContext("RenderWorld").AverageTime:F2} ms    UI {Profiler.GetContext("UIManagerDraw").AverageTime:F2} ms");
                _text.Append($"Update {Profiler.GetContext("Update").AverageTime:F2} ms    Present {Profiler.GetContext("Present").AverageTime:F2} ms");
            }
            else
            {
                _text.Append($"Page {_page}/{pages}    Avg / Peak / Last (ms)    % Frame");
                _rows.Clear();
                _rows.AddRange(data);
                _rows.Sort(CompareRows);
                int start = (_page - 1) * PageSize;
                for (int i = start; i < Math.Min(start + PageSize, data.Count); i++)
                {
                    var row = _rows[i];
                    double pct = Profiler.AverageFrameTime > 0 ? 100 * row.AverageTime / Profiler.AverageFrameTime : 0;
                    _text.AppendLine();
                    _text.Append($"{row.Context[^1]}    {row.AverageTime:F2} / {row.PeakTime:F2} / {row.LastTime:F2}    {pct:F1}%");
                }
            }
            _display.Text = _text.ToString();
        }
    }
}
