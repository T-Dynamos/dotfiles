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

void main() {
    vec2 uv = v_uv;
    float aspect = u_res.x / max(u_res.y, 1.0);
    vec2 p = vec2((uv.x - 0.5) * aspect * 0.14, uv.y * 2.0 - 1.0);
    float t = mod(u_time, 628.3185);

    float bass = pow(clamp(u_bass, 0.0, 1.0), 0.75);
    float mid = pow(clamp(u_mid, 0.0, 1.0), 0.8);
    float high = pow(clamp(u_high, 0.0, 1.0), 0.8);
    float inten = clamp(pow(max(u_energy, 0.0001), 0.52) * 1.2 + bass * 0.35, 0.0, 1.0);

    /* Strict edge containment so glow never spills into a sharp border line */
    float v_env = smoothstep(0.0, 0.16, uv.y) * smoothstep(1.0, 0.84, uv.y);
    float h_env = smoothstep(0.0, 0.02, uv.x) * smoothstep(1.0, 0.98, uv.x);
    float mask = v_env * h_env;

    /* Domain-warped organic plasma / aurora FBM */
    vec2 q = vec2(
        fbm(vec2(p.x * 1.4 + t * 0.55, p.y * 0.9 - t * 0.30)),
        fbm(vec2(p.x * 1.7 - t * 0.45 + 4.2, p.y * 1.1 + t * 0.35))
    );
    float n = fbm(vec2(p.x * 1.9 + q.x * (1.6 + bass * 2.0) + t * 0.35,
                       p.y * 1.2 + q.y * (1.4 + mid * 1.8)));

    /* Dual counter-flowing ribbons warped by noise */
    float w1 = 0.50 + (0.18 + 0.14 * bass) * sin(p.x * 2.0 + t * 1.25 + q.x * 2.8);
    float w2 = 0.50 + (0.16 + 0.14 * mid)  * cos(p.x * 2.8 - t * 1.05 + q.y * 3.0);
    float r1 = exp(-pow(uv.y - w1, 2.0) * (10.0 - 5.0 * bass));
    float r2 = exp(-pow(uv.y - w2, 2.0) * (12.0 - 5.0 * mid));

    float plasma = clamp((r1 + r2 * 0.90) * (0.75 + 1.15 * n) + 0.35 * n * inten, 0.0, 1.5);
    float core = smoothstep(0.50, 1.15, plasma);

    /* Cinematic color grading: Material You gradient + hot anamorphic core */
    vec3 col_mix = mix(u_col1, u_col2, clamp(q.x * 0.9 + 0.3 * sin(p.x - t * 0.5), 0.0, 1.0));
    vec3 hot_col = mix(col_mix, vec3(0.96, 0.98, 1.0), core * (0.45 + 0.45 * bass));

    /* Cinematic film grain / static noise reactive to highs */
    float grain = (hash(gl_FragCoord.xy + vec2(t * 37.0, t * 19.0)) - 0.5) * (0.07 + 0.10 * high);

    float glow = plasma * mask * (0.55 + 0.95 * inten);
    vec3 out_col = mix(u_bg, hot_col, clamp(glow, 0.0, 0.96));
    out_col += grain * (0.30 + 0.70 * mask * inten);

    gl_FragColor = vec4(clamp(out_col, 0.0, 1.0), 1.0);
}
