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

    float wave_y = 0.5 + 0.28 * sin(p.x * 2.2 + t * 1.5 + u_bass * 2.0)
                       + 0.12 * cos(p.x * 5.1 - t * 2.1 + u_mid * 2.2);
    float dist = abs(uv.y - wave_y);
    float ribbon = exp(-dist * (6.0 - 3.0 * u_bass));
    vec2 ruv = uv + vec2(0.0, (uv.y - wave_y) * ribbon * 0.20 * (0.4 + u_mid));

    vec3 base = sample_bg(ruv);
    vec3 aurora = mix(u_col1, u_col2, 0.5 + 0.5 * sin(p.x * 2.5 - t + u_high * 2.0));
    vec3 out_col = base + aurora * ribbon * (0.50 + 0.85 * inten);
    float alpha = clamp(0.40 + inten * (0.25 + 0.35 * ribbon), 0.0, 0.95);

    gl_FragColor = vec4(out_col * alpha, alpha);
}
