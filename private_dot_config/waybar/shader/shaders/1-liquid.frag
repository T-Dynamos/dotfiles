precision mediump float;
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
uniform sampler2D u_tex;
uniform float u_has_tex;

vec3 sample_bg(vec2 uv) {
    vec2 tuv = vec2(clamp(uv.x, 0.001, 0.999), clamp(1.0 - uv.y, 0.01, 0.99));
    return u_has_tex > 0.5 ? texture2D(u_tex, tuv).rgb : u_bg;
}

void main() {
    vec2 uv = v_uv;
    float aspect = u_res.x / max(u_res.y, 1.0);
    vec2 p = vec2((uv.x - 0.5) * aspect * 0.14, uv.y * 2.0 - 1.0);
    float t = u_time;
    float inten = clamp(pow(max(u_energy, 0.0001), 0.55) * 1.2 + u_bass * 0.35, 0.0, 1.0);

    float w1 = sin(p.x * 2.4 + t * 1.4 + u_bass * 2.4);
    float w2 = cos(p.x * 4.1 - t * 1.8 + w1 * (0.7 + u_mid * 1.4));
    vec2 disp = vec2(w1 * 0.006 * (0.35 + u_bass), w2 * 0.09 * (0.25 + u_mid));
    float chroma = 0.005 * (0.2 + u_high);

    vec3 base;
    base.r = sample_bg(uv + disp + vec2(chroma, 0.0)).r;
    base.g = sample_bg(uv + disp).g;
    base.b = sample_bg(uv + disp - vec2(chroma, 0.0)).b;

    float crest = smoothstep(0.30, 0.95, 0.5 + 0.5 * sin(p.y * 2.3 + w1 + w2 * 0.6));
    vec3 glow = mix(u_col1, u_col2, 0.5 + 0.5 * sin(p.x * 1.8 - t * 0.8));
    vec3 out_col = mix(base, glow, crest * (0.25 + 0.40 * inten));
    float alpha = clamp(0.45 + inten * (0.30 + 0.25 * crest), 0.0, 0.94);

    gl_FragColor = vec4(out_col * alpha, alpha);
}
