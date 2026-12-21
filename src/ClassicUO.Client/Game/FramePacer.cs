// SPDX-License-Identifier: BSD-2-Clause

using System;
using System.Diagnostics;

namespace ClassicUO.Game;

// Absolute draw deadlines in Stopwatch ticks. Update and the event pump can
// continue to run between draws, including at the reduced background rate.
internal sealed class FramePacer
{
    private static readonly long BackgroundInterval = Ticks(217);
    private static readonly long FineWait = Ticks(2);
    private long _foregroundInterval;
    private long _interval;
    private long _deadline;
    private long _correction;
    private long _drawStart;
    private long _drawEstimate;
    private bool _pending;
    private bool _syncToDisplay;

    public bool DisplayPaced => _syncToDisplay && _interval == _foregroundInterval;

    private static long Ticks(double ms) => (long)Math.Round(ms * Stopwatch.Frequency / 1000);

    // The video settings and -syncfps accept integers. Keep the precise rate
    // for the clock so e.g. 59.94 Hz uses a nominal 60 fps cap without drift.
    public static int NominalRate(double hz) => hz > 0 ? (int)Math.Round(hz) : 0;

    public void SetInterval(double ms, double synchronizedHz = 0)
    {
        long displayInterval = synchronizedHz > 0 ? Ticks(1000 / synchronizedHz) : 0;
        long requested = Ticks(ms);
        _syncToDisplay = displayInterval >= requested;
        _foregroundInterval = Math.Max(requested, displayInterval);
        Reset();
    }

    public void Reset()
    {
        _interval = 0;
        _drawStart = _drawEstimate = 0;
        _pending = false;
    }

    public bool Schedule(long now, bool reduced, bool unavailable = false)
    {
        if (unavailable)
        {
            // Keep the event/update loop alive but do not acquire an invisible
            // swapchain image. Resume immediately, never replay missed frames.
            Reset();
            return false;
        }
        long interval = reduced ? BackgroundInterval : _foregroundInterval;
        if (interval != _interval)
        {
            _drawStart = _drawEstimate = 0;
            _interval = interval;
            _deadline = now;
            _correction = 0;
        }

        _pending = _deadline - now <= FineWait;
        return _pending;
    }

    public long Remaining(long now) => _pending ? Math.Max(0, _deadline - now) : 0;

    // Immediate presentation experiment. Borrow only idle time from this
    // frame. Never grow the queue, shift the next draw or delay a late submit.
    public long SubmissionDelay(long now)
    {
        long start = _drawStart;
        _drawStart = 0;
        if (start == 0 || _syncToDisplay || _interval != _foregroundInterval ||
            _interval < Ticks(1000d / 120) || _interval > Ticks(1000d / 80)) return 0;

        long elapsed = now - start;
        long slack = _deadline - now - FineWait;
        if (elapsed <= 0 || slack <= 0)
        {
            _drawEstimate = 0;
            return 0;
        }
        if (_drawEstimate == 0)
        {
            _drawEstimate = elapsed;
            return 0;
        }
        long target = _drawEstimate + Ticks(.6);
        _drawEstimate += (elapsed - _drawEstimate) / 8;
        return Math.Clamp(target - elapsed, 0, Math.Min(Ticks(1), slack));
    }

    public void OnPresent(long start, long end)
    {
        // On a synchronized Metal swapchain an early CPU can spend most of a
        // refresh blocked in nextDrawable. Shift a fraction of that wait to
        // before Draw, where the game can still process input and packets.
        // Leave slow draws and stalls alone. Never add a full refresh of delay.
        long wait = end - start;
        if (wait > FineWait) _drawEstimate = 0;
        if (DisplayPaced && wait > _interval / 6 &&
            start < _deadline - _interval / 2 && end < _deadline + _interval / 2)
            _deadline += Math.Min(wait / 2, _interval / 5);
    }

    public void OnDraw(long now)
    {
        // FNA may redraw the window without calling Update.
        _drawStart = _pending ? now : 0;
        if (!_pending) return;
        _pending = false;

        // Keep a fixed clock. After a late wake, carry half the error into
        // the next deadline so recovery doesn't alternate long/short frames.
        // Drop a full missed interval instead of drawing a catch-up burst.
        long scheduled = _deadline - _correction;
        if (now - scheduled >= _interval) scheduled = now;
        _correction = Math.Max(0, now - scheduled) / 2;
        _deadline = scheduled + _interval + _correction;
    }
}
