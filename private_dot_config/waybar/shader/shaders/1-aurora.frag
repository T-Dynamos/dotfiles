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

    float bass = pow(clamp(u_bass, 0.0, 1.0), 0.75);
    float mid = pow(clamp(u_mid, 0.0, 1.0), 0.8);
    float high = pow(clamp(u_high, 0.0, 1.0), 0.8);
    float inten = clamp(pow(max(u_energy, 0.0001), 0.50) * 1.25 + bass * 0.4, 0.0, 1.0);

    /* Fast, expressive dual-wave aurora motion */
    float flow = t * (2.1 + 1.8 * inten);
    float wave1 = 0.50
                + (0.24 + 0.22 * bass) * sin(p.x * 2.4 + flow + bass * 3.5)
                + (0.12 + 0.14 * mid)  * cos(p.x * 5.3 - flow * 1.35 + mid * 3.0);

    float wave2 = 0.50
                + (0.20 + 0.22 * mid)  * cos(p.x * 3.1 - flow * 1.15 + bass * 2.6)
                + (0.10 + 0.12 * high) * sin(p.x * 7.2 + flow * 1.7 + high * 3.2);

    float d1 = abs(uv.y - wave1);
    float d2 = abs(uv.y - wave2);
    float r1 = exp(-d1 * (5.2 - 3.0 * bass));
    float r2 = exp(-d2 * (6.2 - 3.2 * mid));
    float ribbon = clamp(r1 + r2 * 0.85, 0.0, 1.3);

    /* Vertical aurora curtains & horizontal shimmer */
    float curtain = 0.65 + 0.35 * sin(p.x * 11.0 - flow * 2.2 + wave1 * 5.0 + high * 4.0);
    float shimmer = ribbon * curtain;

    /* Strong audio-reactive refraction of the top wallpaper strip */
    vec2 refract_uv = uv + vec2(
        (wave1 - 0.5) * 0.015 * (0.3 + bass),
        ((uv.y - wave1) * r1 + (uv.y - wave2) * r2 * 0.7) * (0.18 + 0.32 * inten)
    );
    vec3 base = sample_bg(refract_uv);

    vec3 aurora_col = mix(u_col1, u_col2, 0.5 + 0.5 * sin(p.x * 3.0 - flow * 0.9 + r2 * 2.5));
    vec3 out_col = base + aurora_col * shimmer * (0.60 + 0.95 * inten);
    float alpha = clamp(0.42 + inten * (0.26 + 0.32 * clamp(shimmer, 0.0, 1.0)), 0.0, 0.96);

    gl_FragColor = vec4(out_col * alpha, alpha);
}
