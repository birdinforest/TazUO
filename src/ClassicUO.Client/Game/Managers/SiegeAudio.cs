// SPDX-License-Identifier: BSD-2-Clause
using System;
using System.IO;
using System.Threading.Tasks;
using ClassicUO.Configuration;
using ClassicUO.Game.Scenes;
using ClassicUO.Utility.Logging;
using Microsoft.Xna.Framework.Audio;

namespace ClassicUO.Game.Managers;

// Only the local Sound recordings are used. Downloads and fallback sound IDs
// are deliberately absent; a missing clip leaves that voice silent.
internal sealed class SiegeAudio
{
    private readonly Voice _bell = new("bell");
    private readonly Voice _crowd = new("crowd", -.36f);
    private readonly Voice _muster = new("muster", .36f);
    private readonly Voice _storm = new("storm", loop: true);
    private readonly Voice _score = new("score", loop: true);
    private int _generation;
    private uint _alarmTime;
    private bool _alarm;
    private bool _alarmSeen;

    internal static (float Effects, float Music, float Storm) Levels(GlobalSettingsSave settings,
        bool focused, bool sheltered, bool weatherDisabled)
    {
        if (settings == null || !focused && !settings.ReproduceSoundsInBackground) return default;
        float effects = settings.EnableSound ? Math.Clamp(settings.SoundVolume / 250f, 0, 1) : 0;
        float music = settings.EnableMusic && settings.EnableCombatMusic ? Math.Clamp(settings.MusicVolume / 250f, 0, 1) : 0;
        return (effects, music, weatherDisabled || !settings.EnableRainSound ? 0 : effects * (sheltered ? .12f : .64f));
    }

    internal void Update(GlobalSettingsSave settings)
    {
        int generation = SiegeState.Generation;
        if (_generation != generation)
        {
            Stop();
            _alarmSeen = false;
            _generation = generation;
        }

        int wave = SiegeState.Wave;
        double elapsed = SiegeState.ElapsedSeconds;
        var (fx, music, rain) = Levels(settings, Client.Game.IsActive, GameScene.Instance?.SiegeIndoors == true,
            ProfileManager.CurrentProfile?.DisableWeather == true);

        // A 45-second warning has three brief cues. Walking back into the
        // same preparation cannot restart them; logout resets the session.
        if (wave == 0 && !_alarmSeen)
        {
            _alarmSeen = true;
            _alarm = elapsed < 2;
            _alarmTime = unchecked(Time.Ticks - (uint)(elapsed * 1000));
        }
        float age = unchecked(Time.Ticks - _alarmTime) * .001f;
        if (_alarm && wave == 0 && age < 21)
        {
            _bell.Cue(age, 9, fx);
            _crowd.Cue(age - 1, 20, fx * .8f * Math.Clamp((21 - age) / 10, 0, 1));
            _muster.Cue(age - 4, 13, fx * .85f * Math.Clamp((17 - age) / 5, 0, 1));
        }
        else
        {
            _bell.Stop();
            _crowd.Stop();
            _muster.Stop();
        }

        if (wave > 0)
        {
            bool duck = wave == 3 && elapsed is >= 7 and <= 11;
            float fade = wave == 1 ? Math.Clamp((float)elapsed / 4, 0, 1) : 1;
            _score.Play(music * (duck ? .14f : .35f) * fade);
        }
        else _score.Stop();

        if (wave == 3 && elapsed >= 6)
            _storm.Play(rain * Math.Clamp((float)(elapsed - 6) / 4, 0, 1));
        else _storm.Stop();
    }

    internal void ResetSession()
    {
        Stop();
        _alarmSeen = false;
    }

    internal void Stop()
    {
        _alarm = false;
        _bell.Stop();
        _crowd.Stop();
        _muster.Stop();
        _storm.Stop();
        _score.Stop();
    }

    private sealed class Voice(string name, float pan = 0, bool loop = false)
    {
        private Task<SoundEffect> _loading;
        private SoundEffectInstance _instance;
        private bool _suppressed;

        private SoundEffect Load()
        {
            string path = Path.Combine(AppContext.BaseDirectory, "Data", "Audio", "britain-siege-v1", name + ".wav");
            using var stream = File.OpenRead(path);
            return SoundEffect.FromStream(stream);
        }

        internal void Cue(float age, float duration, float volume)
        {
            if (age < 0) return;
            // One-shots cannot start late after mute, frame stalls or a slow disk.
            if (age >= duration || volume <= 0 || (_instance == null && age >= 2))
            {
                Stop();
                _suppressed = true;
                return;
            }
            Play(volume);
        }

        internal void Play(float volume)
        {
            if (volume <= 0)
            {
                Stop();
                return;
            }
            if (_suppressed) return;
            try
            {
                if (_instance == null)
                {
                    _loading ??= Task.Run(Load);
                    if (!_loading.IsCompleted) return;
                    _instance = _loading.GetAwaiter().GetResult().CreateInstance();
                    _instance.IsLooped = loop;
                    _instance.Pan = pan;
                    _instance.Volume = volume;
                    _instance.Play();
                    Log.Info($"Siege audio started {name} volume={volume:F2}");
                }
                else if (_instance.Volume != volume) _instance.Volume = volume;
            }
            catch (Exception ex)
            {
                Log.Warn($"Siege audio unavailable {name}: {ex.Message}");
                Stop();
                _suppressed = true;
            }
        }

        internal void Stop()
        {
            _suppressed = false;
            _instance?.Dispose();
            _instance = null;
            if (_loading == null) return;
            // Pending loads have no playback callback and cannot start obsolete voices.
            if (_loading.IsCompletedSuccessfully) _loading.Result.Dispose();
            else _ = _loading.ContinueWith(task =>
            {
                if (task.IsCompletedSuccessfully) task.Result.Dispose();
                else if (task.IsFaulted) Log.Warn($"Siege audio load failed: {task.Exception.Message}");
            }, TaskScheduler.Default);
            _loading = null;
        }
    }
}
