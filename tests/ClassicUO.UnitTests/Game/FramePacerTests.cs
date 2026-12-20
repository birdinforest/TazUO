// SPDX-License-Identifier: BSD-2-Clause

using System;
using System.Diagnostics;
using ClassicUO.Game;
using Xunit;

namespace ClassicUO.UnitTests.Game;

public class FramePacerTests
{
    private static long Ticks(double ms) => (long)Math.Round(Stopwatch.Frequency * ms / 1000);

    [Fact]
    public void ShortWakeDelaysDoNotAccumulateAt90Fps()
    {
        var pacer = new FramePacer();
        pacer.SetInterval(1000d / 90);
        long interval = Ticks(1000d / 90);
        long due = Stopwatch.Frequency;
        Assert.True(pacer.Schedule(due, false));
        for (int i = 0; i < 900; i++)
        {
            pacer.OnDraw(due + Ticks(.25));
            Assert.False(pacer.Schedule(due + Ticks(1), false));
            due += interval;
            Assert.True(pacer.Schedule(due - Ticks(1), false));
            Assert.Equal(Ticks(1) + Ticks(.25) / 2, pacer.Remaining(due - Ticks(1)));
            Assert.Equal(Ticks(.25) / 2, pacer.Remaining(due));
            Assert.Equal(0, pacer.Remaining(due + Ticks(.25) / 2 + 1));
        }
    }

    [Fact]
    public void RecoverySpreadsALateWakeAcrossSuccessiveFrames()
    {
        var pacer = new FramePacer();
        pacer.SetInterval(10);
        Assert.True(pacer.Schedule(0, false));
        pacer.OnDraw(0);
        Assert.True(pacer.Schedule(Ticks(14), false));
        pacer.OnDraw(Ticks(14));
        Assert.True(pacer.Schedule(Ticks(21), false));
        Assert.Equal(Ticks(1), pacer.Remaining(Ticks(21)));
        pacer.OnDraw(Ticks(22));
        Assert.True(pacer.Schedule(Ticks(30), false));
        Assert.Equal(Ticks(1), pacer.Remaining(Ticks(30)));
    }

    [Fact]
    public void PresentStallDoesNotTriggerCatchUpBurst()
    {
        var pacer = new FramePacer();
        pacer.SetInterval(10);
        Assert.True(pacer.Schedule(0, false));
        pacer.OnDraw(0);
        Assert.True(pacer.Schedule(Ticks(19), false));
        pacer.OnDraw(Ticks(19));
        Assert.False(pacer.Schedule(Ticks(20), false));
        Assert.True(pacer.Schedule(Ticks(24), false));

        // A long pause after Update, before entering Draw.
        pacer.OnDraw(Ticks(250));
        Assert.False(pacer.Schedule(Ticks(251), false));
        Assert.True(pacer.Schedule(Ticks(259), false));
        Assert.Equal(Ticks(1), pacer.Remaining(Ticks(259)));
    }

    [Fact]
    public void BackgroundRateAndWindowRedrawDoNotDelayTheFirstForegroundFrame()
    {
        var pacer = new FramePacer();
        pacer.SetInterval(1000d / 90);
        Assert.True(pacer.Schedule(0, false));
        pacer.OnDraw(0);
        Assert.True(pacer.Schedule(Ticks(3), true));
        pacer.OnDraw(Ticks(3));
        pacer.OnDraw(Ticks(7)); // FNA window redraw without an Update
        Assert.False(pacer.Schedule(Ticks(210), true));
        Assert.True(pacer.Schedule(Ticks(219), true));
        Assert.Equal(Ticks(1), pacer.Remaining(Ticks(219)));
        pacer.OnDraw(Ticks(220));
        Assert.True(pacer.Schedule(Ticks(224), false));
        Assert.Equal(0, pacer.Remaining(Ticks(224)));
        pacer.OnDraw(Ticks(224));
        Assert.False(pacer.Schedule(Ticks(225), false));
    }

    [Fact]
    public void ChangingTheLimitOrVSyncClearsThePendingWait()
    {
        var pacer = new FramePacer();
        pacer.SetInterval(80); // classic 12.5 fps
        Assert.True(pacer.Schedule(0, false));
        pacer.OnDraw(0);
        Assert.True(pacer.Schedule(Ticks(79), false));
        Assert.Equal(Ticks(1), pacer.Remaining(Ticks(79)));
        pacer.Reset();
        Assert.Equal(0, pacer.Remaining(Ticks(79)));
        Assert.True(pacer.Schedule(Ticks(79), false));
        pacer.OnDraw(Ticks(79));
        pacer.SetInterval(10);
        Assert.True(pacer.Schedule(Ticks(80), false));
        pacer.OnDraw(Ticks(80));
        Assert.True(pacer.Schedule(Ticks(89), false));
        Assert.Equal(Ticks(1), pacer.Remaining(Ticks(89)));
    }

    [Theory]
    [InlineData(0, false, 11.111111)]
    [InlineData(60, true, 16.666667)]
    [InlineData(90, true, 11.111111)]
    [InlineData(120, false, 11.111111)]
    public void SyncCanOnlyLimitAnEqualOrFasterCap(double displayHz, bool followsDisplay, double expectedMs)
    {
        var pacer = new FramePacer();
        pacer.SetInterval(1000d / 90, displayHz);
        Assert.True(pacer.Schedule(0, false));
        pacer.OnDraw(0);
        Assert.Equal(followsDisplay, pacer.DisplayPaced);
        long early = Ticks(expectedMs - 1);
        Assert.True(pacer.Schedule(early, false));
        Assert.InRange(pacer.Remaining(early), Ticks(1) - 1, Ticks(1) + 1);
        Assert.True(pacer.Schedule(early, true));
        Assert.False(pacer.DisplayPaced);
    }

    [Theory]
    [InlineData(50, 3, 18, 24)] // enough headroom, shift at most a fifth of one interval
    [InlineData(50, 3, 4, 20)]  // already close to the correct phase
    [InlineData(50, 13, 19, 20)] // little CPU headroom
    [InlineData(50, 3, 42, 20)] // stalled, no additional wait
    [InlineData(0, 3, 18, 20)]  // immediate presentation
    public void OnlyDisplayBoundFastFramesAdjustForPresent(double hz, int start, int end, int due)
    {
        var pacer = new FramePacer();
        pacer.SetInterval(20, hz);
        Assert.True(pacer.Schedule(0, false));
        pacer.OnDraw(0);
        pacer.OnPresent(Ticks(start), Ticks(end));
        Assert.True(pacer.Schedule(Ticks(due - 1), false));
        Assert.Equal(Ticks(1), pacer.Remaining(Ticks(due - 1)));
    }

    [Theory]
    [InlineData(59.94, 60)]
    [InlineData(89.91, 90)]
    [InlineData(119.88, 120)]
    public void IntegerCapUsesNearestRateWhileClockKeepsFractionalRefresh(double hz, int rate)
    {
        Assert.Equal(rate, FramePacer.NominalRate(hz));
        var pacer = new FramePacer();
        pacer.SetInterval(1000d / rate, hz);
        Assert.True(pacer.Schedule(0, false));
        pacer.OnDraw(0);
        long early = Ticks(1000d / hz) - Ticks(1);
        Assert.True(pacer.Schedule(early, false));
        Assert.True(pacer.DisplayPaced);
        Assert.Equal(Ticks(1), pacer.Remaining(early));
    }
}
