// SPDX-License-Identifier: BSD-2-Clause

using System;
using ClassicUO.Game.GameObjects;
using Microsoft.Xna.Framework;

namespace ClassicUO.Game.WorldModels;

internal enum DragonFlightPhase : byte { Ground, TakingOff, Hovering, Flying, Ascending, Descending, Landing }
internal enum DragonFlightCommand : byte { Subscribe, Takeoff, Ascend, Descend, Land, FlyTo, Steer, Perform }
internal enum DragonGesture : byte { None, Roar, LookAround, Stretch, WingShake, FirePose }

internal sealed class DragonFlightState
{
    internal const int SnapshotInterval = 120;
    internal const int MaxAltitude = 120;
    internal readonly uint Dragon, Rider, Mount;
    internal readonly DragonFlightPhase Phase;
    internal readonly Vector3 Destination;
    internal readonly byte Direction;
    private readonly Vector3 _start;
    private readonly long _received;
    private readonly int _duration;
    private readonly int _phaseAge, _gestureAge;
    internal readonly DragonGesture Gesture;

    internal DragonFlightState(uint dragon, uint rider, uint mount, Vector3 position, byte direction,
        DragonFlightPhase phase, int phaseAge, long now, DragonFlightState previous,
        DragonGesture gesture = DragonGesture.None, int gestureAge = 0)
    {
        Dragon = dragon;
        Rider = rider;
        Mount = mount;
        Phase = phase;
        Destination = position;
        Direction = direction;
        _received = now;
        _phaseAge = phaseAge;
        Gesture = gesture;
        _gestureAge = gestureAge;
        bool interpolate = previous != null && previous.Rider == rider && IsFlightPose &&
            Vector3.DistanceSquared(previous.Destination, position) <= 2f;
        _start = interpolate ? previous.Position(now) : position;
        _duration = previous?.Destination == position ? 0 :
            phase == DragonFlightPhase.Flying ? SnapshotInterval * 2 : SnapshotInterval;
        if (interpolate && _duration == 0 && previous._duration > now - previous._received)
            _duration = (int)(previous._duration - (now - previous._received));
    }

    internal uint Subject => Rider != 0 ? Rider : Dragon;
    internal bool IsFlightPose => Phase != DragonFlightPhase.Ground;
    internal bool IsAboveSurface => IsFlightPose && Phase != DragonFlightPhase.Landing;
    internal float Age(long now) => (_phaseAge + now - _received) / 1000f;
    internal Vector3 Position(long now) =>
        _duration == 0 ? Destination :
        Vector3.Lerp(_start, Destination, Math.Clamp((now - _received) / (float)_duration, 0f, 1f));

    internal float GestureAge(long now) => (_gestureAge + now - _received) / 1000f;

    internal bool CanPerform(DragonGesture gesture) => Rider != 0 && Gesture == DragonGesture.None &&
        gesture is >= DragonGesture.Roar and <= DragonGesture.FirePose &&
        (Phase == DragonFlightPhase.Ground || (Phase == DragonFlightPhase.Hovering && gesture == DragonGesture.FirePose));

    internal bool CanUseFlightControl(DragonFlightCommand command) => Rider != 0 && command switch
    {
        DragonFlightCommand.Takeoff => Phase == DragonFlightPhase.Ground && Destination.Z < MaxAltitude,
        DragonFlightCommand.Ascend => IsAboveSurface && Destination.Z < MaxAltitude,
        DragonFlightCommand.Descend or DragonFlightCommand.Land => IsAboveSurface,
        _ => false
    };

    internal bool Matches(Mobile mobile) => mobile.Serial == Subject &&
        (Rider != 0 ? mobile.Mount?.Serial == Mount : mobile.Graphic == 0x003D);
}
