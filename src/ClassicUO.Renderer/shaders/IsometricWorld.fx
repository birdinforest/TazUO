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
sampler RiftRim : register(s5);
sampler WindMask : register(s4);

sampler DrawSampler : register(s0);
sampler HueSampler0 : register(s1);
sampler HueSampler1 : register(s2);

struct VS_INPUT
{
	float4 Position : POSITION0;
	float3 Normal	: NORMAL0;
	float3 TexCoord : TEXCOORD0;
	float3 Hue		: TEXCOORD1;
};

struct PS_INPUT
{
	float4 Position : POSITION0;
	float3 TexCoord : TEXCOORD0;
	float3 Normal	: TEXCOORD1;
	float3 Hue		: TEXCOORD2;
    float2 DrawPosition : TEXCOORD3;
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

	return OUT;
}

float4 PixelShader_Hue(PS_INPUT IN) : COLOR0
{
	float4 color = tex2D(DrawSampler, IN.TexCoord.xy);

	int mode = int(IN.Hue.y);

    // World draw positions precede camera transforms, including peek, shake and zoom.
    bool slopeMaterial = mode >= 52 && mode <= 54;
    int material = slopeMaterial ? mode - 40 : mode;
    if (material >= 12 && material <= 16)
    {
        if (color.a == 0) discard;
        float2 p = IN.DrawPosition + MaterialFrame.xy;
        float t = MaterialFrame.z;
        float strength = IN.Hue.x;
        float wave = sin(p.x*.083 + p.y*.14 + t*1.9 + .8*sin(p.y*.057-t));
        if (material == 15 || material == 16)
        {
            float width = floor(IN.Normal.z / 4096);
            float2 extent = float2(width, IN.Normal.z - width*4096);
            float2 local = (IN.DrawPosition-IN.Normal.xy)/extent;
            float weight = 1-smoothstep(.28,.80,local.y);
            if (material == 16) weight = tex2Dlod(WindMask,float4(saturate(local),0,0)).r;
            // A continuous blend inside each crown avoids snapping entire scanlines.
            float2 anchor = IN.Normal.xy + MaterialFrame.xy;
            float phase = t*1.55 + dot(anchor,float2(.009,.013));
            float bend = sin(phase + .55*sin(local.x*5 + local.y*3))*weight;
            float2 stepPx = sign(bend)*float2(1,-1);
            float2 pixel = floor(local*extent) + stepPx;
            if (all(pixel >= 0) && all(pixel < extent))
            {
                float4 leaf = tex2Dlod(DrawSampler,float4(IN.TexCoord.xy + stepPx*TexelSize,0,0));
                if (leaf.a > .99)
                    color.rgb = lerp(color.rgb,leaf.rgb,saturate(abs(bend)*strength*.48));
            }
        }
        if (material == 13)
            color.rgb += strength*(.035+.15*pow(saturate(wave),9))*float3(.35,.69,.90);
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
            float grain = dot(color.rgb,float3(.30,.59,.11));
            color.rgb = color.rgb*(1-.18*wet)+wet*grain*(float3(.28,.43,.62)+warmth*float3(1.65,.82,.19))*smoothstep(.55,.98,wave);
            float2 patch = p/float2(86,43);
            float2 pool = (frac(patch)-float2(.5,.5))*float2(2.5,4.8);
            float radius = length(pool);
            float ring = saturate(1-25*abs(radius-frac(t*.42+sin(dot(floor(patch),float2(12,19))))));
            color.rgb += wet*saturate(1-radius)*(.012+.055*ring)*float3(.42,.66,1);
        }
        if (slopeMaterial) color.rgb *= get_light(IN.Normal);
        return color*IN.Hue.z;
    }

    if (mode == 17 || mode == 18)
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
        if (IN.Hue.x >= 0)
        {
            if (mode == 17 || (color.r == color.g && color.r == color.b)) color.rgb = get_rgb(color.r, IN.Hue.x);
            float pulse = .68 + .22*sin(MaterialFrame.z*2.1 + pixel.y*.067);
            color.rgb = lerp(color.rgb, float3(.43,.47,.96)*pulse, 1-saturate(inner));
            return color*IN.Hue.z;
        }
        float2 centered = pixel/size - .5;
        float angle = frac(atan2(centered.y, centered.x)*.15915494 + .5);
        float3 rim = tex2Dlod(RiftRim,float4(angle,.5,0,0)).rgb;
        color.rgb = rim*(1-saturate(inner))*(.88+.12*sin(MaterialFrame.z*1.8+angle*18.85));
        return color*IN.Hue.z;
    }

    if (mode == OUTLINE)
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
		return color * alpha;
	}

	bool skaraRider = mode >= 60 && mode <= 62;
    if (skaraRider) mode -= 60;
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
		color.rgb = get_rgb(color.r, hue);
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
		color.rgb *= get_light(IN.Normal);
	}
	else if (mode == LAND_COLOR)
	{
		color.rgb = get_rgb(color.r, hue) * get_light(IN.Normal);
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

	if (skaraRider)
        color.rgb += sqrt(saturate(color.rgb))*.21*float3(.83,.91,1);
    return color * alpha;
}

technique HueTechnique
{
	pass p0
	{
		VertexShader = compile vs_3_0 VertexShaderFunction();
		PixelShader = compile ps_3_0 PixelShader_Hue();
	}
}
