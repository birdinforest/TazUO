// SPDX-License-Identifier: BSD-2-Clause

float4x4 Camera;
float4x4 Model;
float4x4 NormalMatrix;
float4x4 LightView;
float3 SunDirection;
float3 AmbientColor;
float4 Lighting;
float4 Surface;
float3 MaterialTint;
float4 RoomLights[6];
int RoomLightCount;
float4 PickColor;
float HueMode;
float3 OrbitLamp;
float3 ShadowFeet;
float3 ShadowRight;
float2 ShadowSize;
float2 ShadowAnchor;
float4 ShadowUV;
texture Albedo;
texture Detail;
texture Orm;
texture ShadowMap;
texture HuePalette;
texture ShadowCasterTexture;

sampler BaseSampler = sampler_state { Texture = <Albedo>; };
sampler DetailSampler = sampler_state { Texture = <Detail>; };
sampler OrmSampler = sampler_state { Texture = <Orm>; };
sampler ShadowSampler = sampler_state { Texture = <ShadowMap>; MinFilter = POINT; MagFilter = POINT; AddressU = CLAMP; AddressV = CLAMP; };
sampler HueSampler = sampler_state { Texture = <HuePalette>; MinFilter = POINT; MagFilter = POINT; AddressU = CLAMP; AddressV = CLAMP; };
sampler ShadowCasterSampler = sampler_state { Texture = <ShadowCasterTexture>; MinFilter = LINEAR; MagFilter = LINEAR; AddressU = CLAMP; AddressV = CLAMP; };

struct VIn
{
    float4 Position : POSITION0;
    float3 Normal : NORMAL0;
    float2 UV : TEXCOORD0;
};

struct VOut
{
    float4 Position : POSITION0;
    float2 UV : TEXCOORD0;
    float3 Normal : TEXCOORD1;
    float4 Light : TEXCOORD2;
    float3 World : TEXCOORD3;
};

VOut WorldVertex(VIn v)
{
    VOut o;
    float4 world = mul(v.Position, Model);
    o.Position = mul(world, Camera);
    o.UV = v.UV;
    o.Normal = mul(v.Normal, (float3x3)NormalMatrix);
    o.Light = mul(world, LightView);
    o.World = world.xyz;
    return o;
}

VOut ShadowVertex(VIn v)
{
    VOut o = WorldVertex(v);
    o.Position = o.Light;
    return o;
}

float4 PackShadow(VOut v) : COLOR0
{
    float depth = min(v.Light.z / v.Light.w, .99999);
    float3 rgb = frac(depth * float3(1, 255, 65025));
    rgb.xy -= rgb.yz / 255;
    return float4(rgb, 1);
}

float4 PickPixel(VOut v) : COLOR0
{
    clip(tex2D(BaseSampler, v.UV).a - .5);
    return PickColor;
}

float SampleShadow(float2 uv, float depth)
{
    float stored = dot(tex2D(ShadowSampler, uv).rgb, float3(1, 1.0/255, 1.0/65025));
    return depth <= stored ? 1 : 0;
}

float ShadowVisibility(float4 light, float facing)
{
    float3 p = light.xyz / light.w;
    float2 uv = float2(p.x * .5 + .5, .5 - p.y * .5);
    if (any(uv < .002) || any(uv > .998) || p.z < 0 || p.z > 1) return 1;
    float depth = p.z - (.0009 + .0018 * (1-facing));
    float d = Lighting.w;
    return .25 * (SampleShadow(uv + float2(-d,-d),depth) + SampleShadow(uv + float2(d,-d),depth)
                + SampleShadow(uv + float2(-d,d),depth) + SampleShadow(uv + float2(d,d),depth));
}

float3 OctNormal(float2 xy)
{
    float3 n = float3(xy, 1 - abs(xy.x) - abs(xy.y));
    n.xy += (n.xy >= 0 ? -1 : 1) * saturate(-n.z);
    return normalize(n.xzy);
}

float3 Linear(float3 c)
{
    return lerp(c / 12.92, pow((c+.055)/1.055,2.4), step(.04045,c));
}

float3 Srgb(float3 c)
{
    c = max(c, 0);
    return lerp(c * 12.92, 1.055 * pow(abs(c), 1/2.4) - .055, step(.0031308,c));
}

float4 WorldPixel(VOut v) : COLOR0
{
    float4 source = tex2D(BaseSampler, v.UV);
    clip(source.a - .5);
    float3 pigment = saturate(source.rgb / source.a) * MaterialTint;
    if (HueMode > 0 && (HueMode < 1.5 || (abs(pigment.r-pigment.g) < .003 && abs(pigment.r-pigment.b) < .003)))
        pigment = tex2D(HueSampler, float2((floor(pigment.r*31+.5)+.5)/32,.5)).rgb;

    if (Lighting.z == 0)
        return float4(pigment, 1);

    float4 detail = tex2D(DetailSampler, v.UV);
    float3 dx = ddx(v.World), dy = ddy(v.World);
    float2 uvx = ddx(v.UV), uvy = ddy(v.UV);
    float3 base = normalize(v.Normal);
    float3 n = base;
    float roughness = Surface.y;
    float ao = 1;
    float metal = 0;
    if (Surface.x == 1)
    {
        n = normalize(lerp(base, OctNormal(detail.rg*2-1), .8));
        roughness = detail.b;
        ao = detail.a;
    }
    else if (Surface.x >= 2)
    {
        float3 axis = abs(base.x) > .999 ? float3(0,0,1) : float3(1,0,0);
        float3 tangent = normalize(axis - base * dot(axis,base));
        float3 bitangent = cross(tangent,base);
        float2 xy = detail.rg * 2 - 1;
        if (Surface.x == 2)
        {
            n = normalize(base + tangent*xy.x + bitangent*xy.y);
            roughness = detail.b;
            ao = detail.a;
        }
        else
        {
            float3 bump = detail.rgb*2-1;
            float orientation = uvx.x*uvy.y-uvx.y*uvy.x >= 0 ? 1 : -1;
            float3 t = (dx*uvy.y - dy*uvx.y)*orientation;
            float3 b = (dy*uvx.x - dx*uvy.x)*orientation;
            if (dot(t,t) > .0000000001 && dot(b,b) > .0000000001)
            {
                tangent = normalize(t - base*dot(t,base));
                bitangent = normalize(b - base*dot(b,base));
            }
            n = normalize(tangent*bump.x + bitangent*bump.y + base*bump.z);
            float3 orm = tex2D(OrmSampler, v.UV).rgb;
            ao = orm.r;
            roughness = orm.g;
            metal = orm.b;
        }
    }

    float3 albedo = Linear(pigment);
    float3 view = normalize(float3(1,.73,1));
    float3 halfVector = normalize(view + SunDirection);
    float nl = saturate(dot(n, SunDirection));
    float nv = max(.01, saturate(dot(n,view)));
    float nh = saturate(dot(n,halfVector));
    float vh = saturate(dot(view,halfVector));
    roughness = max(.12, roughness);
    float a2 = pow(roughness,4);
    float denominator = nh*nh*(a2-1)+1;
    float distribution = a2 / max(.0001, 3.14159*denominator*denominator);
    float k = pow(roughness+1,2)*.125;
    float geometry = (nv/(nv*(1-k)+k)) * (nl/(nl*(1-k)+k));
    float3 f0 = lerp(float3(.04,.04,.04),albedo,metal);
    float3 fresnel = f0+(1-f0)*pow(1-vh,5);
    float3 direct = (1-fresnel)*(1-metal)*albedo + fresnel * distribution * geometry / max(.04,4*nv*nl);
    float shadow = ShadowVisibility(v.Light,nl);
    float3 lit = albedo * AmbientColor * Lighting.x * (.4+.6*ao) + direct * nl * Lighting.y * shadow;
    [unroll] for (int i = 0; i < 6; i++)
    {
        if (i >= RoomLightCount) break;
        float3 toLamp = RoomLights[i].xyz - v.World;
        float dist = length(toLamp);
        float falloff = pow(saturate(1 - dist / RoomLights[i].w), 2);
        lit += albedo * float3(1, .65, .34) * falloff * max(.16, dot(n, toLamp / max(dist, .001))) * .56;
    }
    return float4(saturate(Srgb(lit)),1);
}

float OrbitShadowAt(float3 world)
{
    float3 ray = world - OrbitLamp;
    float shadow = 0;
    float3 planeNormal = normalize(float3(OrbitLamp.x - ShadowFeet.x, 0, OrbitLamp.z - ShadowFeet.z));
    float denominator = dot(ray, planeNormal);
    if (abs(denominator) > .0001)
    {
        float t = dot(ShadowFeet - OrbitLamp, planeNormal) / denominator;
        float3 at = OrbitLamp + ray * t - ShadowFeet;
        float2 bodyUV = float2(dot(at, ShadowRight) / ShadowSize.x + ShadowAnchor.x,
            ShadowAnchor.y - at.y / ShadowSize.y);
        // The caster starts at the feet. Only receivers behind that plane,
        // along the light's outgoing direction, may receive the silhouette.
        float2 away = ShadowFeet.xz - OrbitLamp.xz;
        float behindFeet = dot(world.xz - ShadowFeet.xz, away);
        if (t > 0 && t <= 1 && behindFeet >= 0 && all(bodyUV >= 0) && all(bodyUV <= 1))
            shadow = tex2D(ShadowCasterSampler, lerp(ShadowUV.xy, ShadowUV.zw, bodyUV)).a;
    }

    return shadow;
}

float4 OrbitReceiverPixel(VOut v) : COLOR0
{
    float3 ray = v.World - OrbitLamp;
    float distanceSquared = dot(ray, ray);
    clip(64 - distanceSquared);
    float4 source = tex2D(BaseSampler, v.UV);
    clip(source.a - .5);

    float3 lampDirection = -ray * rsqrt(max(.000001, distanceSquared));
    float3 normal = normalize(v.Normal);
    float incidence = dot(normal, lampDirection);
    if (Surface.z > .5)
        incidence = abs(incidence);
    float falloff = saturate(1 - distanceSquared / 64);
    float shadow = OrbitShadowAt(v.World);

    // The silhouette blocks this lamp's contribution. Only a small contact term
    // darkens the lighting already drawn by the room and sun.
    float facing = saturate(incidence);
    float diffuse = facing * falloff * falloff * 1.1 / (1 + .10 * distanceSquared);
    float3 fromFeet = v.World - ShadowFeet;
    float contact = .28 * saturate(1 - dot(fromFeet, fromFeet) / 4) * facing * falloff;
    return float4(source.rgb * float3(1, .56, .19) * diffuse * (1 - shadow),
        shadow * contact);
}

VOut SpriteShadowVertex(VIn v)
{
    VOut o = (VOut)0;
    o.Position = mul(v.Position, Camera);
    o.World = v.Position.xyz;
    return o;
}

float4 SpriteShadowPixel(VOut v) : COLOR0
{
    float3 ray = v.World - OrbitLamp;
    float falloff = saturate(1 - dot(ray, ray) / 64);
    float2 fromFeet = v.World.xz - ShadowFeet.xz;
    float contact = saturate(1 - dot(fromFeet, fromFeet) / .045);
    return float4(0, 0, 0, max(OrbitShadowAt(v.World) * falloff * .56, contact * .35));
}

technique World { pass P0 { VertexShader = compile vs_3_0 WorldVertex(); PixelShader = compile ps_3_0 WorldPixel(); } }
technique Shadow { pass P0 { VertexShader = compile vs_3_0 ShadowVertex(); PixelShader = compile ps_3_0 PackShadow(); } }
technique Pick { pass P0 { VertexShader = compile vs_3_0 WorldVertex(); PixelShader = compile ps_3_0 PickPixel(); } }
technique OrbitReceiver { pass P0 { VertexShader = compile vs_3_0 WorldVertex(); PixelShader = compile ps_3_0 OrbitReceiverPixel(); } }
technique OrbitSpriteShadow { pass P0 { VertexShader = compile vs_3_0 SpriteShadowVertex(); PixelShader = compile ps_3_0 SpriteShadowPixel(); } }
