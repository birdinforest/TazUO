using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using ClassicUO.Configuration;
using ClassicUO.Game;
using ClassicUO.Game.Managers;
using ClassicUO.Game.UI.MyraWindows;
using ClassicUO.Utility.Logging;

namespace ClassicUO.Network.PacketHandlers.Helpers;

internal sealed record QuestJournalEntry(string Id, string Title, string Summary, string Body,
    bool Completed, int AbandonCost, bool CanCancelChain, bool CanCancelSingle, bool CanToggleQuestItems,
    IReadOnlyList<QuestJournalEntry> Clues);

internal static class QuestJournalPackets
{
    private const string Snapshot = "EXPEDITION-QUEST-JOURNAL:2:";
    private const string StoryUpdate = "EXPEDITION-QUEST-STORY:2:";
    private const string CompressedSnapshot = "EXPEDITION-QUEST-JOURNAL:2Z:";
    private const string CompressedStoryUpdate = "EXPEDITION-QUEST-STORY:2Z:";
    private const int MaxEncodedChars = 16000;
    private const int MaxPayloadBytes = 65536;
    private const int SubscribeButton = 27101;

    private static List<QuestJournalEntry> _snapshot;
    private static bool _chinese, _canManage;

    private static bool UseNewQuestLog => ProfileManager.CurrentProfile?.UseNewQuestLog == true;

    static QuestJournalPackets()
    {
        ProfileManager.CurrentProfilePropertyChanged += (_, args) =>
        {
            if (args.PropertyName == nameof(Profile.UseNewQuestLog) && !UseNewQuestLog)
                Clear();
        };
    }

    internal static void Clear()
    {
        _snapshot = null;
        UIManager.GetGump<QuestJournalWindow>()?.Dispose();
        UIManager.GetGump<QuestJournalDetail>()?.Dispose();
        UIManager.ForEach<QuestJournalConfirm>(static confirm => confirm.Dispose());
    }

    internal static void OpenCached()
    {
        if (UseNewQuestLog && _snapshot != null)
            QuestJournalWindow.Open(new List<QuestJournalEntry>(_snapshot), _chinese, _canManage);
    }

    internal static bool TryReceive(World world, uint serial, uint type, string[] lines)
    {
        if (world.Player == null)
            return false;

        foreach (string line in lines)
        {
            if (line == null)
                continue;

            bool update = line.StartsWith(StoryUpdate, StringComparison.Ordinal)
                || line.StartsWith(CompressedStoryUpdate, StringComparison.Ordinal);
            string plainPrefix = update ? StoryUpdate : Snapshot;
            string compressedPrefix = update ? CompressedStoryUpdate : CompressedSnapshot;
            bool compressed = line.StartsWith(compressedPrefix, StringComparison.Ordinal);
            string prefix = compressed ? compressedPrefix : plainPrefix;
            if (!compressed && !line.StartsWith(plainPrefix, StringComparison.Ordinal))
                continue;

            if (!UseNewQuestLog)
            {
                // A connection subscribed before the toggle may still receive hidden story gumps.
                if (update)
                    AsyncNetClient.Socket.Send_GumpResponse(world, serial, type, 0, null, null);
                return update;
            }

            try
            {
                var (chinese, canManage, rows) = Decode(line.AsSpan(prefix.Length), compressed, update);
                if (!update && chinese && QuestJournalWindow.ChineseFont(0) == null)
                {
                    Log.Warn("No Chinese font could be loaded for the Quest Log; showing the classic journal.");
                    return false;
                }

                if (update)
                {
                    var story = rows.Count == 0 ? null : rows[0];
                    if (_snapshot != null)
                    {
                        _snapshot.RemoveAll(row => row.Id == "fe");
                        if (story != null)
                            _snapshot.Insert(0, story);
                    }
                    UIManager.GetGump<QuestJournalWindow>()?.UpdateStory(story);
                    UIManager.GetGump<QuestJournalDetail>()?.UpdateStory(story);
                }
                else
                {
                    _snapshot = rows;
                    _chinese = chinese;
                    _canManage = canManage;
                    OpenCached();
                    UIManager.GetGump<QuestJournalDetail>()?.UpdateEntry(rows);
                }

                AsyncNetClient.Socket.Send_GumpResponse(world, serial, type, update ? 0 : SubscribeButton, null, null);
                return true;
            }
            catch (Exception ex) when (ex is FormatException or InvalidDataException or IOException or ArgumentException)
            {
                Log.Warn($"Could not read quest journal: {ex.Message}");
                if (update)
                    AsyncNetClient.Socket.Send_GumpResponse(world, serial, type, 0, null, null);
                return update;
            }
        }

        return false;
    }

    internal static (bool Chinese, bool CanManage, List<QuestJournalEntry> Rows) Decode(
        ReadOnlySpan<char> encoded, bool compressed, bool update)
    {
        if (encoded.Length > MaxEncodedChars)
            throw new InvalidDataException("Quest journal payload is too large.");

        using var wire = new MemoryStream(Convert.FromBase64String(encoded.ToString()));
        using var expanded = new MemoryStream();
        if (compressed)
        {
            using var inflater = new DeflateStream(wire, CompressionMode.Decompress);
            Span<byte> chunk = stackalloc byte[4096];
            int count;
            while ((count = inflater.Read(chunk)) > 0)
            {
                if (expanded.Length + count > MaxPayloadBytes)
                    throw new InvalidDataException("Quest journal payload is too large.");
                expanded.Write(chunk[..count]);
            }
            expanded.Position = 0;
        }

        using var reader = new BinaryReader(compressed ? expanded : wire);
        bool chinese = reader.ReadBoolean();
        bool canManage = reader.ReadBoolean();
        var rows = ReadRows(reader, depth: 0);
        if (reader.BaseStream.Position != reader.BaseStream.Length ||
            (update && (rows.Count > 1 || rows.Exists(row => row.Id != "fe"))))
            throw new InvalidDataException("Invalid quest journal payload.");

        return (chinese, canManage, rows);
    }

    private static List<QuestJournalEntry> ReadRows(BinaryReader reader, int depth)
    {
        int count = reader.ReadInt32();
        if (count < 0 || count > 128 || (depth == 2 && count != 0))
            throw new InvalidDataException("Invalid quest journal row count.");

        var rows = new List<QuestJournalEntry>(count);
        for (int i = 0; i < count; i++)
        {
            string id = reader.ReadString();
            string title = reader.ReadString();
            string summary = reader.ReadString();
            string body = reader.ReadString();
            bool completed = reader.ReadBoolean();
            int abandonCost = reader.ReadInt32();
            bool canCancelChain = reader.ReadBoolean();
            bool canCancelSingle = reader.ReadBoolean();
            bool canToggleQuestItems = reader.ReadBoolean();
            var clues = ReadRows(reader, depth + 1);
            rows.Add(new QuestJournalEntry(id, title, summary, body, completed, abandonCost,
                canCancelChain, canCancelSingle, canToggleQuestItems, clues));
        }
        return rows;
    }
}
