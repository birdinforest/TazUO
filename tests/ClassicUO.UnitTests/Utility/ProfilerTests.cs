using System;
using ClassicUO.Utility;
using Xunit;

namespace ClassicUO.UnitTests.Utility;

public sealed class ProfilerTests : IDisposable
{
    public ProfilerTests() => Profiler.Start(true);
    public void Dispose()
    {
        Profiler.Enabled = false;
        Profiler.Reset();
    }

    [Fact]
    public void CompleteFramesAggregateRepeatedCallsAndAgeOutInactiveContexts()
    {
        Profiler.BeginFrame();
        Profiler.EnterContext("Draw");
        for (int i = 0; i < 2; i++)
        {
            Profiler.EnterContext("Statics");
            Profiler.Count("Uploads", 3);
            Profiler.ExitContext("Statics");
        }
        Profiler.ExitContext("Draw");
        Profiler.EndFrame();
        var statics = Profiler.GetContext("Statics");
        Assert.Equal(2, Profiler.AllFrameData.Count);
        Assert.True(statics.LastTime > 0);
        Assert.Equal(statics.LastTime, statics.AverageTime);
        Assert.InRange(Profiler.GetContext("Draw").LastTime, statics.LastTime, Profiler.AverageFrameTime);
        Assert.Contains("# Draw > Statics > Uploads", Profiler.Report());
        double first = statics.LastTime;
        for (int i = 0; i < Profiler.ProfileTimeCount; i++)
        {
            Profiler.BeginFrame();
            Profiler.EndFrame();
            Assert.Equal(0, statics.LastTime);
            if (i == 0) Assert.Equal(first / 2, statics.AverageTime);
        }
        Assert.Equal(0, statics.AverageTime);
        Assert.Equal(first, statics.PeakTime);
    }

    [Fact]
    public void ResetInsideDrawDiscardsPartialInterval()
    {
        Profiler.BeginFrame();
        Profiler.EnterContext("Draw");
        Profiler.Reset();
        Profiler.ExitContext("Draw");
        Profiler.EndFrame();
        Assert.Empty(Profiler.AllFrameData);
        Assert.Equal(0, Profiler.FrameCount);
        Assert.Equal(0, Profiler.TrackedTime);
        Assert.Equal("No complete frames", Profiler.Report());
    }

    [Fact]
    public void LightModeRetainsAggregateAndFreezesCompleteFramesOnly()
    {
        Profiler.Start(false);
        Profiler.BeginFrame();
        Profiler.EnterContext("Network");
        Profiler.EnterPacketContext(42);
        Profiler.ExitPacketContext(42);
        Profiler.ExitContext("Network");
        Profiler.EndFrame();
        string snapshot = Profiler.Report();
        Assert.Contains("light", snapshot);
        Assert.Contains("Network", snapshot);
        Assert.DoesNotContain("Packet 0x2A", snapshot);
        Profiler.BeginFrame();
        Profiler.EnterContext("Network");
        Profiler.Enabled = false;
        Profiler.EndFrame();
        Assert.Equal(snapshot, Profiler.Report());

        Profiler.Start(true);
        Assert.Equal(0, Profiler.FrameCount);
        Profiler.BeginFrame();
        Profiler.EnterPacketContext(42);
        Profiler.ExitPacketContext(42);
        Profiler.EndFrame();
        Assert.Contains("Packet 0x2A", Profiler.Report());
        Assert.DoesNotContain("Network", Profiler.Report());
    }
}
