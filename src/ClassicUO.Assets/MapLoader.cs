// SPDX-License-Identifier: BSD-2-Clause

using ClassicUO.IO;
using ClassicUO.Utility;
using ClassicUO.Utility.Logging;
using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;
using System.Threading.Tasks;

namespace ClassicUO.Assets
{
    public class MapLoader : UOFileLoader
    {
        private readonly HashSet<int> _loadedFrostAndEmberMaps = new();
        private readonly HashSet<int> _patchedFrostAndEmberMaps = new();
        private Dictionary<uint, IndexMap>[] _unpatchedBlocks;
        private UOFileMul[] _mapDif;
        private UOFileMul[] _mapDifl;
        private UOFileMul[] _staDif;
        private UOFileMul[] _staDifi;
        private UOFileMul[] _staDifl;

        // cannot be a const, due to UOLive implementation
        public static int MAPS_COUNT = 6;

        public static (int width, int height)[] ServerMapDefinitions { get; private set; }

        public MapLoader(UOFileManager fileManager) : base(fileManager)
        {
        }

        public string MapsLayouts { get; set; }

        public IndexMap[][] BlockData { get; private set; }

        public int[,] MapBlocksSize { get; private set; }

        // ReSharper disable RedundantExplicitArraySize
        public int[,] MapsDefaultSize { get; protected set; } = new int[6, 2]
            // ReSharper restore RedundantExplicitArraySize
            {
                {
                    7168, 4096
                },
                {
                    7168, 4096
                },
                {
                    2304, 1600
                },
                {
                    2560, 2048
                },
                {
                    1448, 1448
                },
                {
                    1280, 4096
                }
            };

        public bool HasAppliedFrostAndEmberMapPatch(int map) => _patchedFrostAndEmberMaps.Contains(map);
        public int PatchesCount { get; private set; }
        public int[] MapPatchCount { get; private set; }
        public int[] StaticPatchCount { get; private set; }

        protected FileReader[] _filesStatics, _filesIdxStatics, _filesStaticsX, _filesIdxStaticsX;
        protected FileReader[] _filesMap, _filesMapX;

        protected FileReader[] _currentMapFiles;
        protected FileReader[] _currentStaticsFiles, _currentIdxStaticsFiles;

        public FileReader GetMapFile(int map) => map < _currentMapFiles.Length ? _currentMapFiles[map] : null;

        public FileReader GetStaticFile(int map) => map < _currentStaticsFiles.Length ? _currentStaticsFiles[map] : null;

        public IEnumerable<FileReader> GetMapCacheFiles(int map)
        {
            yield return _currentMapFiles[map];
            yield return _currentStaticsFiles[map];
            yield return _currentIdxStaticsFiles[map];

            if (MapPatchCount[map] > 0)
            {
                yield return _mapDifl[map];
                yield return _mapDif[map];
            }

            if (StaticPatchCount[map] > 0)
            {
                yield return _staDifl[map];
                yield return _staDifi[map];
                yield return _staDif[map];
            }
        }

        protected void Initialize()
        {
            _loadedFrostAndEmberMaps.Clear();
            _patchedFrostAndEmberMaps.Clear();
            _unpatchedBlocks = new Dictionary<uint, IndexMap>[MAPS_COUNT];
            _filesMap = new FileReader[MAPS_COUNT];
            _filesStatics = new FileReader[MAPS_COUNT];
            _filesIdxStatics = new FileReader[MAPS_COUNT];

            _filesMapX = new FileReader[MAPS_COUNT];
            _filesStaticsX = new FileReader[MAPS_COUNT];
            _filesIdxStaticsX = new FileReader[MAPS_COUNT];

            MapPatchCount = new int[MAPS_COUNT];
            StaticPatchCount = new int[MAPS_COUNT];
            MapBlocksSize = new int[MAPS_COUNT, 2];

            BlockData = new IndexMap[MAPS_COUNT][];

            _mapDif = new UOFileMul[MAPS_COUNT];
            _mapDifl = new UOFileMul[MAPS_COUNT];
            _staDif = new UOFileMul[MAPS_COUNT];
            _staDifi = new UOFileMul[MAPS_COUNT];
            _staDifl = new UOFileMul[MAPS_COUNT];
        }

        public override unsafe void Load()
        {
            bool foundOneMap = false;

            if (!string.IsNullOrEmpty(MapsLayouts))
            {
                string[] values = MapsLayouts.Split(new[] { ';' }, StringSplitOptions.RemoveEmptyEntries);

                MAPS_COUNT = values.Length;
                MapsDefaultSize = new int[values.Length, 2];

                Log.Trace($"default maps size overraided. [count: {MAPS_COUNT}]");


                int index = 0;

                char[] splitchar = new char[1] { ',' };

                foreach (string s in values)
                {
                    string[] v = s.Split(splitchar, StringSplitOptions.RemoveEmptyEntries);

                    if (v.Length >= 2 && int.TryParse(v[0], out int width) && int.TryParse(v[1], out int height))
                    {
                        MapsDefaultSize[index, 0] = width;
                        MapsDefaultSize[index, 1] = height;

                        Log.Trace($"overraided map size: {width},{height}  [index: {index}]");
                    }
                    else
                    {
                        Log.Error($"Error parsing 'width,height' values: '{s}'");
                    }

                    ++index;
                }
            }


            Initialize();

            for (int i = 0; i < MAPS_COUNT; ++i)
            {
                string path = FileManager.GetUOFilePath($"map{i}LegacyMUL.uop");

                if (FileManager.IsUOPInstallation && File.Exists(path))
                {
                    var uopFile = new UOFileUop(path, $"build/map{i}legacymul/{{0:D8}}.dat");
                    uopFile.FillEntries();

                    _filesMap[i] = uopFile;

                    path = FileManager.GetUOFilePath($"map{i}xLegacyMUL.uop");
                    if (File.Exists(path))
                    {
                        var uopFileX = new UOFileUop(path, $"build/map{i}legacymul/{{0:D8}}.dat");
                        uopFileX.FillEntries();
                        _filesMapX[i] = uopFileX;
                    }


                    foundOneMap = true;
                }
                else
                {
                    path = FileManager.GetUOFilePath($"map{i}.mul");

                    if (File.Exists(path))
                    {
                        _filesMap[i] = new UOFileMul(path);

                        path = FileManager.GetUOFilePath($"map{i}x.mul");
                        if (File.Exists(path))
                        {
                            _filesMapX[i] = new UOFileMul(path);
                        }

                        foundOneMap = true;
                    }

                    LoadMapPatchFiles(i);
                }

                path = FileManager.GetUOFilePath($"statics{i}.mul");
                if (File.Exists(path))
                {
                    _filesStatics[i] = new UOFileMul(path);
                }

                path = FileManager.GetUOFilePath($"staidx{i}.mul");
                if (File.Exists(path))
                {
                    _filesIdxStatics[i] = new UOFileMul(path);
                }


                path = FileManager.GetUOFilePath($"statics{i}x.mul");
                if (File.Exists(path))
                {
                    _filesStaticsX[i] = new UOFileMul(path);
                }

                path = FileManager.GetUOFilePath($"staidx{i}x.mul");
                if (File.Exists(path))
                {
                    _filesIdxStaticsX[i] = new UOFileMul(path);
                }
            }

            if (!foundOneMap)
            {
                throw new FileNotFoundException("No maps found.");
            }


            int mapblocksize = sizeof(MapBlock);

            if (_filesMap[0].Length / mapblocksize == 393216 || FileManager.Version < ClientVersion.CV_4011D)
            {
                MapsDefaultSize[0, 0] = MapsDefaultSize[1, 0] = 6144;
            }

            // This is an hack to patch correctly all maps when you have to fake map1
            if (_filesMap[1] == null || _filesMap[1].Length == 0)
            {
                _filesMap[1] = _filesMap[0];
                _filesStatics[1] = _filesStatics[0];
                _filesIdxStatics[1] = _filesIdxStatics[0];
            }

            if (_filesMapX[1] == null || _filesMapX[1].Length == 0)
            {
                _filesMapX[1] = _filesMapX[0];
                _filesStaticsX[1] = _filesStaticsX[0];
                _filesIdxStaticsX[1] = _filesIdxStaticsX[0];
            }


            _currentMapFiles = new FileReader[_filesMap.Length];
            _currentIdxStaticsFiles = new FileReader[_filesIdxStatics.Length];
            _currentStaticsFiles = new FileReader[_filesStatics.Length];

            _filesMap.CopyTo(_currentMapFiles, 0);
            _filesIdxStatics.CopyTo(_currentIdxStaticsFiles, 0);
            _filesStatics.CopyTo(_currentStaticsFiles, 0);
        }

        private void LoadMapPatchFiles(int map)
        {
            string mapIndex = FileManager.GetUOFilePath($"fe-mapdifl{map}.mul");
            string mapData = FileManager.GetUOFilePath($"fe-mapdif{map}.mul");
            string staticIndex = FileManager.GetUOFilePath($"fe-stadifl{map}.mul");
            string staticLookup = FileManager.GetUOFilePath($"fe-stadifi{map}.mul");
            string staticData = FileManager.GetUOFilePath($"fe-stadif{map}.mul");

            bool frostAndEmberFiles = File.Exists(mapIndex) || File.Exists(mapData) || File.Exists(staticIndex) ||
                File.Exists(staticLookup) || File.Exists(staticData);
            if (frostAndEmberFiles)
            {
                if (!File.Exists(mapIndex) || !File.Exists(mapData) || !File.Exists(staticIndex) ||
                    !File.Exists(staticLookup) || !File.Exists(staticData))
                {
                    Log.Warn($"Frost and Ember map {map} patch files are incomplete.");
                    return;
                }
            }
            else
            {
                mapIndex = FileManager.GetUOFilePath($"mapdifl{map}.mul");
                if (!File.Exists(mapIndex))
                {
                    return;
                }

                mapData = FileManager.GetUOFilePath($"mapdif{map}.mul");
                staticIndex = FileManager.GetUOFilePath($"stadifl{map}.mul");
                staticLookup = FileManager.GetUOFilePath($"stadifi{map}.mul");
                staticData = FileManager.GetUOFilePath($"stadif{map}.mul");
            }

            _mapDifl[map] = new UOFileMul(mapIndex);
            _mapDif[map] = new UOFileMul(mapData);
            _staDifl[map] = new UOFileMul(staticIndex);
            _staDifi[map] = new UOFileMul(staticLookup);
            _staDif[map] = new UOFileMul(staticData);

            if (frostAndEmberFiles && _filesMap[map]?.Length > 0)
            {
                _loadedFrostAndEmberMaps.Add(map);
            }
        }

        protected static int GetMapCount((int index, int width, int height)[] defs)
        {
            int maxIndex = -1;

            foreach (var d in defs)
            {
                if (d.index > maxIndex)
                {
                    maxIndex = d.index;
                }
            }

            return maxIndex + 1;
        }

        protected static void StoreServerMapDefinitions((int index, int width, int height)[] defs, int count)
        {
            var store = new (int width, int height)[count];

            foreach ((int index, int width, int height) in defs)
            {
                if (index < 0 || index >= count || width <= 0 || height <= 0)
                {
                    continue;
                }

                store[index] = (width, height);
            }

            ServerMapDefinitions = store;
        }

        public virtual void ApplyServerMapDefinitions((int index, int width, int height)[] defs)
        {
            if (defs == null)
            {
                return;
            }

            int count = GetMapCount(defs);

            if (count <= 0)
            {
                return;
            }

            count = Math.Max(count, MAPS_COUNT);

            StoreServerMapDefinitions(defs, count);

            int[] widths = new int[count];
            int[] heights = new int[count];

            int existing = MapsDefaultSize.GetLength(0);

            for (int i = 0; i < count; i++)
            {
                int src = i < existing ? i : 0;
                widths[i] = MapsDefaultSize[src, 0];
                heights[i] = MapsDefaultSize[src, 1];
            }

            foreach ((int index, int width, int height) in defs)
            {
                if (index < 0 || index >= count || width <= 0 || height <= 0)
                {
                    continue;
                }

                widths[index] = width;
                heights[index] = height;
            }

            if (count == MAPS_COUNT && count <= existing)
            {
                bool changed = false;

                for (int i = 0; i < count; i++)
                {
                    if (MapsDefaultSize[i, 0] != widths[i] || MapsDefaultSize[i, 1] != heights[i])
                    {
                        changed = true;

                        break;
                    }
                }

                if (!changed)
                {
                    Log.Trace($"Server map definitions unchanged [count: {count}], skipping reload");

                    return;
                }
            }

            string[] parts = new string[count];

            for (int i = 0; i < count; i++)
            {
                parts[i] = $"{widths[i]},{heights[i]}";
            }

            MapsLayouts = string.Join(";", parts);

            Log.Trace($"Applying server map definitions [count: {count}] -> {MapsLayouts}");

            Load();
        }

        public unsafe void LoadMap(int i, bool useXFiles = false)
        {
            if (i < 0 || i + 1 > MAPS_COUNT || _currentMapFiles[i] == null)
            {
                i = 0;
            }

            FileReader mapFile = useXFiles ? _filesMapX[i] ?? _filesMap[i] : _filesMap[i];
            FileReader staticFile = useXFiles ? _filesStaticsX[i] ?? _filesStatics[i] : _filesStatics[i];
            FileReader staticIndexFile = useXFiles ? _filesIdxStaticsX[i] ?? _filesIdxStatics[i] : _filesIdxStatics[i];

            if (BlockData[i] != null && _currentMapFiles[i] == mapFile &&
                _currentStaticsFiles[i] == staticFile && _currentIdxStaticsFiles[i] == staticIndexFile)
            {
                return;
            }

            _currentMapFiles[i] = mapFile;
            _currentStaticsFiles[i] = staticFile;
            _currentIdxStaticsFiles[i] = staticIndexFile;

            if (_currentMapFiles[i] == null)
            {
                return;
            }

            MapBlocksSize[i, 0] = MapsDefaultSize[i, 0] >> 3;
            MapBlocksSize[i, 1] = MapsDefaultSize[i, 1] >> 3;

            int mapblocksize = sizeof(MapBlock);
            int staticidxblocksize = sizeof(StaidxBlock);
            int staticblocksize = sizeof(StaticsBlock);
            int width = MapBlocksSize[i, 0];
            int height = MapBlocksSize[i, 1];
            int maxblockcount = width * height;
            _unpatchedBlocks[i]?.Clear();
            BlockData[i] = new IndexMap[maxblockcount];
            FileReader file = _currentMapFiles[i];
            FileReader fileidx = _currentIdxStaticsFiles[i];
            FileReader staticfile = _currentStaticsFiles[i];

            if (fileidx == null && i == 1)
            {
                fileidx = _currentIdxStaticsFiles[0];
            }

            if (staticfile == null && i == 1)
            {
                staticfile = _currentStaticsFiles[0];
            }

            ulong uopoffset = 0;
            int fileNumber = -1;
            bool isuop = file is UOFileUop;

            for (int block = 0; block < maxblockcount; block++)
            {
                int blocknum = block;

                if (isuop)
                {
                    blocknum &= 4095;
                    int shifted = block >> 12;

                    if (fileNumber != shifted)
                    {
                        fileNumber = shifted;
                        var uop = file as UOFileUop;

                        if (shifted < uop.Entries.Length)
                        {
                            uopoffset = (ulong)uop.Entries[shifted].Offset;
                        }
                    }
                }

                ulong mapPos = uopoffset + (ulong)(blocknum * mapblocksize);
                ulong staticPos = 0ul;
                uint staticCount = 0u;

                // The statics index (staidx) file can be missing/unavailable for a map (for
                // example a custom or incomplete data set). When it is, there are simply no
                // statics for this block - the map itself is still usable - so skip the lookup
                // instead of dereferencing a null reader.
                if (fileidx != null)
                {
                    fileidx.Seek(block * staticidxblocksize, SeekOrigin.Begin);

                    StaidxBlock st = fileidx.Read<StaidxBlock>();

                    if (st.Size > 0 && st.Position != 0xFFFF_FFFF)
                    {
                        staticPos = st.Position;
                        staticCount = Math.Min(1024, (uint)(st.Size / staticblocksize));
                    }
                }

                ref IndexMap data = ref BlockData[i][block];
                data.MapAddress = mapPos;
                data.StaticAddress = staticPos;
                data.StaticCount = staticCount;
                data.OriginalMapAddress = mapPos;
                data.OriginalStaticAddress = staticPos;
                data.OriginalStaticCount = staticCount;

                data.MapFile = file;
                data.StaticFile = staticfile;
            }

            if (MapPatchCount[i] > 0 || StaticPatchCount[i] > 0)
            {
                ApplyMapPatches(i);
            }

            if (MapPatchCount[i] > 0 || StaticPatchCount[i] > 0)
                ApplyMapPatches(i);

            if (isuop)
            {
                // TODO: UOLive needs hashes! we need to find out a better solution, but keep 'em for the moment
                //((UOFileUop)file)?.ClearHashes();
            }
        }

        public void PatchMapBlock(UOFile file, ulong block, ulong address)
        {
            int w = MapBlocksSize[0, 0];
            int h = MapBlocksSize[0, 1];

            int maxBlockCount = w * h;

            if (maxBlockCount < 1)
            {
                return;
            }

            BlockData[0][block].MapFile = file;
            BlockData[0][block].OriginalMapAddress = address;
            BlockData[0][block].MapAddress = address;
        }

        public unsafe void PatchStaticBlock(UOFile file, ulong block, ulong address, uint count)
        {
            int w = MapBlocksSize[0, 0];
            int h = MapBlocksSize[0, 1];

            int maxBlockCount = w * h;

            if (maxBlockCount < 1)
            {
                return;
            }

            BlockData[0][block].StaticFile = file;
            BlockData[0][block].StaticAddress = BlockData[0][block].OriginalStaticAddress = address;

            count = (uint) (count / (sizeof(StaidxBlockVerdata)));

            if (count > 1024)
            {
                count = 1024;
            }

            BlockData[0][block].StaticCount = BlockData[0][block].OriginalStaticCount = count;
        }

        public unsafe bool ApplyPatches(ref StackDataReader reader)
        {
            _patchedFrostAndEmberMaps.Clear();
            bool result = false;
            for (int i = 0; i < MAPS_COUNT; i++)
            {
                var originals = _unpatchedBlocks[i];
                if (originals == null || originals.Count == 0)
                {
                    continue;
                }

                foreach (var entry in originals)
                {
                    BlockData[i][entry.Key] = entry.Value;
                }

                originals.Clear();
                result = true;
            }

            PatchesCount = (int) reader.ReadUInt32BE();

            if (PatchesCount < 0)
            {
                PatchesCount = 0;
            }

            if (PatchesCount > MAPS_COUNT)
            {
                PatchesCount = MAPS_COUNT;
            }

            Array.Clear(MapPatchCount, 0, MapPatchCount.Length);
            Array.Clear(StaticPatchCount, 0, StaticPatchCount.Length);

            for (int i = 0; i < PatchesCount; i++)
            {
                if (_currentMapFiles[i] == null || _currentMapFiles[i].Length == 0)
                {
                    reader.Skip(8);

                    continue;
                }

                int mapPatchesCount = (int)reader.ReadUInt32BE();
                int staticPatchesCount = (int)reader.ReadUInt32BE();

                if (mapPatchesCount <= 0 && staticPatchesCount <= 0)
                {
                    continue;
                }

                if (BlockData[i] == null)
                {
                    LoadMap(i);
                }

                MapPatchCount[i] = mapPatchesCount;
                StaticPatchCount[i] = staticPatchesCount;
                (int landBlocks, int staticBlocks) = ApplyMapPatches(i);
                result |= landBlocks > 0 || staticBlocks > 0;

                if (_loadedFrostAndEmberMaps.Contains(i) &&
                    landBlocks > 0 && landBlocks == mapPatchesCount &&
                    staticBlocks > 0 && staticBlocks == staticPatchesCount)
                {
                    _patchedFrostAndEmberMaps.Add(i);
                }
            }

            return result;
        }

        private unsafe (int LandBlocks, int StaticBlocks) ApplyMapPatches(int i)
        {
            int landBlocks = 0;
            int staticBlocks = 0;
            int mapPatchesCount = MapPatchCount[i];
            int staticPatchesCount = StaticPatchCount[i];
            IndexMap[] blocks = BlockData[i];

            UOFileMul landIndex = _mapDifl[i];
            UOFileMul landData = _mapDif[i];
            if (mapPatchesCount > 0 && landIndex != null && landData != null)
            {
                int count = (int)Math.Min(mapPatchesCount, Math.Min(landIndex.Length / sizeof(uint), landData.Length / sizeof(MapBlock)));
                for (int j = 0; j < count; j++)
                {
                    uint blockIndex = landIndex.ReadAt<uint>(j * (long)sizeof(uint));
                    if (blockIndex < blocks.Length)
                    {
                        (_unpatchedBlocks[i] ??= new Dictionary<uint, IndexMap>()).TryAdd(blockIndex, blocks[blockIndex]);
                        blocks[blockIndex].MapFile = landData;
                        blocks[blockIndex].MapAddress = (ulong)j * (ulong)sizeof(MapBlock);
                        landBlocks++;
                    }
                }
            }

            UOFileMul staticIndex = _staDifl[i];
            UOFileMul staticLookup = _staDifi[i];
            UOFileMul staticData = _staDif[i];
            if (staticPatchesCount > 0 && staticIndex != null && staticLookup != null && staticData != null)
            {
                int count = (int)Math.Min(staticPatchesCount, Math.Min(staticIndex.Length / sizeof(uint), staticLookup.Length / sizeof(StaidxBlock)));
                for (int j = 0; j < count; j++)
                {
                    uint blockIndex = staticIndex.ReadAt<uint>(j * (long)sizeof(uint));
                    StaidxBlock entry = staticLookup.ReadAt<StaidxBlock>(j * (long)sizeof(StaidxBlock));
                    if (blockIndex >= blocks.Length)
                    {
                        continue;
                    }

                    uint staticCount = 0;
                    if (entry.Size > 0 && entry.Position != uint.MaxValue)
                    {
                        if ((long)entry.Position + entry.Size > staticData.Length)
                        {
                            continue;
                        }

                        staticCount = Math.Min(1024, (uint)(entry.Size / sizeof(StaticsBlock)));
                    }

                    (_unpatchedBlocks[i] ??= new Dictionary<uint, IndexMap>()).TryAdd(blockIndex, blocks[blockIndex]);
                    blocks[blockIndex].StaticFile = staticCount > 0 ? staticData : blocks[blockIndex].StaticFile;
                    blocks[blockIndex].StaticAddress = staticCount > 0 ? entry.Position : 0;
                    blocks[blockIndex].StaticCount = staticCount;
                    staticBlocks++;
                }
            }

            return (landBlocks, staticBlocks);
        }

        public void SanitizeMapIndex(ref int map)
        {
            if (map == 1 && (_currentMapFiles[1] == null || _currentMapFiles[1].Length == 0 || _currentStaticsFiles[1] == null ||
                _currentStaticsFiles[1].Length == 0 || _currentIdxStaticsFiles[1] == null || _currentIdxStaticsFiles[1].Length == 0))
            {
                map = 0;
            }
        }


        [MethodImpl(MethodImplOptions.AggressiveInlining)]
        public ref IndexMap GetIndex(int map, int x, int y)
        {
            int block = x * MapBlocksSize[map, 1] + y;

            return ref BlockData[map][block];
        }
    }

    [StructLayout(LayoutKind.Sequential, Pack = 1)]
    public struct StaticsBlock
    {
        public ushort Color;
        public byte X;
        public byte Y;
        public sbyte Z;
        public ushort Hue;
    }

    [StructLayout(LayoutKind.Sequential, Pack = 1)]
    public struct StaidxBlock
    {
        public uint Position;
        public uint Size;
        public uint Unknown;
    }

    [StructLayout(LayoutKind.Sequential, Pack = 1)]
    public ref struct StaidxBlockVerdata
    {
        public uint Position;
        public ushort Size;
        public byte Unknown;
    }

    [StructLayout(LayoutKind.Sequential, Pack = 1)]
    public struct MapCells
    {
        public ushort TileID;
        public sbyte Z;
    }

    [InlineArray(64)]
    public struct MapCellsArray
    {
        private MapCells _a0;
    }

    [StructLayout(LayoutKind.Sequential, Pack = 1)]
    public struct MapBlock
    {
        public uint Header;
        public unsafe MapCellsArray Cells;
    }

    [StructLayout(LayoutKind.Sequential, Pack = 1)]
    public struct RadarMapcells
    {
        public ushort Graphic;
        public sbyte Z;
        public bool IsLand;
    }

    [StructLayout(LayoutKind.Sequential, Pack = 1)]
    public struct RadarMapBlock
    {
        [MarshalAs(UnmanagedType.ByValArray, SizeConst = 64)]
        public RadarMapcells[,] Cells;
    }

    public struct IndexMap
    {
        public FileReader MapFile, StaticFile;
        public ulong MapAddress;
        public ulong OriginalMapAddress;
        public ulong OriginalStaticAddress;
        public uint OriginalStaticCount;
        public ulong StaticAddress;
        public uint StaticCount;

        public static IndexMap Invalid = new IndexMap() { MapAddress = ulong.MaxValue };

        public readonly bool IsValid() => MapAddress != ulong.MaxValue;
    }
}
