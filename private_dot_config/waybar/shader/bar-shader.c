#define _POSIX_C_SOURCE 200809L
#include <EGL/egl.h>
#include <GLES2/gl2.h>
#include <math.h>
#include <poll.h>
#include <pthread.h>
#include <pulse/error.h>
#include <pulse/simple.h>
#include <signal.h>
#include <stdatomic.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <wayland-client.h>
#include <wayland-egl.h>

#include "wlr-layer-shell-unstable-v1-client-protocol.h"

#define BAR_HEIGHT 45
#define DEFAULT_FPS 30
#define RENDER_SCALE 0.5f

static volatile sig_atomic_t g_running = 1;
static volatile sig_atomic_t g_reload_colors = 1;

static _Atomic float g_bass = 0.0f;
static _Atomic float g_mid = 0.0f;
static _Atomic float g_high = 0.0f;
static _Atomic float g_energy = 0.0f;

static float g_col1[3] = {0.627f, 0.792f, 0.992f}; /* #A0CAFD */
static float g_col2[3] = {0.388f, 0.827f, 1.000f}; /* #63D3FF */
static float g_bg[3] = {0.020f, 0.059f, 0.102f};   /* #050F1A */

static void handle_sigterm(int sig) {
    (void)sig;
    g_running = 0;
}

static void handle_sigusr1(int sig) {
    (void)sig;
    g_reload_colors = 1;
}

static void parse_hex_color(const char *hex, float out[3]) {
    if (!hex) return;
    if (hex[0] == '#') hex++;
    unsigned int r = 0, g = 0, b = 0;
    if (sscanf(hex, "%02x%02x%02x", &r, &g, &b) == 3) {
        out[0] = (float)r / 255.0f;
        out[1] = (float)g / 255.0f;
        out[2] = (float)b / 255.0f;
    }
}

static void load_colors(void) {
    const char *home = getenv("HOME");
    if (!home) return;
    char path[512];
    snprintf(path, sizeof(path), "%s/.config/waybar/shader/colors.conf", home);
    FILE *f = fopen(path, "r");
    if (!f) return;
    char line[128];
    while (fgets(line, sizeof(line), f)) {
        char *eq = strchr(line, '=');
        if (!eq) continue;
        *eq = '\0';
        char *val = eq + 1;
        val[strcspn(val, "\r\n ")] = '\0';
        if (strcmp(line, "primary") == 0) parse_hex_color(val, g_col1);
        else if (strcmp(line, "secondary") == 0) parse_hex_color(val, g_col2);
        else if (strcmp(line, "surface") == 0) parse_hex_color(val, g_bg);
    }
    fclose(f);
}

static void *audio_thread(void *arg) {
    (void)arg;
    const pa_sample_spec ss = {
        .format = PA_SAMPLE_FLOAT32LE,
        .rate = 22050,
        .channels = 1,
    };
    const pa_buffer_attr ba = {
        .maxlength = (uint32_t)-1,
        .tlength = (uint32_t)-1,
        .prebuf = (uint32_t)-1,
        .minreq = (uint32_t)-1,
        .fragsize = 512 * sizeof(float),
    };

    float buf[512];
    float lp1 = 0.0f, lp2 = 0.0f;
    float s_bass = 0.0f, s_mid = 0.0f, s_high = 0.0f, s_energy = 0.0f;

    while (g_running) {
        int err = 0;
        pa_simple *pa = pa_simple_new(
            NULL, "bar-shader", PA_STREAM_RECORD, "@DEFAULT_MONITOR@",
            "Waybar Fluid Visualizer", &ss, NULL, &ba, &err);
        if (!pa) {
            struct timespec ts = {1, 0};
            nanosleep(&ts, NULL);
            continue;
        }

        while (g_running) {
            if (pa_simple_read(pa, buf, sizeof(buf), &err) < 0) {
                break;
            }
            float sum_b = 0.0f, sum_m = 0.0f, sum_h = 0.0f, sum_e = 0.0f;
            for (int i = 0; i < 512; i++) {
                float x = buf[i];
                /* Two cascaded 1-pole IIR filters splitting ~200Hz and ~2200Hz at 22.05kHz */
                lp1 += 0.055f * (x - lp1);
                lp2 += 0.45f * (x - lp2);
                float b = lp1;
                float m = lp2 - lp1;
                float h = x - lp2;
                sum_b += b * b;
                sum_m += m * m;
                sum_h += h * h;
                sum_e += x * x;
            }
            float b_rms = fminf(1.0f, sqrtf(sum_b / 512.0f) * 5.5f);
            float m_rms = fminf(1.0f, sqrtf(sum_m / 512.0f) * 7.5f);
            float h_rms = fminf(1.0f, sqrtf(sum_h / 512.0f) * 10.0f);
            float e_rms = fminf(1.0f, sqrtf(sum_e / 512.0f) * 6.0f);

            /* Fast attack, smooth decay */
            s_bass = b_rms > s_bass ? (0.45f * b_rms + 0.55f * s_bass) : (0.12f * b_rms + 0.88f * s_bass);
            s_mid  = m_rms > s_mid  ? (0.40f * m_rms + 0.60f * s_mid)  : (0.14f * m_rms + 0.86f * s_mid);
            s_high = h_rms > s_high ? (0.45f * h_rms + 0.55f * s_high) : (0.18f * h_rms + 0.82f * s_high);
            s_energy = e_rms > s_energy ? (0.30f * e_rms + 0.70f * s_energy) : (0.06f * e_rms + 0.94f * s_energy);

            atomic_store_explicit(&g_bass, s_bass, memory_order_relaxed);
            atomic_store_explicit(&g_mid, s_mid, memory_order_relaxed);
            atomic_store_explicit(&g_high, s_high, memory_order_relaxed);
            atomic_store_explicit(&g_energy, s_energy, memory_order_relaxed);
        }
        pa_simple_free(pa);
    }
    return NULL;
}

static const char *VERT_SRC =
    "attribute vec2 a_pos;\n"
    "varying vec2 v_uv;\n"
    "void main() {\n"
    "    v_uv = a_pos * 0.5 + 0.5;\n"
    "    gl_Position = vec4(a_pos, 0.0, 1.0);\n"
    "}\n";

static const char *FRAG_SRC =
    "precision mediump float;\n"
    "varying vec2 v_uv;\n"
    "uniform float u_time;\n"
    "uniform vec2 u_res;\n"
    "uniform float u_bass;\n"
    "uniform float u_mid;\n"
    "uniform float u_high;\n"
    "uniform float u_energy;\n"
    "uniform vec3 u_col1;\n"
    "uniform vec3 u_col2;\n"
    "uniform vec3 u_bg;\n"
    "\n"
    "void main() {\n"
    "    vec2 uv = v_uv;\n"
    "    float aspect = u_res.x / max(u_res.y, 1.0);\n"
    "    vec2 p = vec2((uv.x - 0.5) * aspect * 0.14, uv.y * 2.0 - 1.0);\n"
    "    float t = u_time;\n"
    "\n"
    "    /* Lightweight domain-warped fluid flow */\n"
    "    float w1 = sin(p.x * 2.2 + t * 1.1 + u_bass * 2.0);\n"
    "    float w2 = cos(p.x * 3.7 - t * 1.5 + w1 * (0.8 + u_mid * 1.4));\n"
    "    float w3 = sin(p.x * 6.5 + t * 2.3 + w2 * (0.6 + u_high * 1.5));\n"
    "    float fluid = 0.5 + 0.5 * sin(p.y * 2.4 + w1 * 0.9 + w2 * 0.65 + w3 * 0.35);\n"
    "\n"
    "    /* Glow concentrated along fluid crest & bottom edge */\n"
    "    float crest = smoothstep(0.25, 0.95, fluid);\n"
    "    float edge = 1.0 - smoothstep(0.0, 0.95, abs(uv.y - 0.5) * 1.6);\n"
    "    float intensity = clamp(u_energy * (0.45 + 0.85 * u_bass), 0.0, 1.0);\n"
    "\n"
    "    vec3 wave_col = mix(u_col1, u_col2, 0.5 + 0.5 * sin(p.x * 1.8 - t * 0.7 + w2));\n"
    "    vec3 col = mix(u_bg, wave_col, crest * (0.35 + 0.55 * intensity) + edge * 0.15 * u_mid);\n"
    "    float alpha = clamp(intensity * (0.28 + 0.58 * crest), 0.0, 0.88);\n"
    "\n"
    "    gl_FragColor = vec4(col * alpha, alpha);\n"
    "}\n";

static GLuint compile_shader(GLenum type, const char *src) {
    GLuint s = glCreateShader(type);
    glShaderSource(s, 1, &src, NULL);
    glCompileShader(s);
    GLint ok = 0;
    glGetShaderiv(s, GL_COMPILE_STATUS, &ok);
    if (!ok) {
        char log[512];
        glGetShaderInfoLog(s, sizeof(log), NULL, log);
        fprintf(stderr, "Shader error: %s\n", log);
        exit(1);
    }
    return s;
}

struct app_state {
    struct wl_display *display;
    struct wl_registry *registry;
    struct wl_compositor *compositor;
    struct zwlr_layer_shell_v1 *layer_shell;
    struct wl_surface *surface;
    struct zwlr_layer_surface_v1 *layer_surface;
    struct wl_egl_window *egl_window;
    EGLDisplay egl_display;
    EGLContext egl_context;
    EGLSurface egl_surface;
    int width;
    int height;
    bool configured;
};

static void layer_surface_configure(void *data, struct zwlr_layer_surface_v1 *ls,
                                    uint32_t serial, uint32_t w, uint32_t h) {
    struct app_state *st = data;
    zwlr_layer_surface_v1_ack_configure(ls, serial);
    if (w == 0) w = 1920;
    if (h == 0) h = BAR_HEIGHT;
    int rw = (int)(w * RENDER_SCALE);
    int rh = (int)(h * RENDER_SCALE);
    if (rw < 1) rw = 1;
    if (rh < 1) rh = 1;
    st->width = rw;
    st->height = rh;
    if (st->egl_window) {
        wl_egl_window_resize(st->egl_window, rw, rh, 0, 0);
    }
    st->configured = true;
}

static void layer_surface_closed(void *data, struct zwlr_layer_surface_v1 *ls) {
    (void)data;
    (void)ls;
    g_running = 0;
}

static const struct zwlr_layer_surface_v1_listener layer_listener = {
    .configure = layer_surface_configure,
    .closed = layer_surface_closed,
};

static void registry_global(void *data, struct wl_registry *reg, uint32_t id,
                            const char *iface, uint32_t ver) {
    (void)ver;
    struct app_state *st = data;
    if (strcmp(iface, wl_compositor_interface.name) == 0) {
        st->compositor = wl_registry_bind(reg, id, &wl_compositor_interface, 4);
    } else if (strcmp(iface, zwlr_layer_shell_v1_interface.name) == 0) {
        st->layer_shell = wl_registry_bind(reg, id, &zwlr_layer_shell_v1_interface, 1);
    }
}

static void registry_remove(void *data, struct wl_registry *reg, uint32_t id) {
    (void)data;
    (void)reg;
    (void)id;
}

static const struct wl_registry_listener reg_listener = {
    .global = registry_global,
    .global_remove = registry_remove,
};

static double now_sec(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (double)ts.tv_sec + (double)ts.tv_nsec * 1e-9;
}

int main(int argc, char **argv) {
    int fps = DEFAULT_FPS;
    if (argc >= 3 && strcmp(argv[1], "-f") == 0) {
        fps = atoi(argv[2]);
        if (fps < 5 || fps > 120) fps = DEFAULT_FPS;
    }

    signal(SIGINT, handle_sigterm);
    signal(SIGTERM, handle_sigterm);
    signal(SIGUSR1, handle_sigusr1);

    struct app_state st = {0};
    st.width = (int)(1920 * RENDER_SCALE);
    st.height = (int)(BAR_HEIGHT * RENDER_SCALE);

    st.display = wl_display_connect(NULL);
    if (!st.display) {
        fprintf(stderr, "Failed to connect to Wayland display\n");
        return 1;
    }

    st.registry = wl_display_get_registry(st.display);
    wl_registry_add_listener(st.registry, &reg_listener, &st);
    wl_display_roundtrip(st.display);

    if (!st.compositor || !st.layer_shell) {
        fprintf(stderr, "Compositor missing wl_compositor or zwlr_layer_shell_v1\n");
        return 1;
    }

    st.surface = wl_compositor_create_surface(st.compositor);
    struct wl_region *empty_region = wl_compositor_create_region(st.compositor);
    wl_surface_set_input_region(st.surface, empty_region);
    wl_region_destroy(empty_region);

    st.layer_surface = zwlr_layer_shell_v1_get_layer_surface(
        st.layer_shell, st.surface, NULL,
        ZWLR_LAYER_SHELL_V1_LAYER_BOTTOM, "waybar-shader");

    zwlr_layer_surface_v1_set_size(st.layer_surface, 0, BAR_HEIGHT);
    zwlr_layer_surface_v1_set_anchor(
        st.layer_surface,
        ZWLR_LAYER_SURFACE_V1_ANCHOR_TOP |
        ZWLR_LAYER_SURFACE_V1_ANCHOR_LEFT |
        ZWLR_LAYER_SURFACE_V1_ANCHOR_RIGHT);
    zwlr_layer_surface_v1_set_exclusive_zone(st.layer_surface, -1);
    zwlr_layer_surface_v1_add_listener(st.layer_surface, &layer_listener, &st);
    wl_surface_commit(st.surface);
    wl_display_roundtrip(st.display);

    st.egl_display = eglGetDisplay((EGLNativeDisplayType)st.display);
    eglInitialize(st.egl_display, NULL, NULL);
    eglBindAPI(EGL_OPENGL_ES_API);

    const EGLint cfg_attr[] = {
        EGL_SURFACE_TYPE, EGL_WINDOW_BIT,
        EGL_RED_SIZE, 8,
        EGL_GREEN_SIZE, 8,
        EGL_BLUE_SIZE, 8,
        EGL_ALPHA_SIZE, 8,
        EGL_RENDERABLE_TYPE, EGL_OPENGL_ES2_BIT,
        EGL_NONE
    };
    EGLConfig cfg;
    EGLint ncfg = 0;
    eglChooseConfig(st.egl_display, cfg_attr, &cfg, 1, &ncfg);

    const EGLint ctx_attr[] = {EGL_CONTEXT_CLIENT_VERSION, 2, EGL_NONE};
    st.egl_context = eglCreateContext(st.egl_display, cfg, EGL_NO_CONTEXT, ctx_attr);
    st.egl_window = wl_egl_window_create(st.surface, st.width, st.height);
    st.egl_surface = eglCreateWindowSurface(st.egl_display, cfg, (EGLNativeWindowType)st.egl_window, NULL);
    eglMakeCurrent(st.egl_display, st.egl_surface, st.egl_surface, st.egl_context);
    eglSwapInterval(st.egl_display, 0);

    GLuint vs = compile_shader(GL_VERTEX_SHADER, VERT_SRC);
    GLuint fs = compile_shader(GL_FRAGMENT_SHADER, FRAG_SRC);
    GLuint prog = glCreateProgram();
    glAttachShader(prog, vs);
    glAttachShader(prog, fs);
    glLinkProgram(prog);
    glUseProgram(prog);

    const GLfloat quad[] = {-1, -1, 1, -1, -1, 1, 1, 1};
    GLint a_pos = glGetAttribLocation(prog, "a_pos");
    glEnableVertexAttribArray((GLuint)a_pos);
    glVertexAttribPointer((GLuint)a_pos, 2, GL_FLOAT, GL_FALSE, 0, quad);

    GLint u_time = glGetUniformLocation(prog, "u_time");
    GLint u_res = glGetUniformLocation(prog, "u_res");
    GLint u_bass = glGetUniformLocation(prog, "u_bass");
    GLint u_mid = glGetUniformLocation(prog, "u_mid");
    GLint u_high = glGetUniformLocation(prog, "u_high");
    GLint u_energy = glGetUniformLocation(prog, "u_energy");
    GLint u_col1 = glGetUniformLocation(prog, "u_col1");
    GLint u_col2 = glGetUniformLocation(prog, "u_col2");
    GLint u_bg = glGetUniformLocation(prog, "u_bg");

    pthread_t tid;
    pthread_create(&tid, NULL, audio_thread, NULL);

    double start_t = now_sec();
    double last_active_t = start_t;
    bool sleeping = false;
    long frame_ns = 1000000000L / fps;

    while (g_running) {
        if (g_reload_colors) {
            load_colors();
            g_reload_colors = 0;
        }

        while (wl_display_prepare_read(st.display) != 0) {
            wl_display_dispatch_pending(st.display);
        }
        wl_display_flush(st.display);

        struct pollfd pfd = {.fd = wl_display_get_fd(st.display), .events = POLLIN};
        if (poll(&pfd, 1, sleeping ? 100 : 0) > 0) {
            wl_display_read_events(st.display);
            wl_display_dispatch_pending(st.display);
        } else {
            wl_display_cancel_read(st.display);
        }

        float energy = atomic_load_explicit(&g_energy, memory_order_relaxed);
        double t = now_sec();

        if (energy > 0.0025f) {
            last_active_t = t;
            sleeping = false;
        } else if (t - last_active_t > 1.2) {
            if (!sleeping) {
                /* Draw one clean transparent idle frame, then sleep at 0 FPS */
                glViewport(0, 0, st.width, st.height);
                glClearColor(0.0f, 0.0f, 0.0f, 0.0f);
                glClear(GL_COLOR_BUFFER_BIT);
                eglSwapBuffers(st.egl_display, st.egl_surface);
                sleeping = true;
            }
            continue;
        }

        glViewport(0, 0, st.width, st.height);
        glUniform1f(u_time, (float)(t - start_t));
        glUniform2f(u_res, (float)st.width, (float)st.height);
        glUniform1f(u_bass, atomic_load_explicit(&g_bass, memory_order_relaxed));
        glUniform1f(u_mid, atomic_load_explicit(&g_mid, memory_order_relaxed));
        glUniform1f(u_high, atomic_load_explicit(&g_high, memory_order_relaxed));
        glUniform1f(u_energy, energy);
        glUniform3fv(u_col1, 1, g_col1);
        glUniform3fv(u_col2, 1, g_col2);
        glUniform3fv(u_bg, 1, g_bg);

        glDrawArrays(GL_TRIANGLE_STRIP, 0, 4);
        eglSwapBuffers(st.egl_display, st.egl_surface);

        struct timespec ts = {0, frame_ns};
        nanosleep(&ts, NULL);
    }

    pthread_join(tid, NULL);
    eglDestroySurface(st.egl_display, st.egl_surface);
    wl_egl_window_destroy(st.egl_window);
    eglDestroyContext(st.egl_display, st.egl_context);
    eglTerminate(st.egl_display);
    zwlr_layer_surface_v1_destroy(st.layer_surface);
    wl_surface_destroy(st.surface);
    wl_display_disconnect(st.display);
    return 0;
}
