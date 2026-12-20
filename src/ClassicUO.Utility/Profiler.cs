// SPDX-License-Identifier: BSD-2-Clause

using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Text;
using ClassicUO.Utility.Logging;

namespace ClassicUO.Utility;

// Main-thread wall time. All series share one frame index, including frames with
// no hits. Repeated calls are accumulated before committing a sample.
public static class Profiler
{
    public const int ProfileTimeCount = 300;
    private static readonly List<(ProfileData Data, long Start)> Stack = new();
    private static readonly Dictionary<(ProfileData Parent, string Name, bool Count), ProfileData> Series = new();
    private static readonly ProfileData Frames = new(["Frame"]);
    private static long _start;
    private static int _thread;
    private static bool _enabled;
    private static readonly string[] PacketNames = new string[256];
    public static bool Detailed { get; private set; } = true;

    public static void Start(bool detailed)
    {
        Detailed = detailed;
        if (Enabled) Reset();
        else Enabled = true;
    }

    public static void EnterPacketContext(byte id)
    {
        if (Active && Detailed) EnterContext(PacketNames[id] ??= $"Packet 0x{id:X2}");
    }

    public static void ExitPacketContext(byte id)
    {
        if (Active && Detailed) ExitContext(PacketNames[id]);
    }
    public static List<ProfileData> AllFrameData { get; } = new();
    public static double LastFrameTimeMS => Frames.LastTime;
    public static double TrackedTime => Frames.TimeInContext;
    public static double AverageFrameTime => Frames.AverageTime;
    public static long FrameCount { get; private set; }
    public static bool Enabled
    {
        get => _enabled;
        set
        {
            if (_enabled == value) return;
            _enabled = value;
            if (value) Reset();
            else _start = 0;
        }
    }

    private static bool Active => Enabled && _start != 0 && _thread == Environment.CurrentManagedThreadId;
    private static ProfileData Current => Stack.Count == 0 ? null : Stack[^1].Data;

    public static void Reset()
    {
        Stack.Clear();
        Series.Clear();
        AllFrameData.Clear();
        FrameCount = _start = 0;
        Frames.Clear();
    }

    public static void BeginFrame()
    {
        if (!Enabled) return;
        _thread = Environment.CurrentManagedThreadId;
        _start = Stopwatch.GetTimestamp();
    }

    public static void EndFrame()
    {
        if (!Active) return;
        double elapsed = Stopwatch.GetElapsedTime(_start).TotalMilliseconds;
        _start = 0;
        Stack.Clear();
        Frames.Pending = elapsed;
        Frames.Commit();
        foreach (var data in Series.Values) data.Commit();
        FrameCount++;
    }

    private static ProfileData Find(string name, bool count = false, bool detail = false)
    {
        var key = (Current, name, count);
        if (!Series.TryGetValue(key, out var data))
        {
            data = new ProfileData(Current == null ? [name] : [.. Current.Context, name], count);
            Series.Add(key, data);
            if (!detail) AllFrameData.Add(data);
        }
        return data;
    }

    public static void EnterContext(string name)
    {
        if (Active) Stack.Add((Find(name), Stopwatch.GetTimestamp()));
    }

    public static void ExitContext(string name, bool errorNotInContext = false)
    {
        if (!Active) return;
        if (!InContext(name))
        {
            if (errorNotInContext) Log.Error($"Profiler context mismatch: {name}");
            return;
        }
        var (data, start) = Stack[^1];
        Stack.RemoveAt(Stack.Count - 1);
        data.Pending += Stopwatch.GetElapsedTime(start).TotalMilliseconds;
    }

    public static bool InContext(string name) => Active && Current?.Context[^1] == name;

    public static ProfileData GetContext(string name) =>
        AllFrameData.Find(d => d.Context[^1] == name) ?? ProfileData.Empty;

    // Flat details within the enclosing context. Nested measurements overlap.
    public static void Count(string name, int count = 1)
    {
        if (Active) Find(name, true, true).Pending += count;
    }

    public static Measurement Measure(string name) => Active ? new(Find(name, false, true)) : default;

    public readonly struct Measurement : IDisposable
    {
        private readonly ProfileData _data;
        private readonly long _start;
        internal Measurement(ProfileData data)
        {
            _data = data;
            _start = Stopwatch.GetTimestamp();
        }
        public void Dispose()
        {
            if (_data != null) _data.Pending += Stopwatch.GetElapsedTime(_start).TotalMilliseconds;
        }
    }

    public static string Report()
    {
        var sb = new StringBuilder();
        int n = (int)Math.Min(FrameCount, ProfileTimeCount);
        if (n == 0) return "No complete frames";
        double[] sorted = new double[n];
        for (int i = 0; i < n; i++) sorted[i] = Frames.At(i);
        Array.Sort(sorted);
        double Percentile(double p) => sorted[(int)Math.Ceiling(n * p) - 1];
        sb.AppendLine($"Profiler P1 | {(Detailed ? "detailed" : "light")} | per-frame totals | Peak since reset");
        sb.AppendLine($"Draw-to-draw wall ms (incl. present, waits and updates), {n}/{FrameCount} frames, P50 {Percentile(.50):F2} P95 {Percentile(.95):F2} P99 {Percentile(.99):F2}");
        sb.AppendLine("Inclusive CPU scopes overlap. # = counts/frame. BatchFlush includes driver waits, not GPU timestamps.");
        sb.AppendLine("Avg       Peak      Last    %Frame  Context");
        void Row(ProfileData d)
        {
            string share = d.IsCount || AverageFrameTime == 0 ? "-" : $"{100 * d.AverageTime / AverageFrameTime:F1}%";
            sb.AppendLine($"{d.AverageTime,8:F3} {d.PeakTime,9:F3} {d.LastTime,8:F3} {share,7}  {d}");
        }
        Row(Frames);
        foreach (var d in Series.Values) Row(d);
        // Same-frame evidence for the three longest intervals. Avoid logging
        // on the render thread at the moment of a spike.
        var slow = new List<int>(n);
        for (int i = 0; i < n; i++) slow.Add(i);
        slow.Sort((a, b) => Frames.At(b).CompareTo(Frames.At(a)));
        foreach (int age in slow.GetRange(0, Math.Min(3, n)))
        {
            sb.AppendLine($"Frame {FrameCount - age}: {Frames.At(age):F3} ms");
            foreach (var d in Series.Values)
                if (d.At(age) >= .1) sb.AppendLine($"  {d.At(age):F3} {d}");
        }
        return sb.ToString();
    }

    public sealed class ProfileData(string[] context, bool count = false)
    {
        public static readonly ProfileData Empty = new([]);
        private readonly double[] _values = new double[ProfileTimeCount];
        public readonly string[] Context = context;
        internal readonly bool IsCount = count;
        internal double Pending;
        public double PeakTime { get; private set; }
        public double LastTime => At(0);
        public double TimeInContext { get; private set; }
        public double AverageTime => TimeInContext / Math.Max(1, Math.Min(FrameCount, ProfileTimeCount));
        internal double At(int age) => _values[(FrameCount + ProfileTimeCount - 1 - age) % ProfileTimeCount];

        internal void Commit()
        {
            long index = FrameCount % ProfileTimeCount;
            TimeInContext = Math.Max(0, TimeInContext + Pending - _values[index]);
            _values[index] = Pending;
            PeakTime = Math.Max(PeakTime, Pending);
            Pending = 0;
        }

        internal void Clear()
        {
            Array.Clear(_values);
            Pending = TimeInContext = PeakTime = 0;
        }

        public override string ToString() => (IsCount ? "# " : "") + string.Join(" > ", Context);
    }
}
