#define NONE 0
#define HUED 1
#define PARTIAL_HUED 2
#define HUE_TEXT_NO_BLACK 3
#define HUE_TEXT 4
#define LAND 5
#define LAND_COLOR 6
#define SPECTRAL 7
#define SHADOW 8
#define LIGHTS 9
#define EFFECT_HUED 10
#define OUTLINE 11
#define GUMP 20

const static float3 LIGHT_DIRECTION = float3(0.0f, 1.0f, 1.0f);

const static float HUE_ROWS = 1024;
const static float HUE_COLUMNS = 16;
const static float HUE_WIDTH = 32;
const static float HUES_PER_TEXTURE = HUE_ROWS * HUE_COLUMNS;

float4x4 MatrixTransform;
float4x4 WorldMatrix;
float2 Viewport;
float Brightlight;
float2 TexelSize;
float4 MaterialFrame; // world projection offset, seconds, precipitation wetness
float4 SurfaceSun; // world-space direction and direct intensity
float3 SurfacePreviewSkip; // bypass normal, AO or roughness during a client comparison
float3 SurfaceStrengthAdjustment; // specular, AO, roughness relative to their 100% defaults
float4 SurfaceHorizonReflection; // reflected sky direction and intensity for preview

sampler DrawSampler : register(s0);
sampler HueSampler0 : register(s1);
sampler HueSampler1 : register(s2);
sampler SurfaceSampler : register(s4);

// The baseline build has only the original pass. The other builds include
// that pass for UI, outlines, rifts, mipmapped and single-texture batches.
#if WORLD_PAGES >= 2
float4 PageTexelHeight;
sampler Draw1 : register(s5);
sampler Surface1 : register(s6);
#if WORLD_PAGES == 4
sampler Draw2 : register(s7);
sampler Surface2 : register(s8);
sampler Draw3 : register(s9);
sampler Surface3 : register(s10);
#endif

// Eligible atlases have just level zero. Explicit LOD allows the branch
// to skip the other samplers without taking derivatives across primitives.
float4 sample_color(float2 uv, float page)
{
    float4 coord = float4(uv, 0, 0);
    [branch] if (page < .5) return tex2Dlod(DrawSampler, coord);
#if WORLD_PAGES == 4
    [branch] if (page > 2.5) return tex2Dlod(Draw3, coord);
    [branch] if (page > 1.5) return tex2Dlod(Draw2, coord);
#endif
    return tex2Dlod(Draw1, coord);
}

float4 sample_surface(float2 uv, float page)
{
    float4 coord = float4(uv, 0, 0);
    [branch] if (page < .5) return tex2Dlod(SurfaceSampler, coord);
#if WORLD_PAGES == 4
    [branch] if (page > 2.5) return tex2Dlod(Surface3, coord);
    [branch] if (page > 1.5) return tex2Dlod(Surface2, coord);
#endif
    return tex2Dlod(Surface1, coord);
}
#endif

struct VS_INPUT
{
	float4 Position : POSITION0;
	float3 Normal	: NORMAL0;
	float3 TexCoord : TEXCOORD0;
	float3 Hue		: TEXCOORD1;
    float4 Surface  : TEXCOORD2;
    float4 PointLight : TEXCOORD3;
#if WORLD_PAGES >= 2
    float Page : TEXCOORD4;
#endif
};

struct PS_INPUT
{
	float4 Position : POSITION0;
	float3 TexCoord : TEXCOORD0;
	float3 Normal	: TEXCOORD1;
	float3 Hue		: TEXCOORD2;
    float2 DrawPosition : TEXCOORD3;
    float4 Surface : TEXCOORD4;
    float4 PointLight : TEXCOORD5;
#if WORLD_PAGES >= 2
    float Page : TEXCOORD6;
#endif
};

float3 get_rgb(float gray, float hue)
{
    float halfPixelX = (1.0f / (HUE_COLUMNS * HUE_WIDTH)) * 0.5f;
    float hueColumnWidth = 1.0f / HUE_COLUMNS;
    float hueStart = frac(hue / HUE_COLUMNS);

    float xPos = hueStart + gray / HUE_COLUMNS;
    xPos = clamp(xPos, hueStart + halfPixelX, hueStart + hueColumnWidth - halfPixelX);
    //float yPos = (hue % HUES_PER_TEXTURE) / (HUES_PER_TEXTURE - 1);
	float yPos = ((float)(hue % HUES_PER_TEXTURE)) / (float)(HUES_PER_TEXTURE - 1);
    return tex2D(HueSampler0, float2(xPos, yPos)).rgb;
}

float get_light(float3 norm)
{
	float3 light = normalize(LIGHT_DIRECTION);
	float3 normal = normalize(norm);
	float base = (max(dot(normal, light), 0.0f) / 2.0f) + 0.5f;

	// At 45 degrees (the angle the flat tiles are lit at) it must come out
	// to (cos(45) / 2) + 0.5 or 0.85355339...
	return base + ((Brightlight * (base - 0.85355339f)) - (base - 0.85355339f));
}

float3 get_colored_light(float shader, float gray)
{
	float2 texcoord = float2(gray, (shader - 0.5) / 63);

	return tex2D(HueSampler1, texcoord).rgb;
}

PS_INPUT VertexShaderFunction(VS_INPUT IN)
{
	PS_INPUT OUT;

	OUT.Position = mul(mul(IN.Position, WorldMatrix), MatrixTransform);

	OUT.Position.x -= 0.5 / Viewport.x;
	OUT.Position.y += 0.5 / Viewport.y;

	OUT.TexCoord = IN.TexCoord;
	OUT.DrawPosition = IN.Position.xy;
	OUT.Normal = IN.Normal;
	OUT.Hue = IN.Hue;
    OUT.Surface = IN.Surface;
    OUT.PointLight = IN.PointLight;
#if WORLD_PAGES >= 2
    OUT.Page = IN.Page;
#endif

	return OUT;
}

float3 decode_oct(float2 xy)
{
    float3 n = float3(xy, 1.0 - abs(xy.x) - abs(xy.y));
    n.xy += (n.xy >= 0 ? -1.0 : 1.0) * saturate(-n.z);
    return normalize(n);
}

float3 surface_lighting(PS_INPUT input, float4 color, float wet, bool water, float2 waveNormal)
{
    if (input.Surface.x == 0) return color.rgb;
    bool terrain = abs(input.Surface.x) < 1.5;
    float3 base = normalize(input.Normal);
    float3 n = base;
    float roughness = input.Surface.y;
    float ao = 1;
    if (input.Surface.x < 0)
    {
#if WORLD_PAGES >= 2
        float4 maps = sample_surface(input.TexCoord.xy, input.Page);
#else
        float4 maps = tex2Dlod(SurfaceSampler, float4(input.TexCoord.xy, 0, 0));
#endif
        float2 xy = maps.rg * 2 - 1;
        float detail = input.Surface.z * (1 - .55 * saturate(frac(input.TexCoord.z) * 2)) * (1 - SurfacePreviewSkip.x);
        if (terrain)
        {
            // Project the map's east axis onto the actual sloped ground.
            float3 tangent = normalize(float3(1,0,0) - base * base.x + float3(0,.0001,0));
            float3 bitangent = cross(base, tangent);
            n = normalize(base + (tangent * xy.x + bitangent * xy.y) * detail);
        }
        else
            n = normalize(lerp(base, decode_oct(xy), saturate(detail)));
        roughness = lerp(maps.b, .75, SurfacePreviewSkip.z);
        ao = lerp(maps.a, 1, SurfacePreviewSkip.y);
    }
    if (water)
        n = normalize(n + float3(waveNormal * (1 - SurfacePreviewSkip.x), 0));

    float3 strength = 1 + SurfaceStrengthAdjustment;
    ao = saturate(1 - (1 - ao) * strength.y);
    roughness = clamp(roughness * strength.z * (1 - .55 * wet), .12, 1);
    float gloss = (1 - roughness) * (1 - roughness);
    float exponent = lerp(5, 58, gloss);
    float3 view = float3(.408248, .408248, .816497);
    float ndl = saturate(dot(n, SurfaceSun.xyz));
    float sunSpec = pow(saturate(dot(n, normalize(SurfaceSun.xyz + view))), exponent);
    // Scalar AO describes a cavity, not its orientation. Use incidence to
    // approximate visibility: direct light reaches recesses better head on.
    float sunVisibility = lerp(1, ao, .64 * (1 - ndl));
    float light = lerp(1, ao, .58) + SurfaceSun.w * .32 * (ndl * sunVisibility - .5);
    // Painted static sprites with an explicit roughness map can carry a
    // polished blade alongside matte wood without brightening the whole sprite.
    float specular = SurfaceSun.w * gloss * sunSpec * ndl * sunVisibility *
        (water ? .40 : input.Surface.x < -1.5 ? .32 : .14);
    if ((water || input.Surface.x < -1.5) && SurfaceHorizonReflection.w > 0)
    {
        float3 sky = SurfaceHorizonReflection.xyz;
        float incidence = saturate(dot(n, sky));
        float skySpec = pow(saturate(dot(n, normalize(sky + view))), lerp(5, 21, gloss));
        specular += SurfaceHorizonReflection.w * gloss * skySpec * incidence * .30;
    }
    float3 orbitLight = 0;
    if (input.PointLight.w != 0)
    {
        // Skara's moving lamp has a wider, warm pool. Existing map lights use positive strength.
        bool orbit = input.PointLight.w < 0;
        float2 projected = input.PointLight.xy - input.DrawPosition;
        float height = input.PointLight.z - input.Surface.w;
        float along = projected.y + height;
        float3 delta = float3((along + projected.x) * .5, (along - projected.x) * .5, height);
        float3 localDir = normalize(delta + float3(0,0,.0001));
        float radius = orbit ? 300.0 : 110.0;
        float falloff = saturate(1 - dot(delta, delta) / (radius * radius));
        float local = falloff * falloff * abs(input.PointLight.w);
        float localDiffuse = saturate(dot(n, localDir));
        float localSpec = pow(saturate(dot(n, normalize(localDir + view + float3(0,0,.0001)))), exponent);
        float localVisibility = lerp(1, ao, .64 * (1 - localDiffuse));
        float diffuseAmount = local * localDiffuse * localVisibility;
        float specularAmount = diffuseAmount * localSpec * gloss * (water ? .62 : .4);
        if (orbit)
            orbitLight = (color.rgb * (diffuseAmount * .32) + specularAmount * color.a * strength.x) * float3(1, .6, .25);
        else
        {
            light += diffuseAmount * .32;
            specular += specularAmount;
        }
    }
    return color.rgb * light + specular * color.a * strength.x + orbitLight;
}

float3 surface_lighting(PS_INPUT input, float4 color, float wet)
{
    return surface_lighting(input, color, wet, false, float2(0,0));
}

float4 sample_sprite(PS_INPUT IN, bool paged)
{
#if WORLD_PAGES >= 2
    if (paged)
    {
        float4 color = sample_color(IN.TexCoord.xy, IN.Page);
        if (IN.TexCoord.z >= 1)
        {
            float dy = IN.Page < .5 ? PageTexelHeight.x : IN.Page < 1.5 ? PageTexelHeight.y :
                IN.Page < 2.5 ? PageTexelHeight.z : PageTexelHeight.w;
            float2 uv = IN.TexCoord.xy + float2(0, floor(IN.TexCoord.z) * dy);
            color = lerp(color, sample_color(uv, IN.Page), saturate(frac(IN.TexCoord.z) * 2));
        }
        return color;
    }
#endif
    float4 color = tex2D(DrawSampler, IN.TexCoord.xy);
    if (IN.TexCoord.z >= 1)
    {
        float offset = floor(IN.TexCoord.z);
        float2 farUV = IN.TexCoord.xy + float2(0, offset * TexelSize.y);
        color = lerp(color, tex2Dlod(DrawSampler, float4(farUV, 0, 0)), saturate(frac(IN.TexCoord.z) * 2));
    }
    return color;
}

float4 PixelShader_Hue(PS_INPUT IN, uniform bool paged) : COLOR0
{
#if WORLD_PAGES >= 2
    if (!paged) IN.Page = 0;
#endif
    float4 color = sample_sprite(IN, paged);
	int mode = int(IN.Hue.y);
    if (mode == 19)
    {
        // Stencil stores the union of opaque silhouettes. Filtered edge texels
        // below the cutout threshold must not consume another caster's coverage.
        clip(color.a - .5f);
        return float4(0, 0, 0, IN.Hue.z);
    }

    // World draw positions precede camera transforms, including peek, shake and zoom.
    bool slopeMaterial = mode >= 52 && mode <= 54;
    int material = slopeMaterial ? mode - 40 : mode;
    if (material >= 12 && material <= 14)
    {
        if (color.a == 0) discard;
        float2 p = IN.DrawPosition + MaterialFrame.xy;
        float t = MaterialFrame.z;
        float strength = IN.Hue.x;
        float surfaceWet = 0;
        float2 waveNormal = float2(0,0);
        if (material == 13)
        {
            if (IN.Surface.x == 0)
            {
                float wave = sin(p.x*.083 + p.y*.14 + t*1.9 + .8*sin(p.y*.057-t));
                color.rgb += strength*(.035+.15*pow(saturate(wave),9))*float3(.35,.69,.90) * color.a;
            }
            else
            {
                // Differentiate two traveling waves to tilt the normal. Map
                // coordinates keep the phase continuous across water sprites.
                float2 map = float2(p.x + p.y, p.y - p.x) * .5;
                const float2 along = float2(.90,.44);
                const float2 across = float2(-.36,.93);
                waveNormal = strength * (
                    .28 * along * cos(dot(map, along) * .18 - 2.1*t) +
                    .19 * across * cos(dot(map, across) * .28 + 1.3*t));
            }
        }
        if (material == 14)
        {
            float warmth = 0;
            if (strength >= 64)
            {
                float packed = strength-64;
                float cell = floor(packed/32);
                strength = (packed-cell*32)/15;
                float2 lamp = float2(cell-512*floor(cell/512),floor(cell/512));
                float2 delta = (frac((p-lamp- float2(-8,18))/512+.5)-.5)*512/float2(44,57);
                warmth = exp2(-2*dot(delta,delta));
            }
            float wet = saturate(MaterialFrame.w*strength);
            surfaceWet = wet;
            float grain = dot(color.rgb,float3(.30,.59,.11));
            // Solid paving stays still. Warm reflections follow the light source.
            float sheen = smoothstep(.22,.65,grain);
            color.rgb = color.rgb*(1-.18*wet)
                + wet*grain*(float3(.08,.10,.13)+warmth*float3(.38,.19,.05))*sheen;
        }
        if (slopeMaterial && IN.Surface.x == 0) color.rgb *= get_light(IN.Normal);
        color.rgb = surface_lighting(IN, color, surfaceWet, material == 13, waveNormal);
        return color*IN.Hue.z;
    }

    if (!paged && (mode == 17 || mode == 18))
    {
        // Shade the opaque side of the actual rift silhouette. A neighbour outside the
        // current frame is transparent regardless of adjacent sprites in the atlas.
        if (color.a == 0) discard;
        float width = floor(IN.Normal.z / 4096);
        float2 size = float2(width, IN.Normal.z - width * 4096);
        float2 pixel = IN.DrawPosition - IN.Normal.xy;
        float2 uv = IN.TexCoord.xy;
        float inner = min(min(tex2Dlod(DrawSampler,float4(uv + float2(TexelSize.x,0),0,0)).a,
                              tex2Dlod(DrawSampler,float4(uv - float2(TexelSize.x,0),0,0)).a),
                          min(tex2Dlod(DrawSampler,float4(uv + float2(0,TexelSize.y),0,0)).a,
                              tex2Dlod(DrawSampler,float4(uv - float2(0,TexelSize.y),0,0)).a));
        if (any(pixel < 1) || any(pixel >= size - 1)) inner = 0;
        if (mode == 17 || (color.r == color.g && color.r == color.b)) color.rgb = get_rgb(color.r, IN.Hue.x);
        float pulse = .68 + .22*sin(MaterialFrame.z*2.1 + pixel.y*.067);
        color.rgb = lerp(color.rgb, float3(.43,.47,.96)*pulse, 1-saturate(inner));
        return color*IN.Hue.z;
    }

    if (!paged && mode == OUTLINE)
    {
        if (color.a > 0.0f) discard;

        // Use a fixed thickness
        const int thickness = 1;

        for (int x = -thickness; x <= thickness; x++)
        {
            for (int y = -thickness; y <= thickness; y++)
            {
                float2 offset = float2(x, y) * TexelSize;

                // 2. Use tex2Dlod to avoid the "Gradient Instruction" warning
                // float4(UV, 0, MipLevel)
                float4 sample = tex2Dlod(DrawSampler, float4(IN.TexCoord + offset, 0, 0));

                if (sample.a > 0.0f)
                {
                    return float4(IN.Normal.rgb, IN.Hue.z);
                }
            }
        }
        discard;
    }

	if (color.a == 0.0f)
		discard;
	float alpha = IN.Hue.z;

	if (mode == NONE)
	{
        color.rgb = surface_lighting(IN, color, 0);
		return color * alpha;
	}

	float hue = IN.Hue.x;

	if (mode >= GUMP)
	{
		mode -= GUMP;

		if (color.r < 0.02f)
		{
			hue = 0;
		}
	}

	if (mode == HUED || (mode == PARTIAL_HUED && color.r == color.g && color.r == color.b))
	{
        // Palette lookup uses unassociated pigment. Preserve coverage on
        // filtered HD edges when returning to premultiplied blending.
		color.rgb = get_rgb(saturate(color.r / color.a), hue) * color.a;
	}
	else if (mode == HUE_TEXT_NO_BLACK)
	{
		if (color.r > 0.04f || color.g > 0.04f || color.b > 0.04f)
		{
			color.rgb *= get_rgb(1.0f, hue);
		}
	}
	else if (mode == HUE_TEXT)
	{
		// 31 is max red, so this is just selecting the color of the darkest pixel in the hue
		//color.rgb = get_rgb(1.0f, hue);
		color.rgb = color.rgb * IN.Normal;
	}
	else if (mode == LAND)
	{
		if (IN.Surface.x == 0) color.rgb *= get_light(IN.Normal);
	}
	else if (mode == LAND_COLOR)
	{
		color.rgb = get_rgb(color.r, hue) * (IN.Surface.x == 0 ? get_light(IN.Normal) : color.a);
	}
	else if (mode == SPECTRAL)
	{
		alpha = 1.0f - (color.r * 1.5f);
		color.r = 0;
		color.g = 0;
		color.b = 0;
	}
	else if (mode == SHADOW)
	{
		alpha = 0.4f;
		color.r = 0;
		color.g = 0;
		color.b = 0;
	}
	else if (mode == LIGHTS)
	{
		color.rgb = get_colored_light(IN.Hue.x - 1, color.r);
	}
	else if (mode == EFFECT_HUED)
	{
		color.rgb = get_rgb(color.g, hue);
	}

    if (mode == HUED || mode == PARTIAL_HUED || mode == LAND || mode == LAND_COLOR || mode == EFFECT_HUED)
        color.rgb = surface_lighting(IN, color, 0);
	return color * alpha;
}

technique HueTechnique
{
	pass p0
	{
		VertexShader = compile vs_3_0 VertexShaderFunction();
		PixelShader = compile ps_3_0 PixelShader_Hue(false);
#if WORLD_PAGES >= 2
	}
	pass orderedPages
	{
		VertexShader = compile vs_3_0 VertexShaderFunction();
		PixelShader = compile ps_3_0 PixelShader_Hue(true);
#endif
	}
}
