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

void main() {
    vec2 uv = v_uv;
    float aspect = u_res.x / max(u_res.y, 1.0);
    vec2 p = vec2((uv.x - 0.5) * aspect * 0.12, uv.y * 2.0 - 1.0);
    float t = mod(u_time, 628.3185);

    float bass = pow(clamp(u_bass, 0.0, 1.0), 0.8);
    float mid = pow(clamp(u_mid, 0.0, 1.0), 0.85);
    float high = pow(clamp(u_high, 0.0, 1.0), 0.85);
    float inten = clamp(pow(max(u_energy, 0.0001), 0.55) * 1.15 + bass * 0.35, 0.0, 1.0);

    /* Smooth, fluid aurora waves (u_time is pre-integrated phase) */
    float flow = t;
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

    float shimmer = 0.82 + 0.18 * sin(p.x * 2.5 - flow * 1.1 + wave1 * 2.0);
    float glow_amt = ribbon * shimmer;

    vec3 aurora_col = mix(u_col1, u_col2, 0.5 + 0.5 * sin(p.x * 1.8 - flow * 0.6 + r2 * 1.5));
    vec3 out_col = mix(u_bg, aurora_col, clamp(glow_amt * (0.28 + 0.55 * inten), 0.0, 0.85));

    gl_FragColor = vec4(out_col, 1.0);
}
