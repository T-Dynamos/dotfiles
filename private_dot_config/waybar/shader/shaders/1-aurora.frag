#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#else
precision mediump float;
#endif

varying vec2 v_uv;
uniform float u_time;
uniform vec2 u_res;
uniform float u_bass;
uniform float u_mid;
uniform float u_high;
uniform float u_energy;
uniform vec3 u_col1;
uniform vec3 u_col2;
uniform vec3 u_bg;

float hash(vec2 p) {
    p = fract(p * vec2(123.34, 456.21));
    p += dot(p, p + 45.32);
    return fract(p.x * p.y);
}

float noise(vec2 p) {
    vec2 i = floor(p);
    vec2 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float a = hash(i);
    float b = hash(i + vec2(1.0, 0.0));
    float c = hash(i + vec2(0.0, 1.0));
    float d = hash(i + vec2(1.0, 1.0));
    return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

float fbm(vec2 p) {
    float v = 0.0;
    v += 0.60 * noise(p);
    p = p * 2.07 + vec2(13.1, 7.7);
    v += 0.40 * noise(p);
    return v;
}

vec3 boost_sat(vec3 c, float amount) {
    float l = dot(c, vec3(0.299, 0.587, 0.114));
    return clamp(mix(vec3(l), c, amount), 0.0, 1.0);
}

void main() {
    vec2 uv = v_uv;
    float aspect = u_res.x / max(u_res.y, 1.0);
    vec2 p = vec2((uv.x - 0.5) * aspect * 0.14, uv.y * 2.0 - 1.0);
    float t = mod(u_time, 628.3185);

    float bass = pow(clamp(u_bass, 0.0, 1.0), 0.75);
    float mid = pow(clamp(u_mid, 0.0, 1.0), 0.8);
    float high = pow(clamp(u_high, 0.0, 1.0), 0.8);
    float inten = clamp(pow(max(u_energy, 0.0001), 0.55) * 1.1 + bass * 0.3, 0.0, 1.0);

    /* Strict vertical & horizontal containment: keeps glow inside bar, zero edge spill */
    float v_env = smoothstep(0.10, 0.42, uv.y) * smoothstep(0.90, 0.58, uv.y);
    float h_env = smoothstep(0.01, 0.05, uv.x) * smoothstep(0.99, 0.95, uv.x);
    float mask = v_env * h_env;

    /* Domain-warped organic plasma / aurora FBM with extra squish */
    vec2 q = vec2(
        fbm(vec2(p.x * 1.5 + t * 0.55, p.y * 1.1 - t * 0.30)),
        fbm(vec2(p.x * 1.9 - t * 0.45 + 4.2, p.y * 1.3 + t * 0.35))
    );
    float n = fbm(vec2(p.x * 2.1 + q.x * (2.2 + bass * 2.5) + t * 0.35,
                       p.y * 1.4 + q.y * (1.9 + mid * 2.2)));

    /* Squishy dual counter-flowing ribbons warped by noise */
    float squish1 = 0.08 * sin(p.x * 3.8 + t * 1.4 + q.y * 3.2);
    float squish2 = 0.08 * cos(p.x * 4.5 - t * 1.2 + q.x * 3.5);
    float w1 = 0.50 + (0.16 + 0.12 * bass) * sin(p.x * 2.2 + t * 1.25 + q.x * 3.4) + squish1;
    float w2 = 0.50 + (0.15 + 0.12 * mid)  * cos(p.x * 3.0 - t * 1.05 + q.y * 3.6) + squish2;
    float r1 = exp(-pow(uv.y - w1, 2.0) * (16.0 - 6.0 * bass));
    float r2 = exp(-pow(uv.y - w2, 2.0) * (18.0 - 6.0 * mid));

    float plasma = clamp((r1 + r2 * 0.90) * (0.50 + 0.95 * n), 0.0, 1.0);

    /* Rich saturated Material You colors (no whitewash) */
    vec3 c1 = boost_sat(u_col1, 1.85);
    vec3 c2 = boost_sat(u_col2, 1.85);
    vec3 col_mix = mix(c1, c2, clamp(q.x * 0.95 + 0.35 * sin(p.x * 1.6 - t * 0.5), 0.0, 1.0));
    vec3 aurora_col = col_mix * (0.75 + 0.45 * plasma);

    /* Subtle cinematic film grain */
    float grain = (hash(gl_FragCoord.xy + vec2(t * 37.0, t * 19.0)) - 0.5) * (0.025 + 0.035 * high);

    float glow = plasma * mask * (0.35 + 0.70 * inten);
    vec3 out_col = mix(u_bg, aurora_col, clamp(glow, 0.0, 0.92));
    out_col += grain * (0.20 + 0.80 * mask * inten);

    gl_FragColor = vec4(clamp(out_col, 0.0, 1.0), 1.0);
}
