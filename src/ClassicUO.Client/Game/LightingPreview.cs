using System;
using Microsoft.Xna.Framework;

namespace ClassicUO.Game;

internal enum PreviewWeather { Server, Clear, Cloudy, Rain, Snow }

internal readonly record struct SunShadowQuad(Vector2 Origin, Vector2 Right, Vector2 Top);

internal sealed class LightingPreview
{
    internal const int DawnStartMinute = 5 * 60 + 30;
    internal const int DawnEndMinute = 7 * 60;
    internal const int NoonMinute = 12 * 60;
    internal const int DuskStartMinute = 19 * 60 + 30;
    internal const int DuskEndMinute = 20 * 60 + 30;

    internal int Minute { get; set; } = 720;
    internal bool OverrideTime { get; set; }
    internal PreviewWeather Weather { get; set; }
    internal int Precipitation { get; set; } = 35;
    internal float? Wetness { get; set; }
    internal float ShadowDensity { get; set; } = 1f;
    internal float SpecularStrength { get; set; } = 1f;
    internal float AoStrength { get; set; } = 1f;
    internal float RoughnessStrength { get; set; } = 1f;

    internal SiegeClimate Siege { get; set; }
    internal bool OverrideLight => Siege.Visible || OverrideTime || Weather != PreviewWeather.Server;
    internal Vector3 LightColor { get; private set; }
    internal Vector2 ShadowPerPixel { get; private set; }
    internal float ShadowOpacity { get; private set; }
    internal float MobileShadowOpacity { get; private set; }
    internal float LocalLightStrength { get; private set; }
    internal Quaternion TerrainNormalRotation { get; private set; }
    internal float TerrainLightStrength { get; private set; }
    internal Vector3 SunDirection { get; private set; }
    internal Vector4 HorizonReflection { get; private set; }

    internal static SunShadowQuad ProjectStaticShadow(Vector2 topLeft, float width, float height,
        float rootY, Vector2 direction)
    {
        float nearHeight = Math.Max(0, rootY - (topLeft.Y + height));
        float farHeight = Math.Max(nearHeight + 1, rootY - topLeft.Y);
        var shape = StaticShape(width, nearHeight, farHeight, direction);
        return shape with { Origin = new Vector2(topLeft.X, rootY) + shape.Origin };
    }

    internal static SunShadowQuad StaticShape(float width, float nearHeight, float farHeight, Vector2 direction) =>
        new(direction * nearHeight, new Vector2(width, 0), direction * (farHeight - nearHeight));

    internal static void ProjectBuildingColumn(Vector2 ground, Vector2 delta, Span<SunShadowQuad> quads)
    {
        var east = new Vector2(22, 22);
        var south = new Vector2(-22, 22);
        Vector2 corner = ground - (east + south) * .5f;

        // The original and translated footprints plus the swept leading edges
        // form the complete extrusion on the ground plane.
        quads[0] = new SunShadowQuad(corner, east, south);
        quads[1] = new SunShadowQuad(corner + delta, east, south);
        quads[2] = new SunShadowQuad(corner + (delta.X + delta.Y >= 0 ? east : Vector2.Zero), south, delta);
        quads[3] = new SunShadowQuad(corner + (delta.Y - delta.X >= 0 ? south : Vector2.Zero), east, delta);
    }

    internal Vector2 GetShadowTop(float height)
    {
        var top = ShadowPerPixel * height;
        if (Math.Abs(top.Y) < height * .12f)
            top.Y = MathF.CopySign(height * .12f, top.Y);
        return top;
    }

    internal Vector2 GetMobileShadowDirection()
    {
        var direction = Vector2.Lerp(new Vector2(0, -.12f), ShadowPerPixel, MathHelper.SmoothStep(0, 1, TerrainLightStrength * .8f + Math.Min(.2f, TerrainLightStrength)));
        if (Math.Abs(direction.Y) < .075f)
            direction.Y = MathF.CopySign(.075f, direction.Y);
        return direction;
    }

    internal static (Vector2 Bottom, Vector2 Top, Vector2 Right) ProjectMountedShadow(
        Vector2 anchor, Vector2 sprite, float width, float height, Vector2 direction)
    {
        // Wing and tail pixels can extend below the mount origin in the sprite. Keep their projected
        // height above the receiver and lay the wings across the shadow axis, not along the light.
        var lateral = Vector2.Normalize(new Vector2(Math.Abs(direction.Y), -MathF.CopySign(1, direction.Y) * direction.X));
        float nearHeight = Math.Max(0, anchor.Y - sprite.Y - height);
        float farHeight = Math.Max(nearHeight + height * .15f, anchor.Y - sprite.Y);
        return (anchor + lateral * (sprite.X - anchor.X) + direction * nearHeight,
            direction * (farHeight - nearHeight), lateral * width);
    }

    internal void Update(float serverLight, WeatherType? serverWeather)
    {
        float cloud = Siege.Visible ? Siege.Cloud : Weather switch
        {
            PreviewWeather.Cloudy => .72f,
            PreviewWeather.Rain or PreviewWeather.Snow => .86f,
            PreviewWeather.Server when serverWeather is WeatherType.WT_RAIN or WeatherType.WT_SNOW
                or WeatherType.WT_STORM_APPROACH or WeatherType.WT_STORM_BREWING => .82f,
            _ => 0f
        };

        if (!OverrideTime)
        {
            LightColor = new Vector3(serverLight * (1f - cloud * .2f));
            if (Siege.Visible)
                LightColor = LightColor * Vector3.Lerp(Vector3.One, new Vector3(.91f, .96f, 1f), cloud)
                    + new Vector3(.12f, .15f, .19f) * Siege.Lightning;
            return;
        }

        // World east projects down-right. The deliberately asymmetric day keeps solar noon at
        // 12:00 while constraining the art-directed warm periods to 05:30-07:00 and 19:30-20:30.
        // Outside those intervals the light is either neutral daylight or the cool night sky.
        (float elevation, float east) = GetSolarPosition(Minute);
        float daylight = MathHelper.SmoothStep(0, 1, Math.Clamp((elevation + .13f) / .5f, 0, 1));
        float direct = MathHelper.SmoothStep(0, 1, Math.Clamp(elevation / .35f, 0, 1)) * (1f - cloud * .84f);
        float noon = MathHelper.SmoothStep(0, 1, Math.Clamp((elevation - .22f) / .72f, 0, 1));
        float dawnWarmth = WindowWeight(Minute, DawnStartMinute, DawnEndMinute);
        float duskWarmth = WindowWeight(Minute, DuskStartMinute, DuskEndMinute);
        var neutralSun = new Vector3(.98f, .97f, .95f);
        var sunlit = Vector3.Lerp(neutralSun, new Vector3(.99f, .83f, .62f), dawnWarmth);
        sunlit = Vector3.Lerp(sunlit, new Vector3(.98f, .68f, .45f), duskWarmth);
        sunlit = Vector3.Lerp(sunlit, neutralSun, noon * (1f - Math.Max(dawnWarmth, duskWarmth)));
        var sky = new Vector3(.23f, .29f, .43f);
        LightColor = Vector3.Lerp(sky, sunlit, daylight);
        LightColor = Vector3.Lerp(LightColor, Vector3.Lerp(sky, new Vector3(.59f, .63f, .69f), daylight), cloud * .75f);
        LocalLightStrength = MathHelper.Lerp(1f, .14f, daylight * (1f - cloud * .45f));

        float projectedEast = east * .70710678f;
        ShadowPerPixel = new Vector2(-projectedEast, -projectedEast) / Math.Max(.36f, elevation);
        float density = Math.Clamp(ShadowDensity, 0f, 2f);
        ShadowOpacity = direct * MathHelper.Lerp(.22f, .34f, noon) * density;
        MobileShadowOpacity = Math.Max(.055f * density, ShadowOpacity);

        var sun = new Vector3(projectedEast, projectedEast, Math.Max(0, elevation));
        SunDirection = new Vector3(east, 0, Math.Max(0, elevation));
        SunDirection = Vector3.Normalize(SunDirection);
        // Approximate sky reflected by the camera-facing sides of polished
        // sprites. Keep the direct sun and its projected shadows in place.
        float skySide = east * .36f;
        var horizon = Vector3.Normalize(new Vector3(.44f + skySide, .44f - skySide, .59f));
        HorizonReflection = new Vector4(horizon, direct * Math.Abs(east));
        var fixedLight = new Vector3(0, .70710678f, .70710678f);
        TerrainNormalRotation = Quaternion.Normalize(new Quaternion(
            Vector3.Cross(sun, fixedLight), 1f + Vector3.Dot(sun, fixedLight)));
        TerrainLightStrength = direct;
    }

    private static (float Elevation, float East) GetSolarPosition(int minute)
    {
        if (minute < DawnStartMinute || minute > DuskEndMinute)
            return (-.2f, minute < DawnStartMinute ? 1f : -1f);

        float phase;
        if (minute <= NoonMinute)
            phase = MathHelper.Lerp(0, MathF.PI * .5f, (minute - DawnStartMinute) / (float)(NoonMinute - DawnStartMinute));
        else
            phase = MathHelper.Lerp(MathF.PI * .5f, MathF.PI, (minute - NoonMinute) / (float)(DuskEndMinute - NoonMinute));

        float elevation;
        if (minute < DawnEndMinute)
        {
            float rise = (minute - DawnStartMinute) / (float)(DawnEndMinute - DawnStartMinute);
            elevation = MathF.Sin(rise * MathF.PI * .5f) * .55f;
        }
        else if (minute <= NoonMinute)
        {
            float rise = (minute - DawnEndMinute) / (float)(NoonMinute - DawnEndMinute);
            elevation = MathHelper.Lerp(.55f, 1f, MathHelper.SmoothStep(0, 1, rise));
        }
        else if (minute < DuskStartMinute)
        {
            float fall = (minute - NoonMinute) / (float)(DuskStartMinute - NoonMinute);
            elevation = MathHelper.Lerp(1f, .55f, MathHelper.SmoothStep(0, 1, fall));
        }
        else
        {
            float fall = (minute - DuskStartMinute) / (float)(DuskEndMinute - DuskStartMinute);
            elevation = MathF.Cos(fall * MathF.PI * .5f) * .55f;
        }

        return (elevation, MathF.Cos(phase));
    }

    private static float WindowWeight(int minute, int start, int end)
    {
        if (minute <= start || minute >= end)
            return 0;

        float normalized = (minute - start) / (float)(end - start);
        return MathF.Sin(normalized * MathF.PI);
    }
}
