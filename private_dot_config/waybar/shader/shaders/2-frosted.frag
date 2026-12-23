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

    float blur = (0.003 + 0.007 * inten) * (1.0 + u_bass * 0.8);
    float swirl = 0.04 * sin(p.x * 3.0 + t * 1.2) * (0.2 + u_mid);
    vec2 buv = uv + vec2(0.0, swirl);

    vec3 c = sample_bg(buv) * 0.40;
    c += sample_bg(buv + vec2(blur, blur * 2.5)) * 0.15;
    c += sample_bg(buv - vec2(blur, blur * 2.5)) * 0.15;
    c += sample_bg(buv + vec2(-blur, blur * 2.5)) * 0.15;
    c += sample_bg(buv + vec2(blur, -blur * 2.5)) * 0.15;

    vec3 tint = mix(u_bg, u_col1, 0.25 + 0.35 * u_bass);
    vec3 out_col = mix(c, tint, 0.30) + u_col2 * (0.14 * u_high);
    float alpha = clamp(0.45 + 0.48 * inten, 0.0, 0.94);

    gl_FragColor = vec4(out_col * alpha, alpha);
}
