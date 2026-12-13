using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using ClassicUO.Utility;
using ClassicUO.Utility.Logging;

namespace ClassicUO.Configuration
{
    public static class TazLang
    {
        public const string SimplifiedChinese = "ZH";
        private const string ChineseResource = "ClassicUO.Configuration.language.ZH.ini";
        private static readonly bool HasBundledChinese =
            typeof(TazLang).Assembly.GetManifestResourceInfo(ChineseResource) != null;

        internal static string DefaultLanguage => HasBundledChinese ? SimplifiedChinese : "EN";

        internal static bool IsSimplifiedChinese { get; private set; }

        private static Dictionary<string, string> _strings = new(StringComparer.Ordinal);

        /// <summary>
        /// Returns the localized string for <paramref name="key"/>, or
        /// <paramref name="fallback"/> if the key is not found.
        /// </summary>
        public static string Get(string key, string fallback = "") => _strings.GetValueOrDefault(key, fallback);

        /// <summary>Prefers the selected UI translation for legacy, client-owned screens.</summary>
        internal static string GetClientUiCliloc(int id, string key, string fallback = "")
        {
            string text = Get(key, fallback);
            return IsSimplifiedChinese ? text : Client.Game.UO.FileManager.Clilocs.GetString(id, text);
        }

        /// <summary>
        /// Returns the localized string for <paramref name="key"/> with formatted values, or an empty
        /// string if the key is not found. Prefer the overload taking a fallback template.
        /// </summary>
        public static string Get(string key, string[] replace) => Format(key, _strings.TryGetValue(key, out string v) ? v : string.Empty, replace);

        /// <summary>
        /// Returns the localized string for <paramref name="key"/> with formatted values, falling back to
        /// <paramref name="fallback"/> when the key is not found. The fallback is a template too, so it
        /// carries the same <c>{0}</c> placeholders as the localized string.
        /// </summary>
        public static string GetEx(string key, string fallback, string[] replace) => Format(key, _strings.GetValueOrDefault(key, fallback), replace);

        /// <summary>
        /// Applies <paramref name="replace"/> to <paramref name="template"/>, returning the unformatted
        /// template if it is malformed. <paramref name="key"/> is only used to name the offender in the log.
        /// </summary>
        private static string Format(string key, string template, string[] replace)
        {
            try
            {
                return string.Format(template, replace);
            }
            catch (FormatException ex)
            {
                // A malformed localization template (stray braces or a placeholder
                // index beyond the supplied args) must never crash the client.
                Log.Warn($"TazLang: invalid format string for key '{key}': {ex.Message}");
                return template;
            }
        }

        /// <summary>
        /// Loads the requested UI catalog. Expedition's bundled ZH catalog inherits missing keys
        /// from embedded English and can be overridden by <c>Data/language.ZH.ini</c>.
        /// Other catalogs load from <c>Data/language.{langCode}.ini</c> and fall back to EN.
        /// Creates <c>Data/language.EN.ini</c> from the embedded resource on first run.
        /// </summary>
        /// <param name="langCode">Language code matching a <c>language.{code}.ini</c> filename (e.g. <c>"EN"</c>, <c>"DE"</c>). Defaults to the build language when omitted or blank.</param>
        public static void Load(string langCode = null)
        {
            if (string.IsNullOrWhiteSpace(langCode))
                langCode = DefaultLanguage;

            string dataDir = Path.Combine(CUOEnviroment.ExecutablePath, "Data");
            Directory.CreateDirectory(dataDir);

            string enPath = Path.Combine(dataDir, "language.EN.ini");
            if (!File.Exists(enPath))
                LangIniSerializer.ExtractEmbedded(enPath);

            if (!File.Exists(enPath))
            {
                Log.Error("Failed to load language file");
                return;
            }

            if (HasBundledChinese && langCode.Equals(SimplifiedChinese, StringComparison.OrdinalIgnoreCase))
            {
                LoadBundledChinese(dataDir);
                return;
            }

            string target = Path.Combine(dataDir, $"language.{langCode}.ini");
            if (!File.Exists(target))
            {
                if (!langCode.Equals("EN", StringComparison.OrdinalIgnoreCase))
                    Log.Warn($"TazLang: language file not found: '{target}', falling back to EN");
                target = enPath;
            }

            Dictionary<string, string> dict = LangIniSerializer.Parse(FileSystemHelper.ReadAllTextShared(target));
            LangIniSerializer.MergeIfStale(target, dict);

            dict.Remove("_version");
            _strings = dict;
            IsSimplifiedChinese = false;
        }

        private static void LoadBundledChinese(string dataDir)
        {
            Dictionary<string, string> strings = LangIniSerializer.ReadEmbedded();
            ApplyTranslation(LangIniSerializer.ReadEmbedded(ChineseResource));

            string overridePath = Path.Combine(dataDir, $"language.{SimplifiedChinese}.ini");
            if (!File.Exists(overridePath))
            {
                overridePath = Directory.EnumerateFiles(dataDir, "language.*.ini")
                    .OrderBy(path => path, StringComparer.Ordinal)
                    .FirstOrDefault(path => Path.GetFileName(path).Equals("language.ZH.ini", StringComparison.OrdinalIgnoreCase));
            }

            if (overridePath != null)
                ApplyTranslation(LangIniSerializer.Parse(FileSystemHelper.ReadAllTextShared(overridePath)));

            strings.Remove("_version");
            _strings = strings;
            IsSimplifiedChinese = true;

            void ApplyTranslation(Dictionary<string, string> translation)
            {
                foreach ((string key, string value) in translation)
                {
                    if (strings.ContainsKey(key))
                        strings[key] = value;
                }
            }
        }

        /// <summary>
        /// Returns sorted codes for built-in UI languages and catalogs in the <c>Data/</c> directory.
        /// </summary>
        public static string[] GetAvailableLanguages()
        {
            string dataDir = Path.Combine(CUOEnviroment.ExecutablePath, "Data");
            var files = Directory.Exists(dataDir)
                ? Directory.EnumerateFiles(dataDir, "language.*.ini")
                : Enumerable.Empty<string>();

            var codes = files
                .Select(f =>
                {
                    string name = Path.GetFileNameWithoutExtension(f);
                    string[] parts = name.Split('.');
                    return parts.Length == 2 ? parts[1] : null;
                })
                .Where(c => c != null)
                .Select(c => HasBundledChinese && c.Equals(SimplifiedChinese, StringComparison.OrdinalIgnoreCase)
                    ? SimplifiedChinese
                    : c)
                .Append("EN");

            if (HasBundledChinese)
                codes = codes.Append(SimplifiedChinese);

            return codes.Distinct(StringComparer.Ordinal)
                .OrderBy(c => c, StringComparer.Ordinal)
                .ToArray();
        }
    }
}
