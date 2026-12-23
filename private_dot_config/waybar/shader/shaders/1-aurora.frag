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

vec3 boost_sat(vec3 c, float amount) {
    float l = dot(c, vec3(0.299, 0.587, 0.114));
    return clamp(mix(vec3(l), c, amount), 0.0, 1.0);
}

void main() {
    vec2 uv = v_uv;
    float t = mod(u_time, 628.3185);

    float bass = pow(clamp(u_bass, 0.0, 1.0), 0.75);
    float mid = pow(clamp(u_mid, 0.0, 1.0), 0.8);
    float high = pow(clamp(u_high, 0.0, 1.0), 0.8);
    float inten = clamp(pow(max(u_energy, 0.0001), 0.55) * 1.1 + bass * 0.35, 0.0, 1.0);

    /* Center-out horizontal distance (0 at center, 1 at screen edges) */
    float dx = abs(uv.x - 0.5) * 2.0;

    /* Bass-driven outward reach; never touches the far edges */
    float reach = 0.16 + 0.70 * clamp(bass * 0.75 + inten * 0.40, 0.0, 1.0);
    float h_pulse = exp(-pow(dx / reach, 2.0) * 1.7) * smoothstep(0.98, 0.82, dx);

    /* Smooth vertical containment so there is zero edge spill */
    float v_env = smoothstep(0.06, 0.44, uv.y) * smoothstep(0.94, 0.56, uv.y);

    /* Subtle breathing shimmer from mids/highs */
    float wave = 0.90 + 0.10 * sin(dx * 6.0 - t * 1.4) * (0.2 + mid);
    float glow = clamp(h_pulse * v_env * wave * (0.30 + 0.75 * inten), 0.0, 0.95);

    /* Rich Material You gradient from center (col1) outward (col2) */
    vec3 c1 = boost_sat(u_col1, 1.85);
    vec3 c2 = boost_sat(u_col2, 1.85);
    vec3 grad_col = mix(c1, c2, clamp(dx / max(reach, 0.2), 0.0, 1.0));
    grad_col *= 0.82 + 0.28 * high * (1.0 - dx);

    vec3 out_col = mix(u_bg, grad_col, glow);
    gl_FragColor = vec4(clamp(out_col, 0.0, 1.0), 1.0);
}
