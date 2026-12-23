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

vec3 rich_color(vec3 c, float sat, float gamma) {
    float l = dot(c, vec3(0.299, 0.587, 0.114));
    vec3 s = clamp(mix(vec3(l), c, sat), 0.0, 1.0);
    return pow(s, vec3(gamma));
}

void main() {
    vec2 uv = v_uv;
    float aspect = u_res.x / max(u_res.y, 1.0);
    vec2 p = vec2((uv.x - 0.5) * aspect * 0.14, uv.y * 2.0 - 1.0);
    float t = mod(u_time, 628.3185);

    float bass = pow(clamp(u_bass, 0.0, 1.0), 0.75);
    float mid = pow(clamp(u_mid, 0.0, 1.0), 0.8);
    float high = pow(clamp(u_high, 0.0, 1.0), 0.8);
    float inten = clamp(pow(max(u_energy, 0.0001), 0.55) * 1.1 + bass * 0.35, 0.0, 1.0);

    /* Smooth vertical & horizontal containment (zero edge spill) */
    float v_env = smoothstep(0.06, 0.42, uv.y) * smoothstep(0.94, 0.58, uv.y);
    float h_env = smoothstep(0.01, 0.04, uv.x) * smoothstep(0.99, 0.96, uv.x);

    /* 1. Center-out Bass Pulse */
    float dx = abs(uv.x - 0.5) * 2.0;
    float reach = 0.16 + 0.72 * clamp(bass * 0.80 + inten * 0.35, 0.0, 1.0);
    float bass_pulse = exp(-pow(dx / reach, 2.0) * 1.8) * v_env * h_env;

    /* 2. Flowing Mid/High Wave Ribbon */
    float wave_y = 0.50
                 + (0.14 + 0.16 * mid)  * sin(p.x * 2.6 + t * 1.35 + mid * 2.0)
                 + (0.06 + 0.10 * high) * cos(p.x * 5.8 - t * 1.9 + high * 2.5);
    float wave_ribbon = exp(-pow(uv.y - wave_y, 2.0) * (20.0 - 7.0 * mid))
                      * v_env * h_env * (0.25 + 0.85 * clamp(mid * 0.7 + high * 0.5, 0.0, 1.0));

    /* Deep, rich jewel-toned Material You colors (no pastel whitewash) */
    vec3 c1 = rich_color(u_col1, 2.2, 1.85);
    vec3 c2 = rich_color(u_col2, 2.2, 1.55);

    vec3 out_col = u_bg;
    out_col = mix(out_col, c1, clamp(bass_pulse * (0.35 + 0.75 * inten), 0.0, 0.92));
    out_col += c2 * wave_ribbon * (0.45 + 0.65 * inten);

    gl_FragColor = vec4(clamp(out_col, 0.0, 1.0), 1.0);
}
