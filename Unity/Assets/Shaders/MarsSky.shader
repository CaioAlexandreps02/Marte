// Gradient sky in the D12 palette: caramel zenith, dusty horizon (same colour as the fog), bluish sun halo.
// Mars look (scenery reference design/prototipos/hud-barra/hud_B.jpg, Marte → Visual → Apply Mars Look): three-stop
// caramel gradient (horizon glow → _MidColor → zenith), small whitish hazy sun with a warm forward-scatter glow by day
// and the BLUE halo only near sunset (low sun, D12), thin high cirrus (slow animated noise) that fade at night.
// Night (SunCycle, D34): procedural stars, the two moons and the Earth. SunCycle sets every direction from the
// simulation clock: _SunDir, _PhobosDir (irregular dark disc with phases, crosses west → east in a few minutes),
// _DeimosDir (bright star-like point, slow east → west), _EarthDir (bluish "evening star" near the Sun), _Night (0..1).
Shader "Marte/Sky Gradient"
{
    Properties
    {
        _TopColor ("Zenith", Color) = (0.706, 0.533, 0.357, 1)
        _HorizonColor ("Horizon", Color) = (0.890, 0.769, 0.604, 1)
        _GroundColor ("Below horizon", Color) = (0.890, 0.769, 0.604, 1)
        _Exponent ("Horizon falloff", Range(0.2, 4)) = 0.8
        _SunColor ("Sun", Color) = (1, 0.97, 0.9, 1)
        _SunHaloColor ("Sun halo", Color) = (0.663, 0.776, 0.902, 1)
        _SunSize ("Sun size", Range(0.0005, 0.02)) = 0.0025
        _HaloSize ("Halo size", Range(1, 64)) = 10
        _SunDir ("Sun direction", Vector) = (0.5, 0.75, -0.3, 0)
        _MidColor ("Mid sky (between horizon and zenith)", Color) = (0.83, 0.55, 0.44, 1)
        _MidHeight ("Mid sky height (0..1 of the elevation)", Range(0.02, 0.8)) = 0.2
        _SunGlowColor ("Hazy sun glow (day)", Color) = (1.0, 0.86, 0.72, 1)
        _SunGlowSize ("Hazy sun glow tightness", Range(1, 256)) = 24
        _SunGlowStrength ("Hazy sun glow strength", Range(0, 2)) = 0.7
        _SunsetSharpness ("Blue halo: sun height where it fades", Range(1, 20)) = 5
        _CloudColor ("Clouds", Color) = (0.99, 0.80, 0.66, 1)
        _CloudOpacity ("Clouds opacity", Range(0, 1)) = 0.35
        _CloudCover ("Clouds threshold (higher = fewer)", Range(0, 1)) = 0.52
        _CloudSoftness ("Clouds softness", Range(0.01, 0.6)) = 0.26
        _CloudScale ("Clouds scale", Float) = 1.4
        _CloudStretch ("Clouds stretch (along the wind)", Float) = 8
        _CloudAngle ("Wind direction (degrees)", Range(0, 360)) = 25
        _CloudSpeed ("Clouds drift speed", Float) = 0.004
        _Night ("Night (0 day, 1 night)", Range(0, 1)) = 0
        _StarDensity ("Star density", Range(0.9, 0.999)) = 0.982
        _PhobosDir ("Phobos direction", Vector) = (0, -1, 0, 0)
        _PhobosSize ("Phobos angular radius (rad)", Float) = 0.0035   // ~2x real, reads better on screen
        _PhobosColor ("Phobos", Color) = (0.42, 0.38, 0.35, 1)
        _DeimosDir ("Deimos direction", Vector) = (0, -1, 0, 0)
        _EarthDir ("Earth direction", Vector) = (0, -1, 0, 0)
    }
    SubShader
    {
        Tags { "Queue" = "Background" "RenderType" = "Background" "PreviewType" = "Skybox" }
        Cull Off ZWrite Off

        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"

            fixed4 _TopColor, _HorizonColor, _GroundColor, _SunColor, _SunHaloColor, _PhobosColor, _MidColor, _SunGlowColor, _CloudColor;
            half _Exponent, _SunSize, _HaloSize, _Night, _StarDensity, _MidHeight, _SunGlowSize, _SunGlowStrength, _SunsetSharpness;
            half _CloudOpacity, _CloudCover, _CloudSoftness, _CloudScale, _CloudStretch, _CloudAngle, _CloudSpeed;
            float _PhobosSize;
            float4 _SunDir, _PhobosDir, _DeimosDir, _EarthDir;

            struct v2f { float4 pos : SV_POSITION; float3 dir : TEXCOORD0; };

            v2f vert (appdata_base v)
            {
                v2f o;
                o.pos = UnityObjectToClipPos(v.vertex);
                o.dir = v.vertex.xyz;
                return o;
            }

            float hash(float3 p)
            {
                p = frac(p * 0.3183099 + 0.1);
                p *= 17.0;
                return frac(p.x * p.y * p.z * (p.x + p.y + p.z));
            }

            float vnoise(float2 x)
            {
                float2 i = floor(x), f = frac(x), u = f * f * (3 - 2 * f);
                float a = hash(float3(i, 0)), b = hash(float3(i + float2(1, 0), 0));
                float c = hash(float3(i + float2(0, 1), 0)), e = hash(float3(i + 1, 0));
                return lerp(lerp(a, b, u.x), lerp(c, e, u.x), u.y);
            }
            float fbm(float2 x)
            {
                float v = 0, amp = 0.5;
                for (int k = 0; k < 5; k++) { v += amp * vnoise(x); x = x * 2.03 + 17.1; amp *= 0.5; }
                return v / 0.97;
            }

            // Point light in the sky (Deimos, Earth): a soft dot of angular radius r.
            float point_body(float3 d, float3 b, float r)
            {
                return smoothstep(cos(r * 2.5), cos(r), dot(d, normalize(b)));
            }

            fixed4 frag (v2f i) : SV_Target
            {
                float3 d = normalize(i.dir);
                float above = step(0, d.y);
                // Three stops above the horizon: horizon glow → mid → zenith. At night the mid stop follows the others
                // (SunCycle only darkens _TopColor/_HorizonColor).
                float3 mid = lerp(_MidColor.rgb, lerp(_HorizonColor.rgb, _TopColor.rgb, 0.5), _Night);
                float e = pow(saturate(d.y), _Exponent);
                float m = pow(_MidHeight, _Exponent);
                float3 col = d.y >= 0
                    ? (e < m ? lerp(_HorizonColor.rgb, mid, e / m) : lerp(mid, _TopColor.rgb, (e - m) / (1 - m)))
                    : lerp(_HorizonColor.rgb, _GroundColor.rgb, saturate(-d.y * 8));

                // Thin high clouds: noise on a high plane, stretched along the wind, drifting slowly.
                if (d.y > 0.01 && _CloudOpacity > 0)
                {
                    float2 uv = d.xz / (d.y + 0.08) * _CloudScale;
                    float ca = radians(_CloudAngle);
                    uv = float2(uv.x * cos(ca) - uv.y * sin(ca), uv.x * sin(ca) + uv.y * cos(ca));
                    uv.x /= _CloudStretch;
                    uv += _Time.y * _CloudSpeed * float2(1, 0.15);
                    float cl = smoothstep(_CloudCover, _CloudCover + _CloudSoftness, fbm(uv * 3.0));
                    cl *= smoothstep(0.03, 0.25, d.y) * _CloudOpacity;
                    float3 cloud = lerp(_CloudColor.rgb, col * 0.55, _Night);
                    col = lerp(col, cloud, cl);
                }

                // Stars: one per random cell of a 3D grid around the view direction; dust hides them near the horizon.
                float3 p = d * 260.0;
                float3 c = floor(p);
                float h = hash(c);
                float3 f = frac(p) - 0.5 - (float3(hash(c + 11.0), hash(c + 23.0), hash(c + 37.0)) - 0.5) * 0.6;
                float star = step(_StarDensity, h) * smoothstep(0.24, 0.0, length(f)) * (0.35 + 0.65 * hash(c + 5.0));
                col += star * _Night * saturate(d.y * 4.0) * float3(0.95, 0.93, 0.88);

                // Earth (bluish) and Deimos (white): bright points, only against a dark sky.
                float pointsK = _Night * above;
                col += point_body(d, _EarthDir.xyz, 0.0016) * pointsK * float3(0.55, 0.75, 1.3);
                col += point_body(d, _DeimosDir.xyz, 0.0013) * pointsK * float3(1.1, 1.05, 1.0);

                // Sun: warm hazy glow by day (dust scattering forward), blue halo only when the Sun is low (D12),
                // small whitish disc. SunCycle scales _SunColor/_SunHaloColor to 0 at night.
                float3 sunDir = normalize(_SunDir.xyz);
                float s = saturate(dot(d, sunDir));
                float dayK = (1 - _Night) * saturate(sunDir.y * 6 + 0.3);
                col += _SunGlowColor.rgb * (pow(s, _SunGlowSize) * _SunGlowStrength + pow(s, 900) * 0.6) * dayK * above;
                float blueK = 1 - saturate(sunDir.y * _SunsetSharpness);
                col = lerp(col, _SunHaloColor.rgb, pow(s, _HaloSize) * 0.6 * above * blueK);
                float disc = smoothstep(1 - _SunSize, 1 - _SunSize * 0.5, s);
                col += _SunColor.rgb * disc;

                // Phobos: small irregular ("potato") disc lit by the Sun — phases come out of the lighting. Drawn after
                // the Sun, so crossing it makes a dark partial eclipse. Faint by day except in front of the Sun.
                float3 b = normalize(_PhobosDir.xyz);
                if (dot(d, b) > cos(_PhobosSize * 1.6) && b.y > -0.05)
                {
                    float3 up = abs(b.y) < 0.99 ? float3(0, 1, 0) : float3(1, 0, 0);
                    float3 right = normalize(cross(up, b));
                    float3 upv = cross(b, right);
                    float2 q = float2(dot(d, right), dot(d, upv)) / _PhobosSize;
                    q.y *= 1.25;                                   // elongated
                    float a = atan2(q.y, q.x);
                    float rr = 1.0 + 0.09 * sin(3.0 * a + 1.3) + 0.05 * sin(5.0 * a + 0.4);
                    float lq = length(q);
                    float mask = smoothstep(rr, rr * 0.92, lq) * above;
                    float3 n = normalize(right * q.x + upv * q.y - b * sqrt(saturate(1.0 - lq * lq / (rr * rr))));
                    float lit = saturate(dot(n, sunDir));
                    float3 body = _PhobosColor.rgb * (0.04 + 1.2 * lit) * (0.85 + 0.15 * hash(floor(float3(q * 6.0, 1.0))));
                    float opacity = mask * max(max(_Night, disc), 0.3);
                    col = lerp(col, body, opacity);
                }
                return fixed4(col, 1);
            }
            ENDCG
        }
    }
    Fallback Off
}
