// SPDX-License-Identifier: BSD-2-Clause

using System;
using System.Diagnostics;
using System.IO;
using ClassicUO.Game.GameObjects;

namespace ClassicUO.Game.Data
{
    // Records the actual player draw state before changing animation assets or timing.
    internal static class PlayerAnimationCapture
    {
        private static StreamWriter _writer;
        private static DateTime _stopAtUtc;
        private static string _path;

        public static bool IsActive => _writer != null;

        public static string Start()
        {
            Stop();
            string directory = Path.Combine(AppContext.BaseDirectory, "Data", "Logs", "PlayerAnimation");
            Directory.CreateDirectory(directory);
            _path = Path.Combine(directory, $"player-{DateTime.UtcNow:yyyyMMdd-HHmmss-fff}.csv");
            _writer = new StreamWriter(_path, false) { AutoFlush = true };
            _writer.WriteLine("utc,monotonicTicks,mapX,mapY,mapZ,drawX,drawY,offsetX,offsetY,offsetZ,bodyGraphic,animationGroup,frameIndex,displayDirection,sourceDirection,mirrored,mounted,sitting");
            _stopAtUtc = DateTime.UtcNow.AddSeconds(30);
            return _path;
        }

        public static string Stop()
        {
            if (_writer == null)
                return null;

            _writer.Dispose();
            _writer = null;
            string path = _path;
            _path = null;
            return path;
        }

        public static void Record(Mobile player, int drawX, int drawY, ushort bodyGraphic,
            byte group, byte frame, byte displayDirection, byte sourceDirection,
            bool mirrored, bool mounted, bool sitting)
        {
            if (_writer == null || !player.IsPlayer)
                return;

            DateTime now = DateTime.UtcNow;
            if (now >= _stopAtUtc)
            {
                Stop();
                return;
            }

            try
            {
                _writer.WriteLine(FormattableString.Invariant(
                    $"{now:O},{Stopwatch.GetTimestamp()},{player.X},{player.Y},{player.Z},{drawX},{drawY},{player.Offset.X},{player.Offset.Y},{player.Offset.Z},{bodyGraphic},{group},{frame},{displayDirection},{sourceDirection},{mirrored},{mounted},{sitting}"));
            }
            catch (IOException)
            {
                Stop();
            }
        }
    }
}
