using Microsoft.Xna.Framework;

namespace ClassicUO.Renderer;

// Geometry and incident light for one world sprite. Default keeps the world
// material path out of UI, shadow masks, emissive effects and the lightmap.
public readonly record struct SurfaceLighting(Vector3 Normal, float Roughness, float Height,
    Vector4 LocalLight, bool HasMaps = false, bool Terrain = false,
    float GroundY = float.NaN, float Detail = 1f);
