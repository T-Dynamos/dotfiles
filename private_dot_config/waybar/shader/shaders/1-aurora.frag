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
uniform sampler2D u_tex;
uniform float u_has_tex;

vec3 sample_bg(vec2 uv) {
    vec2 tuv = vec2(clamp(uv.x, 0.002, 0.998), clamp(1.0 - uv.y, 0.02, 0.98));
    return u_has_tex > 0.5 ? texture2D(u_tex, tuv).rgb : u_bg;
}

void main() {
    vec2 uv = v_uv;
    float aspect = u_res.x / max(u_res.y, 1.0);
    vec2 p = vec2((uv.x - 0.5) * aspect * 0.12, uv.y * 2.0 - 1.0);
    float t = mod(u_time, 628.3185);

    float bass = pow(clamp(u_bass, 0.0, 1.0), 0.8);
    float mid = pow(clamp(u_mid, 0.0, 1.0), 0.85);
    float high = pow(clamp(u_high, 0.0, 1.0), 0.85);
    float inten = clamp(pow(max(u_energy, 0.0001), 0.55) * 1.15 + bass * 0.35, 0.0, 1.0);

    /* Smooth, fluid aurora waves */
    float flow = t * (1.8 + 1.4 * inten);
    float wave1 = 0.50
                + (0.20 + 0.16 * bass) * sin(p.x * 1.6 + flow + bass * 2.2)
                + (0.10 + 0.08 * mid)  * cos(p.x * 2.9 - flow * 1.2 + mid * 1.8);

    float wave2 = 0.50
                + (0.18 + 0.16 * mid)  * cos(p.x * 2.1 - flow * 0.95 + bass * 1.6)
                + (0.08 + 0.08 * high) * sin(p.x * 3.7 + flow * 1.3 + high * 1.8);

    float d1 = abs(uv.y - wave1);
    float d2 = abs(uv.y - wave2);
    float r1 = exp(-(d1 * d1) * (10.0 - 4.5 * bass));
    float r2 = exp(-(d2 * d2) * (12.0 - 5.0 * mid));
    float ribbon = clamp(r1 + r2 * 0.85, 0.0, 1.2);

    /* Gentle, wide shimmer without vertical banding */
    float shimmer = 0.82 + 0.18 * sin(p.x * 2.5 - flow * 1.1 + wave1 * 2.0);
    float glow_amt = ribbon * shimmer;

    /* Subtle, smooth wallpaper refraction (no pixel stretching) */
    vec2 refract_uv = uv + vec2(
        (wave1 - 0.5) * 0.006 * (0.3 + bass),
        ((uv.y - wave1) * r1 + (uv.y - wave2) * r2 * 0.6) * (0.04 + 0.06 * inten)
    );
    vec3 base = sample_bg(refract_uv);

    vec3 aurora_col = mix(u_col1, u_col2, 0.5 + 0.5 * sin(p.x * 1.8 - flow * 0.6 + r2 * 1.5));
    vec3 out_col = base + aurora_col * glow_amt * (0.45 + 0.75 * inten);

    /* Soft feather at bottom edge for seamless blending */
    float edge_fade = smoothstep(0.0, 0.18, uv.y);
    float alpha = clamp((0.35 + inten * (0.28 + 0.30 * clamp(glow_amt, 0.0, 1.0))) * edge_fade, 0.0, 0.94);

    gl_FragColor = vec4(out_col * alpha, alpha);
}
