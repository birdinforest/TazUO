// SPDX-License-Identifier: BSD-2-Clause

using ClassicUO.Assets;
using ClassicUO.Configuration;
using ClassicUO.Game;
using ClassicUO.Game.Data;
using ClassicUO.Game.Managers;
using ClassicUO.Game.Scenes;
using ClassicUO.Game.UI;
using ClassicUO.Game.UI.Gumps;
using ClassicUO.Input;
using ClassicUO.Network;
using ClassicUO.Network.Encryption;
using ClassicUO.Renderer;
using ClassicUO.Resources;
using ClassicUO.Utility;
using ClassicUO.Utility.Platforms;
using ClassicUO.Utility.Logging;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;
using System.Threading;
using System.Threading.Tasks;
using ClassicUO.Game.ScreenDecorations.Manager;
using ClassicUO.Game.ScreenDecorations.Overlays;
using ClassicUO.Network.PacketHandlers;
using SixLabors.ImageSharp.Formats.Png;
using SixLabors.ImageSharp.PixelFormats;
using ImageSharpImage = SixLabors.ImageSharp.Image<SixLabors.ImageSharp.PixelFormats.Rgba32>;
using Myra;
using SDL3;
using static SDL3.SDL;
using Keyboard = ClassicUO.Input.Keyboard;
using Mouse = ClassicUO.Input.Mouse;
using ClassicUO.Game.UI.MyraWindows;
using ClassicUO.Utility.Debounce;

namespace ClassicUO
{
    internal unsafe class GameController : Microsoft.Xna.Framework.Game
    {
        private SDL_EventFilter _filter;

        private bool _ignoreNextTextInput;
        private bool _pendingMouseMotion;
        private readonly FramePacer _framePacer = new();
        private static readonly bool PaceSubmissions = OperatingSystem.IsMacOS() &&
            Environment.GetEnvironmentVariable("TAZUO_PRESENT_PACING") == "1";
        private static readonly bool PaceWindow = Environment.GetEnvironmentVariable("TAZUO_WINDOW_PACING") != "0";
        private volatile bool _suspended;
        private SDL_WindowFlags _windowFlags;
        private long _lastInput;
        private long _frameInput;
        private long _lastPresent;
        private ulong _drawCpuStart;
        private long _fpsSampleStart;

        // Darwin CLOCK_THREAD_CPUTIME_ID. Read only in diagnostic mode.
        [DllImport("libSystem.B.dylib", EntryPoint = "clock_gettime_nsec_np")]
        private static extern ulong ThreadClockNanoseconds(int clockId = 16);
        private double _displayHz;
        private volatile bool _displayChanged;
        private uint _totalFrames;
        private UltimaBatcher2D _uoSpriteBatch;
        private bool _suppressedDraw;
        private Texture2D _background;
        private RenderTarget2D _backgroundTile;
        private Vector3 _tileHue;
        private bool _pluginsInitialized;
        private Rectangle bufferRect = Rectangle.Empty;
        private bool _fullscreenBorderless;
        private RenderTarget2D _screenRenderTarget;
        private AlphaTestEffect _pointCopy;
        private bool _useScreenRenderTarget = true; // Re-enabling to debug rendering issues

        private static Vector3 bgHueShader = new(0, 0, 0.3f);
        private bool drawScene;

#if DEBUG
        static GameController()
        {
            RegisterFnaLoggerListeners();
        }
#endif

        private static string DefaultWindowTitle => $"[{CUOEnviroment.ProductName} - {CUOEnviroment.ProductVersion}]";

        public GameController(IPluginHost pluginHost)
        {
            GraphicManager = new GraphicsDeviceManager(this);

            GraphicManager.PreparingDeviceSettings += (sender, e) =>
            {
                e.GraphicsDeviceInformation.PresentationParameters.RenderTargetUsage =
                    RenderTargetUsage.DiscardContents;
            };

            GraphicManager.PreferredDepthStencilFormat = DepthFormat.Depth24Stencil8;

            Window.ClientSizeChanged += WindowOnClientSizeChanged;
            Window.AllowUserResizing = true;
            Window.Title = DefaultWindowTitle;
            IsMouseVisible = Settings.GlobalSettings.RunMouseInASeparateThread;

            IsFixedTimeStep = false; // Settings.GlobalSettings.FixedTimeStep;
            TargetElapsedTime = TimeSpan.FromMilliseconds(1000.0 / 250.0);
            PluginHost = pluginHost;
            bufferRect = new Rectangle(0, 0, GraphicManager.PreferredBackBufferWidth, GraphicManager.PreferredBackBufferHeight);

            SDL.SDL_SetHint(SDL_HINT_ENABLE_SCREEN_KEYBOARD, "0");
            SDL.SDL_StartTextInput(Window.Handle);
        }

        public readonly float MinRenderScale = 0.1f;
        public readonly float MaxRenderScale = 3.0f;

        public float RenderScale
        {
            get;
            set => field = Math.Clamp(value, MinRenderScale, MaxRenderScale);
        } = 1f;

        public Scene Scene { get; private set; }
        public AudioManager Audio { get; private set; }
        public UltimaOnline UO { get; } = new UltimaOnline();
        public IPluginHost PluginHost { get; private set; }
        public GraphicsDeviceManager GraphicManager { get; }
        public readonly uint[] FrameDelay = new uint[2];
        public static int SupportedRefreshRate = 0;
        public event EventHandler<float> ScaleChanged;

        private readonly List<(uint, Action)> _queuedActions = new();

        public void EnqueueAction(uint time, Action action) => _queuedActions.Add((Time.Ticks + time, action));

        protected override void Initialize() //Called during Game.Run() in FNA
        {
            MainThreadQueue.Load();
            JsonSaveConflictDialog.Register();

            if (GraphicManager.GraphicsDevice.Adapter.IsProfileSupported(GraphicsProfile.HiDef))
            {
                GraphicManager.GraphicsProfile = GraphicsProfile.HiDef;
            }

            GraphicManager.ApplyChanges();

            SetRefreshRate(Settings.GlobalSettings.FPS);

            try
            {
                _uoSpriteBatch = new UltimaBatcher2D(GraphicsDevice);
            }
            catch (Exception ex) when (Client.IsShaderCompileFailure(ex))
            {
                Client.ShowErrorMessage(Client.GraphicsShaderHelpMessage);
                throw; // preserve existing crash logging / report
            }

            _filter = HandleSdlEvent;
            SDL_SetEventFilter(_filter, IntPtr.Zero);

            // Seed the gamepad gate for pads already connected at startup (SDL also fires
            // GAMEPAD_ADDED for them, but this covers any that slip through), and get the initial
            // cursor position so the mouse isn't at (0,0) until the first motion event.
            Mouse.SetGamepadConnected(Microsoft.Xna.Framework.Input.GamePad.GetState(Microsoft.Xna.Framework.PlayerIndex.One).IsConnected);
            Mouse.Update(resyncPosition: true);

            base.Initialize();
        }

        private const int MAX_PACKETS_PER_FRAME = 1000;
        private const long MAX_PACKET_PROCESSING_TIME_MS = 5;

        private void ProcessNetworkPackets()
        {
            World world = Client.Game.UO.World;

            // Spread a large burst across frames instead of hitching one frame on a 64KB message.
            long deadline =
                Stopwatch.GetTimestamp() + MAX_PACKET_PROCESSING_TIME_MS * Stopwatch.Frequency / 1000;
            int packetsProcessed = 0;

            // Drain leftover bytes of a huge message that exceeded the budget last frame first.
            packetsProcessed += PacketParser.Instance.ParseAvailablePackets(world, MAX_PACKETS_PER_FRAME, deadline);

            while (packetsProcessed < MAX_PACKETS_PER_FRAME && Stopwatch.GetTimestamp() < deadline)
            {
                bool hasPacket = AsyncNetClient.Socket.TryDequeuePacket(out byte[] message);

                if (!hasPacket)
                    break;

                PacketParser.Instance.AppendToMainBuffer(message);
                packetsProcessed += PacketParser.Instance.ParseAvailablePackets(
                    world,
                    MAX_PACKETS_PER_FRAME - packetsProcessed,
                    deadline
                );
            }

            AsyncNetClient.Socket.Statistics.TotalPacketsReceived += (uint)packetsProcessed;

            // Plugin packets are buffered separately and would sit unprocessed
            // if no network packets arrived this frame, so always drain them.
            PacketParser.Instance.ParsePluginsPackets(Client.Game.UO.World);

            // UltimaLive defers chunk reloads during packet processing so a streamed
            // area doesn't rebuild the same chunk multiple times. A new-area download
            // spans many frames (packet budget), so flush once the socket queue and the
            // parser buffer are drained to coalesce the whole burst; fall back to a time
            // cap in case steady traffic keeps the queue from ever emptying.
            if (
                (!AsyncNetClient.Socket.HasPendingPackets && !PacketParser.Instance.HasBufferedData)
                || UltimaLive.ShouldFlushPendingChunkReloads
            )
            {
                UltimaLive.FlushPendingChunkReloads(Client.Game.UO.World);
            }
        }

        protected override void LoadContent()
        {
            base.LoadContent();
            Fonts.Initialize(GraphicsDevice);
            SolidColorTextureCache.Initialize(GraphicsDevice);

            Audio = new AudioManager();

            byte[] bytes = Loader.GetBackgroundImage().ToArray();
            using var ms = new MemoryStream(bytes);
            _background = Texture2D.FromStream(GraphicsDevice, ms);
            SetWindowPositionBySettings();

#if false
            SetScene(new MainScene(this));
#else
            UO.Load(this);

            ExternalImageLoader.Instance.GraphicsDevice = GraphicsDevice;
            ExternalImageLoader.Instance.LoadResourceAssets(Client.Game.UO.Gumps.GetGumpsLoader);

            MyraEnvironment.Game = this;
            MyraEnvironment.SetMouseCursorFromWidget = false;
            MyraEnvironment.MouseInfoGetter = Mouse.GetMyraMouseInfo;
            MyraEnvironment.DefaultDebugFont = TrueTypeLoader.Instance.GetFont(EmbeddedFontNames.ROBOTO, 16);
            MyraStyle.SetDefault(); //Must occur after png loading

            Audio.Initialize();

            VoiceRecognitionManager.Instance.TextRecognized += OnVoiceTextRecognized;

            Settings.GlobalSettings.Encryption = (byte)AsyncNetClient.Load(UO.FileManager.Version, (EncryptionType)Settings.GlobalSettings.Encryption);

            LoadPlugins();

            UIManager.World = UO.World;
            SetScene(new LoginScene(UO.World));
#endif
        }

        private void OnVoiceTextRecognized(string text)
        {
            SystemChatControl chat = UIManager.SystemChat;
            if (chat == null || chat.IsDisposed)
                return;

            if (!chat.IsActive)
            {
                chat.IsActive = true;
                chat.SetFocus();
            }

            chat.TextBoxControl.AppendText(text);
        }

        private void LoadPlugins()
        {
            Log.Trace("Loading plugins...");
            PluginHost?.Initialize();

            foreach (string p in Settings.GlobalSettings.Plugins)
            {
                Plugin.Create(p);
                _pluginsInitialized = true; //Moved here, if no plugins loaded, no need to run plugin code later
            }

            Log.Trace("Done!");
        }

        internal void SetSpriteHuePalettes(Texture2D hues, Texture2D lights)
        {
            _uoSpriteBatch.SetHuePalettes(hues, lights);
            _backgroundTile?.Dispose();
            _backgroundTile = null;
        }

        protected override void UnloadContent()
        {
            ItemDatabaseManager.Instance.Dispose();

            Audio?.StopMusic();
            Audio?.StopSounds();
            Audio?.StopAmbientSound();
            VoiceRecognitionManager.Instance.Dispose();

            if (_pluginsInitialized)
                Plugin.OnClosing();

            _backgroundTile?.Dispose();
            _backgroundTile = null;
            _pointCopy?.Dispose();
            _pointCopy = null;
            _screenRenderTarget?.Dispose();
            _screenRenderTarget = null;

            _uoSpriteBatch?.SetHuePalettes(null, null);
            UO.Unload();
            base.UnloadContent();
        }

        public void SetWindowTitle(string title)
        {
            if (string.IsNullOrEmpty(title))
            {
#if DEV_BUILD
                Window.Title = $"{CUOEnviroment.ProductName} [dev] - {CUOEnviroment.ProductVersion}";
#else
                Window.Title = DefaultWindowTitle;
#endif
            }
            else
            {
#if DEV_BUILD
                Window.Title = $"{title} - {CUOEnviroment.ProductName} [dev] - {CUOEnviroment.ProductVersion}";
#else
                Window.Title = $"{title} - {DefaultWindowTitle}";
#endif
            }
        }

        [MethodImpl(MethodImplOptions.AggressiveInlining)]
        public T GetScene<T>() where T : Scene => Scene as T;

        public void SetScene(Scene scene)
        {
            Scene?.Dispose();

            UIManager.Clear(); //Ensure we clear out all UI from previous scene

            Scene = scene;
            Scene?.Load();

            if (Scene != null && Scene.IsLoaded)
                drawScene = true;
            else
                drawScene = false;
        }

        public void SetVSync(bool value)
        {
            GraphicManager.SynchronizeWithVerticalRetrace = value;
            GraphicManager.ApplyChanges();
            UpdateDisplayTiming();
        }

        public void SetRefreshRate(int rate)
        {
            if (rate < Constants.MIN_FPS)
            {
                rate = Constants.MIN_FPS;
            }
            else if (rate > Constants.MAX_FPS)
            {
                rate = Constants.MAX_FPS;
            }

            FrameDelay[0] = (uint)FrameMilliseconds(rate);
            FrameDelay[1] = FrameDelay[0] >> 1;
            Settings.GlobalSettings.FPS = rate;
            UpdateDisplayTiming();
        }

        // The classic UO setting labelled 12 fps is actually 12.5 fps.
        private static double FrameMilliseconds(int rate) => rate == Constants.MIN_FPS ? 80 : 1000d / rate;

        private void UpdateDisplayTiming()
        {
            _displayChanged = false;
            nint current = SDL_GetCurrentDisplayMode(SDL_GetDisplayForWindow(Window.Handle));
            var mode = current == 0 ? default : Marshal.PtrToStructure<SDL_DisplayMode>(current);
            _displayHz = mode.refresh_rate_numerator > 0 && mode.refresh_rate_denominator > 0
                ? (double)mode.refresh_rate_numerator / mode.refresh_rate_denominator
                : mode.refresh_rate;
            SupportedRefreshRate = _displayHz > 0 ? FramePacer.NominalRate(_displayHz) : Settings.GlobalSettings.FPS;

            // Only the measured Metal path follows the screen clock. Keep the
            // player's saved cap and the animation/movement intervals intact.
            bool synchronized = OperatingSystem.IsMacOS() && GraphicManager.SynchronizeWithVerticalRetrace &&
                (SDL_GetWindowFlags(Window.Handle) & SDL_WindowFlags.SDL_WINDOW_METAL) != 0 &&
                GraphicsDevice.PresentationParameters.PresentationInterval == PresentInterval.One;
            _framePacer.SetInterval(FrameMilliseconds(Settings.GlobalSettings.FPS), synchronized ? _displayHz : 0);
        }

        private void SetWindowPosition(int x, int y) => SDL_SetWindowPosition(Window.Handle, x, y);

        public void SetScale(float scale)
        {
            RenderScale = Math.Max(scale, 0.1f);
            ScaleChanged?.Invoke(this, RenderScale);
        }

        public void SetWindowSize(int width, int height, bool bufferOnly = false)
        {
            bufferRect = new Rectangle(0, 0, width, height);

            GraphicManager.PreferredBackBufferWidth = width;
            GraphicManager.PreferredBackBufferHeight = height;

            if (bufferOnly)
                return;

            GraphicManager.ApplyChanges();
        }

        public void SetWindowBorderless(bool borderless)
        {
            // Track fullscreen-borderless with an explicit flag rather than reading the
            // SDL_WINDOW_BORDERLESS flag: the plain borderless-window mode also toggles
            // that flag, so it can no longer tell the two modes apart. Without this, a
            // normal borderless window would be resized to display bounds when leaving
            // fullscreen, and entering fullscreen from a borderless window would no-op.
            if (_fullscreenBorderless == borderless)
            {
                return;
            }

            _fullscreenBorderless = borderless;

            SDL_SetWindowBordered(Window.Handle, !borderless);

            if (!SDL_GetDisplayBounds(SDL_GetDisplayForWindow(Window.Handle), out SDL_Rect rect))
                return;

            int width = rect.w;
            int height = rect.h;

            if (borderless)
            {
                SetWindowSize(width, height);
                SDL_GetDisplayUsableBounds(
                    SDL_GetDisplayForWindow(Window.Handle),
                    out SDL_Rect rectusable
                );
                SDL_SetWindowPosition(Window.Handle, rectusable.x, rectusable.y);
            }
            else
            {
                SDL_GetWindowBordersSize(Window.Handle, out int top, out _, out int bottom, out _);

                SetWindowSize(width, height - (top - bottom));
                SetWindowPositionBySettings();
            }

            WorldViewportGump viewport = UIManager.GetGump<WorldViewportGump>();

            if (viewport != null && ProfileManager.CurrentProfile.GameWindowFullSize)
            {
                viewport.ResizeGameWindow(new Point(ScaleHelper.LogicalWindowWidth, ScaleHelper.LogicalWindowHeight));
                viewport.X = -5;
                viewport.Y = -5;
            }
            bufferRect = new Rectangle(0, 0, GraphicManager.PreferredBackBufferWidth, GraphicManager.PreferredBackBufferHeight);
        }

        /// <summary>
        /// Toggles the window border (title bar and edges) while keeping the window in a
        /// normal windowed state. Unlike <see cref="SetWindowBorderless"/>, this does not
        /// resize the window to fill the display. Because stripping the border from a
        /// maximized window makes it cover the whole screen (borderless fullscreen), the
        /// window is first restored to a normal size when removing the border.
        /// </summary>
        public void SetWindowBordered(bool bordered)
        {
            if (!bordered && IsWindowMaximized())
                SDL_RestoreWindow(Window.Handle);

            SDL_SetWindowBordered(Window.Handle, bordered);
        }

        public void MaximizeWindow()
        {
            SDL_MaximizeWindow(Window.Handle);

            GraphicManager.PreferredBackBufferWidth = Client.Game.Window.ClientBounds.Width;
            GraphicManager.PreferredBackBufferHeight = Client.Game.Window.ClientBounds.Height;
            GraphicManager.ApplyChanges();
            bufferRect = new Rectangle(0, 0, Client.Game.Window.ClientBounds.Width, Client.Game.Window.ClientBounds.Height);
        }

        public bool IsWindowMaximized()
        {
            var flags = (SDL_WindowFlags)SDL_GetWindowFlags(Window.Handle);

            return (flags & SDL_WindowFlags.SDL_WINDOW_MAXIMIZED) != 0;
        }

        public void RestoreWindow() => SDL_RestoreWindow(Window.Handle);

        public void SetWindowPositionBySettings()
        {
            SDL_GetWindowBordersSize(Window.Handle, out int top, out int left, out _, out _);

            if (Settings.GlobalSettings.WindowPosition.HasValue)
            {
                int x = left + Settings.GlobalSettings.WindowPosition.Value.X;
                int y = top + Settings.GlobalSettings.WindowPosition.Value.Y;
                x = Math.Max(0, x);
                y = Math.Max(0, y);

                SetWindowPosition(x, y);
            }
        }

        private Debounce _pluginCrashed
        {
            get
            {
                if (field == null)
                    field = new Debounce(() => { GameActions.Print($"It looks like your plugin had an error. Check the Log History or Console for the full error."); }, 1000);

                return field;
            }
        }

        protected override void Update(GameTime gameTime)
        {
            Profiler.EnterContext("Update");

            Time.Ticks = (uint)gameTime.TotalGameTime.TotalMilliseconds;
            Time.Delta = (float)gameTime.ElapsedGameTime.TotalSeconds;

            Profiler.EnterContext("Mouse");
            Mouse.Update();
            Profiler.ExitContext("Mouse");

            if (_pendingMouseMotion && Scene != null)
            {
                if (UO.GameCursor != null && !UO.GameCursor.AllowDrawSDLCursor)
                {
                    UO.GameCursor.AllowDrawSDLCursor = true;
                    UO.GameCursor.Graphic = 0xFFFF;
                }

                _pendingMouseMotion = false;

                if (Mouse.IsDragging)
                {
                    if (!Scene.OnMouseDragging())
                    {
                        UIManager.OnMouseDragging();
                    }
                }
            }

            Profiler.EnterContext("ProcessNetworkPackets");
            ProcessNetworkPackets();
            Profiler.ExitContext("ProcessNetworkPackets");

            if (_pluginsInitialized)
            {
                Profiler.EnterContext("PluginTick");
                try
                {
                    Plugin.Tick();
                }
                catch (Exception e)
                {
                    Log.Error(e.ToString());
                    _pluginCrashed.Invoke();
                }
                Profiler.ExitContext("PluginTick");
            }

            if (drawScene)
            {
                Profiler.EnterContext("SceneUpdate");
                Scene.Update();
                Profiler.ExitContext("SceneUpdate");
            }

            Profiler.EnterContext("UIManagerUpdate");
            UIManager.Update();
            Profiler.ExitContext("UIManagerUpdate");

            Profiler.EnterContext("MainThreadQueue");
            MainThreadQueue.ProcessQueue();
            Profiler.ExitContext("MainThreadQueue");

            Profiler.EnterContext("FpsTiming");
            if (_displayChanged) UpdateDisplayTiming();
            bool reduced = !IsActive && ProfileManager.CurrentProfile?.ReduceFPSWhenInactive == true;
            _windowFlags = SDL_GetWindowFlags(Window.Handle);
            bool unavailable = PaceWindow && (_suspended || (_windowFlags &
                (SDL_WindowFlags.SDL_WINDOW_HIDDEN | SDL_WindowFlags.SDL_WINDOW_MINIMIZED)) != 0);
            bool occluded = PaceWindow && (_windowFlags & SDL_WindowFlags.SDL_WINDOW_OCCLUDED) != 0;
            _suppressedDraw = !_framePacer.Schedule(Stopwatch.GetTimestamp(), reduced || occluded, unavailable);
            if (unavailable)
            {
                _fpsSampleStart = _lastPresent = 0;
                _totalFrames = 0;
                Profiler.Count("UnavailableUpdates");
            }
            if (_suppressedDraw)
            {
                SuppressDraw();
                Profiler.Count("SuppressedDraws");

                if (unavailable || !gameTime.IsRunningSlowly)
                {
                    using (Profiler.Measure("CoarseWait"))
                        Thread.Sleep(1);
                }
            }
            Profiler.ExitContext("FpsTiming");

            Profiler.EnterContext("GameCursor");
            UO.GameCursor?.Update();
            Profiler.ExitContext("GameCursor");

            Profiler.EnterContext("Audio");
            Audio?.Update();
            Profiler.ExitContext("Audio");

            base.Update(gameTime);

            Profiler.ExitContext("Update");
        }

        public static void UpdateBackgroundHueShader()
        {
            if (ProfileManager.CurrentProfile != null)
                bgHueShader = ShaderHueTranslator.GetHueVector(ProfileManager.CurrentProfile.MainWindowBackgroundHue, false, bgHueShader.Z);
        }

        /// <summary>
        /// Draws the tiled window background (behind the world and all gumps) using the configured
        /// <see cref="Profile.MainWindowBackgroundHue"/>. Sets a full-window viewport so it fills the
        /// whole target regardless of any camera viewport the caller had active. When the screen
        /// target is larger than the back buffer (scale-down dead space) the background covers it
        /// all, so the extended area isn't left as garbage/black. Must be called while the intended
        /// render target is bound.
        /// </summary>
        public void DrawWindowBackground(UltimaBatcher2D batcher, bool afterWorldPass = false)
        {
            bool hasTarget = _useScreenRenderTarget && _screenRenderTarget is { IsDisposed: false };
            Rectangle bounds = hasTarget ? _screenRenderTarget.Bounds : bufferRect;

            // The world pass has just rebound (and discarded) the screen target.
            // Cache a single tile over the identical discard color, including its
            // original hue and alpha blend. Never rebind over existing scene pixels.
            if (afterWorldPass && hasTarget && batcher.CurrentSampler == SamplerState.PointClamp &&
                _screenRenderTarget.Format == SurfaceFormat.Color && _screenRenderTarget.MultiSampleCount == 0 &&
                _screenRenderTarget.RenderTargetUsage == RenderTargetUsage.DiscardContents)
            {
                if (_backgroundTile == null || _tileHue != bgHueShader)
                {
                    _backgroundTile ??= new RenderTarget2D(GraphicsDevice, _background.Width, _background.Height);
                    GraphicsDevice.SetRenderTarget(_backgroundTile);
                    batcher.Begin();
                    batcher.Draw(_background, _background.Bounds, _background.Bounds, bgHueShader);
                    batcher.End();
                    _tileHue = bgHueShader;
                    GraphicsDevice.SetRenderTarget(_screenRenderTarget);
                    Profiler.Count("BackgroundTileUpdates");
                }

                GraphicsDevice.Viewport = new Viewport(bounds);
                batcher.Begin(GetPointCopyEffect(_backgroundTile, bounds, bounds, batcher.CurrentSampler));
                batcher.SetSampler(SamplerState.PointWrap);
                batcher.Draw(_backgroundTile, bounds, bounds, Vector3.UnitZ);
                batcher.SetSampler(SamplerState.PointClamp);
                batcher.End();
                return;
            }

            GraphicsDevice.Viewport = new Viewport(bounds);
            batcher.Begin();
            batcher.DrawTiled(_background, bounds, _background.Bounds, bgHueShader);
            batcher.End();
        }

        internal Effect GetPointCopyEffect(RenderTarget2D source, Rectangle src, Rectangle dest, SamplerState sampler)
        {
            // Only a 1:1 point sample of RGBA8 makes alpha > 0 exactly equivalent
            // to the world's zero-alpha discard. Filtered copies keep the original shader.
            if (sampler != SamplerState.PointClamp || source.Format != SurfaceFormat.Color || source.MultiSampleCount != 0 ||
                src.Width != dest.Width || src.Height != dest.Height)
                return null;

            _pointCopy ??= new AlphaTestEffect(GraphicsDevice)
            {
                AlphaFunction = CompareFunction.Greater,
                ReferenceAlpha = 0,
                VertexColorEnabled = false
            };
            var viewport = GraphicsDevice.Viewport;
            _pointCopy.Projection = Matrix.CreateOrthographicOffCenter(
                0, viewport.Width, viewport.Height, 0, short.MinValue, short.MaxValue);
            _pointCopy.Texture = source;
            return _pointCopy;
        }

        private void EnsureScreenRenderTarget()
        {
            // When scaled down, the reachable logical area (window / RenderScale) is larger than
            // the back buffer. Size the target to cover it so gumps/UI can be placed in what would
            // otherwise be dead space on the right/bottom. At scale >= 1 the logical area fits
            // inside the back buffer, so the target stays back-buffer sized (upscaling crops).
            int width = Math.Max(GraphicManager.PreferredBackBufferWidth, ScaleHelper.LogicalWindowWidth);
            int height = Math.Max(GraphicManager.PreferredBackBufferHeight, ScaleHelper.LogicalWindowHeight);

            // Sanity check dimensions
            if (width <= 0 || height <= 0)
            {
                Log.Warn($"Invalid render target dimensions: {width}x{height}");
                return;
            }

            if (_screenRenderTarget == null ||
                _screenRenderTarget.IsDisposed ||
                _screenRenderTarget.Width != width ||
                _screenRenderTarget.Height != height)
            {
                _screenRenderTarget?.Dispose();

                try
                {
                    PresentationParameters pp = GraphicsDevice.PresentationParameters;
                    _screenRenderTarget = new RenderTarget2D(
                        GraphicsDevice,
                        width,
                        height,
                        false,
                        pp.BackBufferFormat,
                        pp.DepthStencilFormat,
                        pp.MultiSampleCount,
                        RenderTargetUsage.DiscardContents
                    );
                    Log.Trace($"Created render target: {width}x{height}");
                }
                catch (Exception ex)
                {
                    Log.Error($"Failed to create render target ({width}x{height}): {ex.Message}");
                    throw;
                }
            }
        }

        protected override void Draw(GameTime gameTime)
        {
            Profiler.EndFrame();
            Profiler.BeginFrame();
            if (Profiler.Enabled)
            {
                _frameInput = Interlocked.Exchange(ref _lastInput, 0);
                if (Profiler.FrameCount == 0) _frameInput = _lastPresent = 0;
                if (OperatingSystem.IsMacOS()) _drawCpuStart = ThreadClockNanoseconds();
                Profiler.Count("WindowOccluded", (_windowFlags & SDL_WindowFlags.SDL_WINDOW_OCCLUDED) != 0 ? 1 : 0);
                Profiler.Count("WindowMaximized", (_windowFlags & SDL_WindowFlags.SDL_WINDOW_MAXIMIZED) != 0 ? 1 : 0);
                Profiler.Count("FpsLimit", Settings.GlobalSettings.FPS);
                Profiler.Count("DisplayHzRounded", FramePacer.NominalRate(_displayHz));
                Profiler.Count("DisplayPaced", _framePacer.DisplayPaced ? 1 : 0);
                Profiler.Count("VSyncRequested", GraphicManager.SynchronizeWithVerticalRetrace ? 1 : 0);
                Profiler.Count("ImmediateInterval",
                    GraphicsDevice.PresentationParameters.PresentationInterval == PresentInterval.Immediate ? 1 : 0);
                Profiler.Count("Active", IsActive ? 1 : 0);
            }
            Profiler.EnterContext("Draw");

            Profiler.EnterContext("PreDraw");
            UIManager.PreDraw();
            Profiler.ExitContext("PreDraw");

            Profiler.EnterContext("RenderSetup");
            _totalFrames++;

            bool useRenderTarget = false;

            if (_useScreenRenderTarget)
            {
                EnsureScreenRenderTarget();

                useRenderTarget = _screenRenderTarget != null && !_screenRenderTarget.IsDisposed;

                if (!useRenderTarget)
                {
                    Log.Warn($"Render target invalid: null={_screenRenderTarget == null}, disposed={_screenRenderTarget?.IsDisposed ?? false}, bufferSize={GraphicManager.PreferredBackBufferWidth}x{GraphicManager.PreferredBackBufferHeight}");
                }
            }

            if (useRenderTarget)
            {
                GraphicsDevice.SetRenderTarget(_screenRenderTarget);
                GraphicsDevice.Clear(Color.Black);
            }
            else
            {
                GraphicsDevice.Clear(Color.Black);
            }
            Profiler.ExitContext("RenderSetup");

            Profiler.EnterContext("SceneRender");

            // Scenes that swap render targets (e.g. GameScene's world/light targets) discard this
            // DiscardContents target, wiping an early background draw. Those scenes redraw the
            // background themselves at the correct point via DrawWindowBackground; everyone else
            // gets it here.
            if (Scene is not { DrawsOwnBackground: true })
                DrawWindowBackground(_uoSpriteBatch);

            if (drawScene)
                Scene.Draw(_uoSpriteBatch);

            Profiler.EnterContext("UIManagerDraw");
            UIManager.Draw(_uoSpriteBatch);
            Profiler.ExitContext("UIManagerDraw");

            SelectedObject.HealthbarObject = null;
            SelectedObject.SelectedContainer = null;

            Profiler.EnterContext("CursorDraw");
            _uoSpriteBatch.Begin();
            UO.GameCursor?.Draw(_uoSpriteBatch);
            _uoSpriteBatch.End();

            Profiler.ExitContext("CursorDraw");
            Profiler.ExitContext("SceneRender");

            Rectangle destRect;

            Profiler.EnterContext("PluginRender");
            if (useRenderTarget)
            {
                if (_pluginsInitialized)
                    Plugin.ProcessDrawCmdList(GraphicsDevice);

                GraphicsDevice.SetRenderTarget(null);
                GraphicsDevice.Clear(Color.Black);

                var srcRect = new Rectangle(0, 0, _screenRenderTarget.Width, _screenRenderTarget.Height);
                destRect = srcRect;

                Profiler.EnterContext("ScreenCopy");
                _uoSpriteBatch.Begin(RenderScale == 1f
                    ? GetPointCopyEffect(_screenRenderTarget, srcRect, destRect, _uoSpriteBatch.CurrentSampler)
                    : null);
                if (RenderScale != 1.0f)
                {
                    destRect = new Rectangle(0, 0, (int)(_screenRenderTarget.Width * RenderScale), (int)(_screenRenderTarget.Height * RenderScale));
                    _uoSpriteBatch.SetSampler(SamplerState.AnisotropicClamp);
                }

                destRect = ScreenOverlayManager.Instance.ApplyWindowShake(destRect);
                _uoSpriteBatch.Draw(_screenRenderTarget, destRect, srcRect, new Vector3(0, 0, 1f));
                _uoSpriteBatch.End();
                Profiler.ExitContext("ScreenCopy");
            }
            else
            {
                if (_pluginsInitialized)
                    Plugin.ProcessDrawCmdList(GraphicsDevice);

                destRect = GraphicsDevice.Viewport.Bounds;
            }

            Profiler.ExitContext("PluginRender");

            Profiler.EnterContext("ScreenOverlays");

            // The offscreen target still holds what was just blitted to the window, so overlays that
            // distort the frame have a readable copy of it without anything being copied. Without
            // the target there is no second surface and those layers sit out the frame.
            ScreenOverlaySource scene = useRenderTarget
                ? new ScreenOverlaySource(_screenRenderTarget, _screenRenderTarget.Bounds)
                : ScreenOverlaySource.None;

            ScreenOverlayManager.DrawFullScreenOverlays(_uoSpriteBatch, destRect, scene);
            Profiler.ExitContext("ScreenOverlays");

            base.Draw(gameTime);

            Profiler.ExitContext("Draw");
        }

        protected override void EndDraw()
        {
            bool trace = Profiler.Enabled;
            if (trace && OperatingSystem.IsMacOS() && _drawCpuStart != 0)
                Profiler.Count("DrawThreadUs", (int)((ThreadClockNanoseconds() - _drawCpuStart) / 1000));
            bool pace = PaceSubmissions && IsActive && !_suspended && Scene is GameScene &&
                GraphicsDevice.PresentationParameters.PresentationInterval == PresentInterval.Immediate &&
                (_windowFlags & SDL_WindowFlags.SDL_WINDOW_METAL) != 0;
            if (pace)
            {
                long delay = _framePacer.SubmissionDelay(Stopwatch.GetTimestamp());
                if (delay > 0)
                {
                    using (Profiler.Measure("SubmissionWait"))
                        SDL_DelayPrecise((ulong)(delay * 1_000_000_000d / Stopwatch.Frequency));
                }
            }
            Profiler.EnterContext("Present");
            long start = _framePacer.DisplayPaced || pace || trace ? Stopwatch.GetTimestamp() : 0;
            base.EndDraw();
            if (start != 0)
            {
                long end = Stopwatch.GetTimestamp();
                _framePacer.OnPresent(start, end);
                if (trace)
                {
                    if (_lastPresent != 0) Profiler.Count("PresentStartIntervalUs", Microseconds(_lastPresent, start));
                    if (_frameInput != 0) Profiler.Count("InputToPresentReturnUs", Microseconds(_frameInput, end));
                }
                _lastPresent = trace ? start : 0;
            }
            else _lastPresent = 0;
            _drawCpuStart = 0;
            _frameInput = 0;
            Profiler.ExitContext("Present");
        }

        private static int Microseconds(long start, long end) =>
            (int)Math.Clamp(Stopwatch.GetElapsedTime(start, end).TotalMicroseconds, 0, int.MaxValue);

        protected override bool BeginDraw()
        {
            if (_suppressedDraw || !base.BeginDraw()) return false;

            // Only wait for the small remainder after all Update work, outside
            // both the Draw and Present measurements.
            long remaining = _framePacer.Remaining(Stopwatch.GetTimestamp());
            if (remaining > 0)
            {
                using (Profiler.Measure("PacingWait"))
                    SDL_DelayPrecise((ulong)(remaining * 1_000_000_000d / Stopwatch.Frequency));
            }

            long now = Stopwatch.GetTimestamp();
            _framePacer.OnDraw(now);
            if (_fpsSampleStart == 0)
                _fpsSampleStart = now;
            else if (now - _fpsSampleStart >= Stopwatch.Frequency)
            {
                CUOEnviroment.CurrentRefreshRate = (uint)Math.Round(_totalFrames * (double)Stopwatch.Frequency / (now - _fpsSampleStart));
                _fpsSampleStart = now;
                _totalFrames = 0;
            }
            return true;
        }

        /// <summary>
        /// Must be called during a batch, cannot call before batcher.Begin or after batcher.End
        /// </summary>
        /// <param name="batcher"></param>
        /// <param name="x"></param>
        /// <param name="y"></param>
        [Conditional("DEBUG")]
        public static void DrawFlushCounts(UltimaBatcher2D batcher, int x, int y)
        {
            Vector3 hueVec = new(0, 1, 1);
            string s = $"Flushes: {batcher.FlushesDone}\nSwitches: {batcher.TextureSwitches}";
            batcher.DrawString(Fonts.Bold, s, x, y, hueVec);
            hueVec = Vector3.Zero;
            batcher.DrawString(Fonts.Bold, s, x + 1, y - 1, hueVec);
        }

        private void WindowOnClientSizeChanged(object sender, EventArgs e)
        {
            int width = Window.ClientBounds.Width;
            int height = Window.ClientBounds.Height;

            if (!IsWindowMaximized())
            {
                if (ProfileManager.CurrentProfile != null)
                    ProfileManager.CurrentProfile.WindowClientBounds = new Point(width, height);
            }

            SetWindowSize(width, height, true);

            WorldViewportGump viewport = UIManager.GetGump<WorldViewportGump>();

            if (viewport != null && ProfileManager.CurrentProfile != null)
            {
                if (ProfileManager.CurrentProfile.GameWindowFullSize)
                {
                    viewport.ResizeGameWindow(new Point(ScaleHelper.LogicalWindowWidth, ScaleHelper.LogicalWindowHeight));
                    viewport.X = 0;
                    viewport.Y = 0;
                }
                else
                    viewport.OnWindowResized();
            }
        }

        private bool HandleSdlEvent(IntPtr userdata, SDL_Event* sdlEvent)
        {
            if (sdlEvent == null)
            {
                Log.Error("SDL Event was null, this is an unexpected error.");
                return false;
            }

            var eventType = (SDL_EventType)sdlEvent->type;
            if (Profiler.Enabled && eventType is SDL_EventType.SDL_EVENT_KEY_DOWN or
                SDL_EventType.SDL_EVENT_MOUSE_BUTTON_DOWN or SDL_EventType.SDL_EVENT_MOUSE_WHEEL)
                Interlocked.Exchange(ref _lastInput, Stopwatch.GetTimestamp());

            switch (eventType)
            {
                case SDL_EventType.SDL_EVENT_WILL_ENTER_BACKGROUND:
                    _suspended = true;
                    break;
                case SDL_EventType.SDL_EVENT_DID_ENTER_FOREGROUND:
                    _suspended = false;
                    _displayChanged = true;
                    break;
                case SDL_EventType.SDL_EVENT_AUDIO_DEVICE_ADDED:
                    Log.Trace($"AUDIO ADDED: {sdlEvent->adevice.which}");
                    Audio?.OnAudioDeviceAdded();
                    break;

                case SDL_EventType.SDL_EVENT_AUDIO_DEVICE_REMOVED:
                    Log.Trace($"AUDIO REMOVED: {sdlEvent->adevice.which}");
                    Audio?.OnAudioDeviceRemoved();
                    break;

                case SDL_EventType.SDL_EVENT_DISPLAY_CURRENT_MODE_CHANGED:
                case SDL_EventType.SDL_EVENT_WINDOW_DISPLAY_CHANGED:
                    // The filter can run off-thread. Query the new mode in Update.
                    _displayChanged = true;
                    break;

                case SDL_EventType.SDL_EVENT_WINDOW_MOVED:
                    // Refresh the cached window position (used when the cursor leaves the window)
                    // only when the window actually moves, not every frame, and re-sync the cursor
                    // which now maps to a different window position.
                    Mouse.OnWindowMoved((int)sdlEvent->window.data1, (int)sdlEvent->window.data2);
                    Mouse.Update(resyncPosition: true);
                    break;

                case SDL_EventType.SDL_EVENT_WINDOW_MOUSE_ENTER:
                    Mouse.MouseInWindow = true;
                    // No motion event is guaranteed right after re-entry - re-sync from SDL state.
                    Mouse.Update(resyncPosition: true);
                    break;

                case SDL_EventType.SDL_EVENT_WINDOW_MOUSE_LEAVE:
                    Mouse.MouseInWindow = false;
                    break;

                case SDL_EventType.SDL_EVENT_GAMEPAD_ADDED:
                    Mouse.SetGamepadConnected(true);
                    break;

                case SDL_EventType.SDL_EVENT_GAMEPAD_REMOVED:
                    // The removed pad need not be PlayerIndex.One - re-query instead of assuming
                    // none remain connected, so the warp path keeps running when another pad stays.
                    Mouse.SetGamepadConnected(
                        Microsoft.Xna.Framework.Input.GamePad
                            .GetState(Microsoft.Xna.Framework.PlayerIndex.One)
                            .IsConnected
                    );
                    break;

                case SDL_EventType.SDL_EVENT_WINDOW_FOCUS_GAINED:
                    // Ensure no modifier state from a focus switch lingers
                    Keyboard.ClearModifiers();
                    if (_pluginsInitialized)
                        Plugin.OnFocusGained();
                    break;

                case SDL_EventType.SDL_EVENT_WINDOW_FOCUS_LOST:
                    // Drop tracked key state so a key held while we lose focus doesn't stick "pressed"
                    // for polled hotkeys (the key-up may never reach us).
                    Keyboard.ClearModifiers();
                    Keyboard.ClearHeldKeys();
                    ClassicUO.Game.Managers.Hotkeys.HotKeys.ClearHeldKeys();
                    if (_pluginsInitialized)
                        Plugin.OnFocusLost();
                    break;

                case SDL_EventType.SDL_EVENT_KEY_DOWN when Scene is not null:
                    Keyboard.OnKeyDown(sdlEvent->key);

                    if (Plugin.ProcessHotkeys(
                            (int)sdlEvent->key.key,
                            (int)sdlEvent->key.mod,
                            true
                        )
                    )
                    {
                        _ignoreNextTextInput = false;

                        UIManager.KeyboardFocusControl?.InvokeKeyDown(
                            (SDL_Keycode)sdlEvent->key.key,
                            sdlEvent->key.mod
                        );

                        Scene.OnKeyDown(sdlEvent->key);
                    }
                    else
                    {
                        _ignoreNextTextInput = true;
                    }

                    break;

                case SDL_EventType.SDL_EVENT_KEY_UP when Scene is not null:
                    var key = (SDL_Keycode)sdlEvent->key.key;

                    Keyboard.OnKeyUp(sdlEvent->key);

                    UIManager.KeyboardFocusControl?.InvokeKeyUp(key, sdlEvent->key.mod);

                    Scene.OnKeyUp(sdlEvent->key);

                    Plugin.ProcessHotkeys((int)sdlEvent->key.key, (int)sdlEvent->key.mod, false);

                    if (key == SDL_Keycode.SDLK_PRINTSCREEN)
                    {
                        if (Keyboard.Ctrl)
                        {
                            if (Tooltip.IsEnabled)
                            {
                                ClipboardScreenshot(new Rectangle(Tooltip.X, Tooltip.Y, Tooltip.Width, Tooltip.Height), GraphicsDevice);
                            }
                            else if (MultipleToolTipGump.SSIsEnabled)
                            {
                                ClipboardScreenshot(new Rectangle(MultipleToolTipGump.SSX, MultipleToolTipGump.SSY, MultipleToolTipGump.SSWidth, MultipleToolTipGump.SSHeight), GraphicsDevice);
                            }
                            else if (UIManager.MouseOverControl != null && UIManager.MouseOverControl.IsVisible)
                            {
                                IGui c = UIManager.MouseOverControl.RootParent;
                                if (c != null)
                                {
                                    ClipboardScreenshot(c.Bounds, GraphicsDevice);
                                }
                                else
                                {
                                    ClipboardScreenshot(UIManager.MouseOverControl.Bounds, GraphicsDevice);
                                }
                            }
                        }
                        else
                        {
                            TakeScreenshot();
                        }
                    }

                    break;

                case SDL_EventType.SDL_EVENT_TEXT_INPUT when Scene is not null:
                    if (_ignoreNextTextInput)
                    {
                        break;
                    }

                    // Fix for linux OS: https://github.com/andreakarasho/ClassicUO/pull/1263
                    // Fix 2: SDL owns this behaviour. Cheating is not a real solution.
                    /*if (!Utility.Platforms.PlatformHelper.IsWindows)
                    {
                        if (Keyboard.Alt || Keyboard.Ctrl)
                        {
                            break;
                        }
                    }*/

                    string s = Marshal.PtrToStringUTF8((IntPtr)sdlEvent->text.text);

                    if (!string.IsNullOrEmpty(s))
                    {
                        UIManager.KeyboardFocusControl?.InvokeTextInput(s);
                        Scene.OnTextInput(s);
                    }

                    break;

                case SDL_EventType.SDL_EVENT_MOUSE_MOTION:
                    // Position is event-driven while the cursor is inside the window; no per-frame
                    // SDL_GetMouseState poll needed. Drag handling still needs the pending flag.
                    Mouse.SetPositionFromEvent(sdlEvent->motion.x, sdlEvent->motion.y);

                    if (Scene is not null)
                    {
                        _pendingMouseMotion = true;
                    }

                    break;

                case SDL_EventType.SDL_EVENT_MOUSE_WHEEL when Scene is not null:
                    Mouse.Update(resyncPosition: true);
                    bool isScrolledUp = sdlEvent->wheel.y > 0;

                    Mouse.RaiseWheelEvent(isScrolledUp);

                    if (_pluginsInitialized)
                        Plugin.ProcessMouse(0, (int)sdlEvent->wheel.y);

                    if (!Scene.OnMouseWheel(isScrolledUp))
                    {
                        UIManager.OnMouseWheel(isScrolledUp);
                    }

                    break;

                case SDL_EventType.SDL_EVENT_MOUSE_BUTTON_DOWN when Scene is not null:
                    {
                        SDL_MouseButtonEvent mouse = sdlEvent->button;

                        // The values in MouseButtonType are chosen to exactly match the SDL values
                        var buttonType = (MouseButtonType)mouse.button;

                        uint lastClickTime = 0;

                        switch (buttonType)
                        {
                            case MouseButtonType.Left:
                                lastClickTime = Mouse.LastLeftButtonClickTime;

                                break;

                            case MouseButtonType.Middle:
                                lastClickTime = Mouse.LastMidButtonClickTime;

                                break;

                            case MouseButtonType.Right:
                                lastClickTime = Mouse.LastRightButtonClickTime;

                                break;

                            case MouseButtonType.XButton1:
                            case MouseButtonType.XButton2:
                                break;

                            default:
                                Log.Warn($"No mouse button handled: {mouse.button}");

                                break;
                        }

                        Mouse.ButtonPress(buttonType);
                        Mouse.Update(resyncPosition: true);

                        uint ticks = Time.Ticks;

                        bool orbitPress = buttonType == MouseButtonType.Left && Scene is GameScene { WantsSkaraOrbit: true };
                        if (!orbitPress && lastClickTime + Mouse.MOUSE_DELAY_DOUBLE_CLICK >= ticks)
                        {
                            lastClickTime = 0;

                            bool res =
                                Scene.OnMouseDoubleClick(buttonType)
                                || UIManager.OnMouseDoubleClick(buttonType);

                            if (res)
                            {
                                lastClickTime = 0xFFFF_FFFF;
                            }
                        }
                        else
                        {
                            if (
                                _pluginsInitialized &&
                                buttonType != MouseButtonType.Left
                                && buttonType != MouseButtonType.Right
                            )
                            {
                                Plugin.ProcessMouse(sdlEvent->button.button, 0);
                            }

                            if (!Scene.OnMouseDown(buttonType))
                            {
                                UIManager.OnMouseButtonDown(buttonType);
                            }

                            lastClickTime = Mouse.CancelDoubleClick ? 0 : ticks;
                        }

                        switch (buttonType)
                        {
                            case MouseButtonType.Left:
                                Mouse.LastLeftButtonClickTime = lastClickTime;

                                break;

                            case MouseButtonType.Middle:
                                Mouse.LastMidButtonClickTime = lastClickTime;

                                break;

                            case MouseButtonType.Right:
                                Mouse.LastRightButtonClickTime = lastClickTime;

                                break;
                        }

                        break;
                    }

                case SDL_EventType.SDL_EVENT_MOUSE_BUTTON_UP when Scene is not null:
                    {
                        SDL_MouseButtonEvent mouse = sdlEvent->button;

                        // The values in MouseButtonType are chosen to exactly match the SDL values
                        var buttonType = (MouseButtonType)mouse.button;

                        uint lastClickTime = 0;

                        switch (buttonType)
                        {
                            case MouseButtonType.Left:
                                lastClickTime = Mouse.LastLeftButtonClickTime;

                                break;

                            case MouseButtonType.Middle:
                                lastClickTime = Mouse.LastMidButtonClickTime;

                                break;

                            case MouseButtonType.Right:
                                lastClickTime = Mouse.LastRightButtonClickTime;

                                break;

                            default:
                                Log.Warn($"No mouse button handled: {mouse.button}");

                                break;
                        }

                        if (lastClickTime != 0xFFFF_FFFF)
                        {
                            if (
                                !Scene.OnMouseUp(buttonType)
                                || UIManager.LastControlMouseDown(buttonType) != null
                            )
                            {
                                UIManager.OnMouseButtonUp(buttonType);
                            }
                        }

                        Mouse.ButtonRelease(buttonType);
                        Mouse.Update(resyncPosition: true);

                        break;
                    }

                case SDL_EventType.SDL_EVENT_GAMEPAD_BUTTON_DOWN when Scene is not null:
                    if (!IsActive || ProfileManager.CurrentProfile == null || !ProfileManager.CurrentProfile.ControllerEnabled)
                    {
                        break;
                    }
                    Controller.OnButtonDown(sdlEvent->gbutton);
                    UIManager.KeyboardFocusControl?.InvokeControllerButtonDown((SDL.SDL_GamepadButton)sdlEvent->gbutton.button);
                    Scene.OnControllerButtonDown(sdlEvent->gbutton);

                    if (sdlEvent->gbutton.button == (byte)SDL.SDL_GamepadButton.SDL_GAMEPAD_BUTTON_RIGHT_STICK)
                    {
                        SDL_Event e = new();
                        e.type = (uint)SDL_EventType.SDL_EVENT_MOUSE_BUTTON_DOWN;
                        e.button.button = (byte)MouseButtonType.Left;
                        SDL_PushEvent(ref e);
                    }
                    else if (sdlEvent->gbutton.button == (byte)SDL.SDL_GamepadButton.SDL_GAMEPAD_BUTTON_LEFT_STICK)
                    {
                        SDL_Event e = new();
                        e.type = (uint)SDL_EventType.SDL_EVENT_MOUSE_BUTTON_DOWN;
                        e.button.button = (byte)MouseButtonType.Right;
                        SDL_PushEvent(ref e);
                    }
                    else if (sdlEvent->gbutton.button == (byte)SDL.SDL_GamepadButton.SDL_GAMEPAD_BUTTON_START && UO.World.InGame)
                    {
                        Gump g = UIManager.GetGump<ModernOptionsGump>();
                        if (g == null)
                        {
                            UIManager.Add(new ModernOptionsGump(UIManager.World));
                        }
                        else
                        {
                            g.Dispose();
                        }
                    }
                    break;

                case SDL_EventType.SDL_EVENT_GAMEPAD_BUTTON_UP when Scene is not null:
                    if (!IsActive || ProfileManager.CurrentProfile == null || !ProfileManager.CurrentProfile.ControllerEnabled)
                    {
                        break;
                    }
                    Controller.OnButtonUp(sdlEvent->gbutton);
                    UIManager.KeyboardFocusControl?.InvokeControllerButtonUp((SDL.SDL_GamepadButton)sdlEvent->gbutton.button);
                    Scene.OnControllerButtonUp(sdlEvent->gbutton);

                    if (sdlEvent->gbutton.button == (byte)SDL.SDL_GamepadButton.SDL_GAMEPAD_BUTTON_RIGHT_STICK)
                    {
                        SDL_Event e = new();
                        e.type = (uint)SDL_EventType.SDL_EVENT_MOUSE_BUTTON_UP;
                        e.button.button = (byte)MouseButtonType.Left;
                        SDL_PushEvent(ref e);
                    }
                    else if (sdlEvent->gbutton.button == (byte)SDL.SDL_GamepadButton.SDL_GAMEPAD_BUTTON_LEFT_STICK)
                    {
                        SDL_Event e = new();
                        e.type = (uint)SDL_EventType.SDL_EVENT_MOUSE_BUTTON_UP;
                        e.button.button = (byte)MouseButtonType.Right;
                        SDL_PushEvent(ref e);
                    }
                    break;

                case SDL_EventType.SDL_EVENT_GAMEPAD_AXIS_MOTION when Scene is not null: //Work around because sdl doesn't see trigger buttons as buttons, they are axis probably for pressure support
                                                                                         //GameActions.Print(typeof(SDL_GamepadButton).GetEnumName((SDL_GamepadButton)sdlEvent->gbutton.button));
                    if (!IsActive || ProfileManager.CurrentProfile == null || !ProfileManager.CurrentProfile.ControllerEnabled)
                    {
                        break;
                    }
                    if (sdlEvent->gbutton.button == (byte)SDL.SDL_GamepadButton.SDL_GAMEPAD_BUTTON_BACK || sdlEvent->gbutton.button == (byte)SDL.SDL_GamepadButton.SDL_GAMEPAD_BUTTON_GUIDE) //Left trigger BACK Right trigger GUIDE
                    {
                        if (sdlEvent->gaxis.value > 32000)
                        {
                            if (
                                ((SDL.SDL_GamepadButton)sdlEvent->gbutton.button == SDL.SDL_GamepadButton.SDL_GAMEPAD_BUTTON_BACK && !Controller.Button_LeftTrigger)
                                || ((SDL.SDL_GamepadButton)sdlEvent->gbutton.button == SDL.SDL_GamepadButton.SDL_GAMEPAD_BUTTON_GUIDE && !Controller.Button_RightTrigger)
                                )
                            {
                                Controller.OnButtonDown(sdlEvent->gbutton);
                                UIManager.KeyboardFocusControl?.InvokeControllerButtonDown((SDL.SDL_GamepadButton)sdlEvent->gbutton.button);
                                Scene.OnControllerButtonDown(sdlEvent->gbutton);
                            }
                        }
                        else if (sdlEvent->gaxis.value < 5000)
                        {
                            Controller.OnButtonUp(sdlEvent->gbutton);
                            UIManager.KeyboardFocusControl?.InvokeControllerButtonUp((SDL.SDL_GamepadButton)sdlEvent->gbutton.button);
                            Scene.OnControllerButtonUp(sdlEvent->gbutton);
                        }
                    }
                    break;
            }

            return true;
        }

        protected override void OnExiting(object sender, EventArgs args)
        {
            Scene?.Dispose();

            // These used to be written while the graphics device tore down. Write them here instead,
            // with the window still up, so a save conflict can be answered - the SDL prompt blocks
            // until it is, without needing the game loop kept alive.
            SDL_GetWindowBordersSize(Window.Handle, out int top, out int left, out _, out _);

            Settings.GlobalSettings.WindowPosition = new Point(
                Math.Max(0, Window.ClientBounds.X - left),
                Math.Max(0, Window.ClientBounds.Y - top)
            );

            Settings.GlobalSettings.Save();
            ProfileManager.SaveGlobalSettings();

            base.OnExiting(sender, args);
        }

        public void TakeScreenshot(string prefix = "screenshot")
        {
            string screenshotsFolder = FileSystemHelper.CreateFolderIfNotExists(
                CUOEnviroment.ExecutablePath,
                "Data",
                "Client",
                "Screenshots"
            );

            string path = Path.Combine(
                screenshotsFolder,
                $"{prefix}_{DateTime.Now:yyyy-MM-dd_hh-mm-ss}.png"
            );

            Color[] colors;
            int width, height;

            // GPU readback must run on the main thread; the encode is offloaded below.
            if (_useScreenRenderTarget && _screenRenderTarget != null && !_screenRenderTarget.IsDisposed)
            {
                width = _screenRenderTarget.Width;
                height = _screenRenderTarget.Height;
                colors = new Color[width * height];
                _screenRenderTarget.GetData(colors);
            }
            else
            {
                width = GraphicManager.PreferredBackBufferWidth;
                height = GraphicManager.PreferredBackBufferHeight;
                colors = new Color[width * height];
                GraphicsDevice.GetBackBufferData(colors);
            }

            // The render target's alpha channel is not fully opaque in the world viewport (lighting
            // and world compositing leave varying alpha). Screenshots are always opaque, so force it.
            for (int i = 0; i < colors.Length; i++)
                colors[i].A = 255;

            SaveScreenshotAsync(colors, width, height, path);
        }

        public void ClipboardScreenshot(Rectangle position, GraphicsDevice graphicDevice)
        {
            var colors = new Color[position.Width * position.Height];

            // GPU readback must run on the main thread; the encode is offloaded below.
            if (_useScreenRenderTarget && _screenRenderTarget != null && !_screenRenderTarget.IsDisposed)
            {
                _screenRenderTarget.GetData(0, position, colors, 0, colors.Length);
            }
            else
            {
                graphicDevice.GetBackBufferData(position, colors, 0, colors.Length);
            }

            // The render target's alpha channel is not fully opaque in the world viewport (lighting
            // and world compositing leave varying alpha). Screenshots are always opaque, so force it.
            for (int i = 0; i < colors.Length; i++)
                colors[i].A = 255;

            string screenshotsFolder = FileSystemHelper.CreateFolderIfNotExists(
                CUOEnviroment.ExecutablePath,
                "Data",
                "Client",
                "Screenshots"
            );

            string path = Path.Combine(
                screenshotsFolder,
                $"screenshot_{DateTime.Now:yyyy-MM-dd_hh-mm-ss}.png"
            );

            SaveScreenshotAsync(colors, position.Width, position.Height, path);
        }

        // PNG encoding and disk I/O run on a background thread so the frame isn't stalled.
        private void SaveScreenshotAsync(Color[] colors, int width, int height, string path) =>
            _ = Task.Run(() =>
            {
                try
                {
                    using var img = new ImageSharpImage(width, height);
                    if (img.DangerousTryGetSinglePixelMemory(out Memory<Rgba32> memory))
                    {
                        MemoryMarshal.AsBytes(colors).CopyTo(MemoryMarshal.AsBytes(memory.Span));
                    }
                    else
                    {
                        img.ProcessPixelRows(accessor =>
                        {
                            for (int y = 0; y < height; y++)
                            {
                                Span<Rgba32> row = accessor.GetRowSpan(y);
                                for (int x = 0; x < width; x++)
                                {
                                    ref Color c = ref colors[y * width + x];
                                    row[x] = new Rgba32(c.R, c.G, c.B, c.A);
                                }
                            }
                        });
                    }

                    var encoder = new PngEncoder
                    {
                        ColorType = PngColorType.RgbWithAlpha,
                        CompressionLevel = PngCompressionLevel.DefaultCompression,
                        SkipMetadata = true,
                        FilterMethod = PngFilterMethod.None,
                        ChunkFilter = PngChunkFilter.ExcludeAll,
                        TransparentColorMode = PngTransparentColorMode.Clear,
                    };

                    using FileStream fileStream = File.Create(path);
                    img.Save(fileStream, encoder);

                    string message = string.Format(TazLang.Get("screenshot_stored_in0"), path);
                    MainThreadQueue.InvokeOnMainThread(() =>
                    {
                        if (ProfileManager.CurrentProfile == null || ProfileManager.CurrentProfile.HideScreenshotStoredInMessage)
                        {
                            Log.Info(message);
                        }
                        else
                        {
                            GameActions.Print(UO.World, message, 0x44, MessageType.System);
                        }
                    });
                }
                catch (Exception ex)
                {
                    Log.Error($"error saving screenshot: {ex}");
                }
            });

        private static void FnaLogInfo(string message) => Log.Info(message);

        private static void FnaLogWarn(string message)
        {
            {
                // This message spams the console and is generally unhelpful.
                if (message == null || message.StartsWith("Scissor rect and viewport"))
                    return;

                Log.Warn(message);
            }
        }

        private static void FnaLogError(string message) => Log.Error(message);


        private static void RegisterFnaLoggerListeners()
        {
            FNALoggerEXT.LogInfo += FnaLogInfo;
            FNALoggerEXT.LogWarn += FnaLogWarn;
            FNALoggerEXT.LogError += FnaLogError;
        }
    }
}
