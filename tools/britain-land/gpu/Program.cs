using System.Buffers.Binary;
using System.Reflection;
using System.Runtime.Loader;
using System.Text.Json;
using ClassicUO.Configuration;
using ClassicUO.Renderer;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

string dll = args[0];
AssemblyLoadContext.Default.Resolving += (context, name) => {
    string file = Path.Combine(dll, name.Name + ".dll");
    return File.Exists(file) ? context.LoadFromAssemblyPath(file) : null;
};
using var check = new CheckGame(args[1], args[2], args[3]);
check.Run();

sealed class CheckGame : Game
{
    const BindingFlags Instance = BindingFlags.Instance | BindingFlags.NonPublic;
    readonly GraphicsDeviceManager manager;
    readonly string root;
    readonly string map;
    readonly string output;

    public CheckGame(string root, string map, string output)
    {
        this.root = root;
        this.map = map;
        this.output = output;
        manager = new GraphicsDeviceManager(this) { PreferredBackBufferWidth=620,PreferredBackBufferHeight=390 };
    }

    protected override void LoadContent()
    {
        using var batcher = new UltimaBatcher2D(GraphicsDevice);
        using var texture = new Texture2D(GraphicsDevice,44,44);
        SpriteInfo original = new() { Texture=texture, UV=new Rectangle(0,0,44,44) };
        var type = typeof(Profile).Assembly.GetType("ClassicUO.Game.SkaraHdMaterials",true);
        var get = type.GetMethod("GetLand", Instance,null,
            [typeof(SpriteInfo),typeof(ushort),typeof(Point),typeof(ushort),typeof(bool)],null);
        var start = type.GetMethod("BeginFrame",Instance,null,
            [typeof(int), typeof(Profile),typeof(UltimaBatcher2D),typeof(bool)],null);
        var zoom = type.GetMethod("SetLandZoom",Instance);
        var blend = type.GetMethod("FarBlend",Instance);
        using var pack = (IDisposable)Activator.CreateInstance(type,nonPublic:true);
        var profile = new Profile { WorldHdAssets=true, SkaraRoadRelief=100 };
        start.Invoke(pack,[1,profile,batcher,true]);
        string swatch = Path.Combine(AppContext.BaseDirectory, "Data", "WorldMaterials", "SkaraHD");
        if (!File.Exists(Path.Combine(swatch, "road-44.png")))
        {
            zoom.Invoke(pack,[1f,44]);
            var fallback=(SpriteInfo)get.Invoke(pack,[original,(ushort)0x03E9,new Point(2998,1043),(ushort)0x03E9,false]);
            bool has176 = File.Exists(Path.Combine(swatch,"road.png"));
            bool hasFar = has176 && File.Exists(Path.Combine(swatch,"road-far.png"));
            if ((has176 && (fallback.Texture==texture || fallback.UV.Width!=176)) ||
                (!has176 && fallback.Texture!=texture) || fallback.HasFarVariant!=hasFar)
                throw new Exception("Missing artwork did not follow 44→176→native / missing far→near");
            Console.WriteLine($"PASS fallback {(has176 ? "176px" : "original")}. Far variant present: {fallback.HasFarVariant}");
            Exit();
            return;
        }
        int checks = 0;
        var lookup = new Dictionary<ushort, ushort>();
        foreach (string file in Directory.EnumerateFiles(Path.Combine(root,"land"),"*.json"))
        {
            using var doc = JsonDocument.Parse(File.ReadAllText(file));
            var row = doc.RootElement;
            ushort id=Convert.ToUInt16(row.GetProperty("graphic").GetString(),16);
            ushort tex=Convert.ToUInt16(row.GetProperty("texId").GetString(),16);
            lookup[id] = tex;
            var ex = row.GetProperty("example");
            Point point=new(ex[0].GetInt32(),ex[1].GetInt32());
            bool fill=row.GetProperty("status").GetString()=="original-fill";
            foreach (int resolution in new[]{44,88,176,252})
            foreach (bool slope in new[]{false,true})
            {
                zoom.Invoke(pack,[1f,resolution]);
                SpriteInfo sprite=(SpriteInfo)get.Invoke(pack,[original,id,point,tex,slope]);
                bool valid = fill ? sprite.Texture==texture : sprite.Texture!=texture &&
                    sprite.UV.Width==resolution && sprite.UV.Height==resolution &&
                    sprite.HasSurfaceMaps && sprite.HasFarVariant;
                if(!valid) throw new Exception($"atlas {id:X4} {resolution} slope={slope} -> {sprite.UV}, far={sprite.HasFarVariant}");
                checks++;
            }
        }
        if (!output.Equals("-")) DrawFrames(batcher, texture, pack, get, zoom, blend, lookup);
        SpriteInfo wrongTex=(SpriteInfo)get.Invoke(pack,[original,(ushort)0x0232,new Point(2954,1094),(ushort)0x0233,true]);
        if(wrongTex.Texture!=texture) throw new Exception("TexID mismatch failed to fall back");
        Console.WriteLine($"PASS {checks} GPU atlas checks and TexID fallback");
        Exit();
    }

    void DrawFrames(UltimaBatcher2D batcher, Texture2D tex, IDisposable pack, MethodInfo get,
        MethodInfo zoom, MethodInfo blend, Dictionary<ushort, ushort> ids)
    {
        const int width=620, height=390;
        var raw=File.ReadAllBytes(map);
        var cardinal=new (int x, int y)[] { (0,-1),(1,0),(0,1),(-1,0) };
        var corners=new (int x, int y)[] { (0,0),(1,0),(0,1),(1,1) };
        var pan=new (int x, int y)[] { (0,0),(-1,-1),(0,-1),(1,-1),(1,0),
                                      (1,1),(0,1),(-1,1),(-1,0) };
        var isometric=new Vector3(0,0,1);
        var orig=new SpriteInfo { Texture=tex, UV=new Rectangle(0,0,44,44) };
        using var target=new RenderTarget2D(GraphicsDevice,width,height,false,SurfaceFormat.Color,DepthFormat.None);
        using var palette=new Texture2D(GraphicsDevice,1,1);
        palette.SetData(new[] { Color.White });
        batcher.SetHuePalettes(palette,palette);
        batcher.SetSurfaceSun(new Vector4(.4f,-.3f,.86f,.22f));
        batcher.SetSurfacePreviewMaterial(Vector3.One,Vector4.Zero);
        Directory.CreateDirectory(output);

        (ushort g, sbyte z) ReadCell(int x,int y)
        {
            int block=(x/8)*512+y/8;
            int start=block*196+4+((y%8)*8+x%8)*3;
            return (BinaryPrimitives.ReadUInt16LittleEndian(raw.AsSpan(start,2)), (sbyte)raw[start+2]);
        }

        int frames=0;
        foreach(var (scene, px,py) in new[]{ ("road",2998,1043),("cliff",2950,1103),("slab",2977,1041),("bank",3027,1076) })
        foreach(float inv in new[]{.55f,1f,1.4f,1.9f})
        foreach(var (mx,my) in pan)
        {
            if(scene!="road" && (mx!=0 || my!=0)) continue;

            GraphicsDevice.SetRenderTarget(target);
            var clear = new Color(28,32,33);
            GraphicsDevice.Clear(clear);
            int cx=px+mx,cy=py+my;
            float scale=1/inv;
            float dx=width/2f-(22*(cx-cy)+22)*scale;
            float dy=height/2f-(22*(cx+cy)+22-4*ReadCell(cx,cy).z)*scale;
            zoom.Invoke(pack,[inv,176]);
            batcher.Begin(null,Matrix.CreateScale(scale,scale,1) * Matrix.CreateTranslation(dx,dy,0));
            int tiles=0;
            int expectedWidth=inv switch { .55f=>252,1f=>176,1.4f=>88,1.9f=>44,_=>0 };
            for(int row=-24; row<=24;row++)
            for(int a=-12;a<=12;a++)
            {
                int b=row-a;
                if(Math.Abs(b)>12) continue;
                int x=cx+a,y=cy+b;
                var (g,z)=ReadCell(x,y);
                if(!ids.TryGetValue(g,out ushort id) || g is 0x0066 or 0x0244) continue;
                var zs=corners.Select(c=>(int)ReadCell(x+c.x,y+c.y).z).ToArray();
                bool slope=corners.Any(c=>cardinal.Any(n=>ReadCell(x+c.x+n.x,y+c.y+n.y).z!=ReadCell(x+c.x,y+c.y).z));
                var pos=new Vector2(22*(x-y),22*(x+y)-(slope?0:4*z));
                if(pos.X*scale+dx>width+120 || pos.X*scale+dx< -120 || pos.Y*scale+dy>height+200 || pos.Y*scale+dy< -160) continue;
                var sprite=(SpriteInfo)get.Invoke(pack,[orig,g,new Point(x,y),id,slope]);
                if(sprite.Texture==tex) continue;
                if(sprite.UV.Width!=expectedWidth) throw new Exception($"Unexpected tier: {sprite.UV.Width}, expected {expectedWidth}");
                var offsets=slope ? new UltimaBatcher2D.YOffsets { Top=zs[0]*4,Right=zs[1]*4,Left=zs[2]*4,Bottom=zs[3]*4 } : default;
                var material=new SurfaceLighting(slope?Vector3.Zero:Vector3.UnitZ,.82f,z*4,Vector4.Zero,
                    HasMaps:sprite.HasSurfaceMaps,Terrain:true);
                batcher.DrawStretchedLand(sprite.Texture,pos,sprite.UV,ref offsets,ref isometric,ref isometric,
                    ref isometric,ref isometric,new Vector3(0,0,1),0,(float)blend.Invoke(pack,[sprite]),material,
                    slope ? null : Vector2.One,null);
                tiles++;
            }
            batcher.End();
            GraphicsDevice.SetRenderTarget(null);
            var pixels=new Color[width*height];
            target.GetData(pixels);
            int visible=pixels.Count(c=>c!=clear);
            if(tiles==0 || visible<1000) throw new Exception($"Blank GPU render {scene} {inv} {mx},{my}");
            string name=$"{scene}-{(int)(inv*100):D3}-{mx+1}{my+1}.png";
            if(mx==0 && my==0 || (scene=="road" && inv==1.4f))
            {
                using var stream=File.Create(Path.Combine(output,name));
                target.SaveAsPng(stream,width,height);
            }
            Console.WriteLine($"{name} {expectedWidth}px, {tiles} drawn tiles, {visible} changed pixels");
            frames++;
        }
        Console.WriteLine($"PASS {frames} matching-map GPU draw frames");
    }
}
