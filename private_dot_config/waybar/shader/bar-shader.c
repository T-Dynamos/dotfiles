#define _POSIX_C_SOURCE 200809L
#include <EGL/egl.h>
#include <GLES2/gl2.h>
#include <dirent.h>
#include <errno.h>
#include <math.h>
#include <poll.h>
#include <pthread.h>
#include <pulse/error.h>
#include <pulse/simple.h>
#include <signal.h>
#include <stdatomic.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <time.h>
#include <unistd.h>
#include <wayland-client.h>
#include <wayland-egl.h>

#include "wlr-layer-shell-unstable-v1-client-protocol.h"

#define BAR_HEIGHT 48
#define DEFAULT_FPS 30

static volatile sig_atomic_t g_running = 1;
static volatile sig_atomic_t g_reload_assets = 1;
static volatile sig_atomic_t g_reload_mode = 1;

static _Atomic float g_bass = 0.0f;
static _Atomic float g_mid = 0.0f;
static _Atomic float g_high = 0.0f;
static _Atomic float g_energy = 0.0f;
static _Atomic bool g_fullscreen = false;

static float g_col1[3] = {0.627f, 0.792f, 0.992f}; /* #A0CAFD */
static float g_col2[3] = {0.388f, 0.827f, 1.000f}; /* #63D3FF */
static float g_bg[3] = {0.020f, 0.059f, 0.102f};   /* #050F1A */
static int g_mode = 1;                             /* 0=Normal, 1..N=Shader files */
static GLuint g_tex = 0;
static float g_has_tex = 0.0f;

static void handle_sigterm(int sig) {
    (void)sig;
    g_running = 0;
}

static void handle_sigusr1(int sig) {
    (void)sig;
    g_reload_assets = 1;
}

static void handle_sigusr2(int sig) {
    (void)sig;
    g_reload_mode = 1;
}

static void install_signal(int sig, void (*fn)(int)) {
    struct sigaction sa;
    memset(&sa, 0, sizeof(sa));
    sa.sa_handler = fn;
    sa.sa_flags = SA_RESTART;
    sigemptyset(&sa.sa_mask);
    sigaction(sig, &sa, NULL);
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

static void load_mode(void) {
    const char *home = getenv("HOME");
    if (!home) return;
    char path[512];
    snprintf(path, sizeof(path), "%s/.config/waybar/shader/mode", home);
    FILE *f = fopen(path, "r");
    if (!f) {
        g_mode = 1;
        return;
    }
    int m = 1;
    if (fscanf(f, "%d", &m) == 1 && m >= 0) {
        g_mode = m;
    }
    fclose(f);
}

static void load_bg_texture(void) {
    const char *home = getenv("HOME");
    if (!home) return;
    char path[512];
    snprintf(path, sizeof(path), "%s/.config/waybar/shader/bg_strip.raw", home);
    FILE *f = fopen(path, "rb");
    if (!f) {
        g_has_tex = 0.0f;
        return;
    }
    uint32_t dims[2] = {0, 0};
    if (fread(dims, sizeof(uint32_t), 2, f) != 2 || dims[0] == 0 || dims[1] == 0 || dims[0] > 8192 || dims[1] > 512) {
        fclose(f);
        g_has_tex = 0.0f;
        return;
    }
    size_t sz = (size_t)dims[0] * (size_t)dims[1] * 3;
    unsigned char *rgb = malloc(sz);
    if (!rgb || fread(rgb, 1, sz, f) != sz) {
        free(rgb);
        fclose(f);
        g_has_tex = 0.0f;
        return;
    }
    fclose(f);

    if (g_tex == 0) glGenTextures(1, &g_tex);
    glBindTexture(GL_TEXTURE_2D, g_tex);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE);
    glPixelStorei(GL_UNPACK_ALIGNMENT, 1);
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGB, (GLsizei)dims[0], (GLsizei)dims[1], 0, GL_RGB, GL_UNSIGNED_BYTE, rgb);
    free(rgb);
    g_has_tex = 1.0f;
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

static int sway_ipc_connect(void) {
    const char *sock = getenv("SWAYSOCK");
    if (!sock || !*sock) return -1;
    int fd = socket(AF_UNIX, SOCK_STREAM, 0);
    if (fd < 0) return -1;
    struct sockaddr_un addr;
    memset(&addr, 0, sizeof(addr));
    addr.sun_family = AF_UNIX;
    if (strlen(sock) >= sizeof(addr.sun_path)) {
        close(fd);
        return -1;
    }
    strcpy(addr.sun_path, sock);
    if (connect(fd, (struct sockaddr *)&addr, sizeof(addr)) < 0) {
        close(fd);
        return -1;
    }
    return fd;
}

static bool sway_ipc_send(int fd, uint32_t type, const char *payload) {
    uint32_t len = payload ? (uint32_t)strlen(payload) : 0;
    unsigned char hdr[14];
    memcpy(hdr, "i3-ipc", 6);
    memcpy(hdr + 6, &len, 4);
    memcpy(hdr + 10, &type, 4);
    if (write(fd, hdr, 14) != 14) return false;
    if (len > 0 && write(fd, payload, len) != (ssize_t)len) return false;
    return true;
}

static char *sway_ipc_recv(int fd, uint32_t *out_type) {
    unsigned char hdr[14];
    size_t got = 0;
    while (got < 14) {
        ssize_t r = read(fd, hdr + got, 14 - got);
        if (r <= 0) return NULL;
        got += (size_t)r;
    }
    uint32_t len = 0, type = 0;
    memcpy(&len, hdr + 6, 4);
    memcpy(&type, hdr + 10, 4);
    if (out_type) *out_type = type;
    if (len > 8 * 1024 * 1024) return NULL;
    char *buf = malloc(len + 1);
    if (!buf) return NULL;
    got = 0;
    while (got < len) {
        ssize_t r = read(fd, buf + got, len - got);
        if (r <= 0) {
            free(buf);
            return NULL;
        }
        got += (size_t)r;
    }
    buf[len] = '\0';
    return buf;
}

static bool check_focused_fullscreen(void) {
    int fd = sway_ipc_connect();
    if (fd < 0) return false;
    bool fs = false;
    if (sway_ipc_send(fd, 4 /* GET_TREE */, NULL)) {
        char *tree = sway_ipc_recv(fd, NULL);
        if (tree) {
            /* Look for focused container's fullscreen_mode (1 or 2) */
            const char *f = strstr(tree, "\"focused\":true");
            if (!f) f = strstr(tree, "\"focused\": true");
            if (f) {
                /* Scan backwards/forwards near the focused node object */
                const char *start = (f - tree > 512) ? f - 512 : tree;
                size_t span = (size_t)((f + 512 < tree + strlen(tree)) ? (f + 512 - start) : (tree + strlen(tree) - start));
                char *win = malloc(span + 1);
                if (win) {
                    memcpy(win, start, span);
                    win[span] = '\0';
                    if (strstr(win, "\"fullscreen_mode\":1") || strstr(win, "\"fullscreen_mode\": 1") ||
                        strstr(win, "\"fullscreen_mode\":2") || strstr(win, "\"fullscreen_mode\": 2")) {
                        fs = true;
                    }
                    free(win);
                }
            }
            free(tree);
        }
    }
    close(fd);
    return fs;
}

static void *sway_ipc_thread(void *arg) {
    (void)arg;
    atomic_store_explicit(&g_fullscreen, check_focused_fullscreen(), memory_order_relaxed);
    while (g_running) {
        int fd = sway_ipc_connect();
        if (fd < 0) {
            struct timespec ts = {1, 0};
            nanosleep(&ts, NULL);
            continue;
        }
        if (!sway_ipc_send(fd, 2 /* SUBSCRIBE */, "[\"window\",\"workspace\"]")) {
            close(fd);
            struct timespec ts = {1, 0};
            nanosleep(&ts, NULL);
            continue;
        }
        char *ack = sway_ipc_recv(fd, NULL);
        free(ack);

        while (g_running) {
            struct pollfd pfd = {.fd = fd, .events = POLLIN};
            int pr = poll(&pfd, 1, 500);
            if (pr < 0) {
                if (errno == EINTR) continue;
                break;
            }
            if (pr == 0) continue;
            char *ev = sway_ipc_recv(fd, NULL);
            if (!ev) break;
            free(ev);
            atomic_store_explicit(&g_fullscreen, check_focused_fullscreen(), memory_order_relaxed);
        }
        close(fd);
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

static const char *FALLBACK_FRAG_SRC =
    "precision mediump float;\n"
    "varying vec2 v_uv;\n"
    "uniform float u_energy;\n"
    "uniform vec3 u_col1;\n"
    "void main() {\n"
    "    float a = clamp(u_energy * 0.8, 0.0, 0.8);\n"
    "    gl_FragColor = vec4(u_col1 * a, a);\n"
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
        fprintf(stderr, "Shader compile error: %s\n", log);
        glDeleteShader(s);
        return 0;
    }
    return s;
}

static char *read_file_str(const char *path) {
    FILE *f = fopen(path, "rb");
    if (!f) return NULL;
    fseek(f, 0, SEEK_END);
    long sz = ftell(f);
    fseek(f, 0, SEEK_SET);
    if (sz <= 0 || sz > 256 * 1024) {
        fclose(f);
        return NULL;
    }
    char *buf = malloc((size_t)sz + 1);
    if (!buf || fread(buf, 1, (size_t)sz, f) != (size_t)sz) {
        free(buf);
        fclose(f);
        return NULL;
    }
    buf[sz] = '\0';
    fclose(f);
    return buf;
}

static bool find_shader_for_mode(int mode, char *out_path, size_t out_sz) {
    const char *home = getenv("HOME");
    if (!home) return false;
    char dir_path[512];
    snprintf(dir_path, sizeof(dir_path), "%s/.config/waybar/shader/shaders", home);
    DIR *d = opendir(dir_path);
    if (!d) return false;

    char prefix[32];
    snprintf(prefix, sizeof(prefix), "%d-", mode);
    size_t plen = strlen(prefix);
    bool found = false;
    struct dirent *ent;
    while ((ent = readdir(d)) != NULL) {
        if (strncmp(ent->d_name, prefix, plen) == 0) {
            size_t nlen = strlen(ent->d_name);
            if (nlen > 5 && strcmp(ent->d_name + nlen - 5, ".frag") == 0) {
                snprintf(out_path, out_sz, "%s/%s", dir_path, ent->d_name);
                found = true;
                break;
            }
        }
    }
    closedir(d);
    return found;
}

struct shader_prog {
    GLuint prog;
    GLint a_pos;
    GLint u_time;
    GLint u_res;
    GLint u_bass;
    GLint u_mid;
    GLint u_high;
    GLint u_energy;
    GLint u_col1;
    GLint u_col2;
    GLint u_bg;
    GLint u_tex;
    GLint u_has_tex;
};

static bool build_program_for_mode(int mode, struct shader_prog *out) {
    char path[768];
    char *frag_src = NULL;
    if (mode > 0 && find_shader_for_mode(mode, path, sizeof(path))) {
        frag_src = read_file_str(path);
    }
    const char *src = frag_src ? frag_src : FALLBACK_FRAG_SRC;
    GLuint vs = compile_shader(GL_VERTEX_SHADER, VERT_SRC);
    GLuint fs = compile_shader(GL_FRAGMENT_SHADER, src);
    free(frag_src);

    if (!vs || !fs) {
        if (vs) glDeleteShader(vs);
        if (fs) glDeleteShader(fs);
        return false;
    }

    GLuint prog = glCreateProgram();
    glAttachShader(prog, vs);
    glAttachShader(prog, fs);
    glLinkProgram(prog);
    glDeleteShader(vs);
    glDeleteShader(fs);

    GLint ok = 0;
    glGetProgramiv(prog, GL_LINK_STATUS, &ok);
    if (!ok) {
        char log[512];
        glGetProgramInfoLog(prog, sizeof(log), NULL, log);
        fprintf(stderr, "Shader link error: %s\n", log);
        glDeleteProgram(prog);
        return false;
    }

    out->prog = prog;
    out->a_pos = glGetAttribLocation(prog, "a_pos");
    out->u_time = glGetUniformLocation(prog, "u_time");
    out->u_res = glGetUniformLocation(prog, "u_res");
    out->u_bass = glGetUniformLocation(prog, "u_bass");
    out->u_mid = glGetUniformLocation(prog, "u_mid");
    out->u_high = glGetUniformLocation(prog, "u_high");
    out->u_energy = glGetUniformLocation(prog, "u_energy");
    out->u_col1 = glGetUniformLocation(prog, "u_col1");
    out->u_col2 = glGetUniformLocation(prog, "u_col2");
    out->u_bg = glGetUniformLocation(prog, "u_bg");
    out->u_tex = glGetUniformLocation(prog, "u_tex");
    out->u_has_tex = glGetUniformLocation(prog, "u_has_tex");
    return true;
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
    if (w == 0) w = 1536;
    if (h == 0) h = BAR_HEIGHT;
    st->width = (int)w;
    st->height = (int)h;
    if (st->egl_window) {
        wl_egl_window_resize(st->egl_window, (int)w, (int)h, 0, 0);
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

    install_signal(SIGINT, handle_sigterm);
    install_signal(SIGTERM, handle_sigterm);
    install_signal(SIGUSR1, handle_sigusr1);
    install_signal(SIGUSR2, handle_sigusr2);

    struct app_state st = {0};
    st.width = 1536;
    st.height = BAR_HEIGHT;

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

    const GLfloat quad[] = {-1, -1, 1, -1, -1, 1, 1, 1};
    struct shader_prog sp = {0};
    load_mode();
    if (g_mode > 0) {
        build_program_for_mode(g_mode, &sp);
    }

    pthread_t tid, sway_tid;
    pthread_create(&tid, NULL, audio_thread, NULL);
    pthread_create(&sway_tid, NULL, sway_ipc_thread, NULL);

    double start_t = now_sec();
    double prev_t = start_t;
    double last_active_t = start_t;
    double phase = 0.0;
    bool sleeping = false;
    bool was_hidden = false;
    long frame_ns = 1000000000L / fps;

    while (g_running) {
        if (g_reload_assets) {
            load_colors();
            load_bg_texture();
            if (g_mode > 0) {
                struct shader_prog next_sp = {0};
                if (build_program_for_mode(g_mode, &next_sp)) {
                    if (sp.prog) glDeleteProgram(sp.prog);
                    sp = next_sp;
                }
            }
            g_reload_assets = 0;
            sleeping = false;
        }
        if (g_reload_mode) {
            load_mode();
            if (g_mode > 0) {
                struct shader_prog next_sp = {0};
                if (build_program_for_mode(g_mode, &next_sp)) {
                    if (sp.prog) glDeleteProgram(sp.prog);
                    sp = next_sp;
                }
            }
            g_reload_mode = 0;
            sleeping = false;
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

        bool hidden = (g_mode == 0 || !sp.prog || atomic_load_explicit(&g_fullscreen, memory_order_relaxed));
        if (hidden) {
            if (!was_hidden) {
                glViewport(0, 0, st.width, st.height);
                glClearColor(0.0f, 0.0f, 0.0f, 0.0f);
                glClear(GL_COLOR_BUFFER_BIT);
                eglSwapBuffers(st.egl_display, st.egl_surface);
                was_hidden = true;
                sleeping = true;
            }
            prev_t = now_sec();
            continue;
        }
        if (was_hidden) {
            was_hidden = false;
            sleeping = false;
        }

        float energy = atomic_load_explicit(&g_energy, memory_order_relaxed);
        float bass_val = atomic_load_explicit(&g_bass, memory_order_relaxed);
        double t = now_sec();
        double dt = t - prev_t;
        if (dt < 0.0 || dt > 0.25) dt = 1.0 / (double)fps;
        prev_t = t;

        bool is_silent = false;
        if (energy > 0.0025f) {
            last_active_t = t;
            sleeping = false;
            phase = fmod(phase + dt * (1.4 + 2.2 * (double)fminf(1.0f, energy * 1.6f) + 4.5 * (double)powf(bass_val, 1.3f)), 6283.185);
        } else if (t - last_active_t > 1.2) {
            if (sleeping) {
                continue;
            }
            /* Render one calm static aurora frame at current phase, then sleep at 0 FPS */
            is_silent = true;
            sleeping = true;
        } else {
            phase = fmod(phase + dt * (1.4 + 2.2 * (double)fminf(1.0f, energy * 1.6f) + 4.5 * (double)powf(bass_val, 1.3f)), 6283.185);
        }

        glViewport(0, 0, st.width, st.height);
        glUseProgram(sp.prog);
        if (sp.a_pos >= 0) {
            glEnableVertexAttribArray((GLuint)sp.a_pos);
            glVertexAttribPointer((GLuint)sp.a_pos, 2, GL_FLOAT, GL_FALSE, 0, quad);
        }
        if (sp.u_time >= 0) glUniform1f(sp.u_time, (float)phase);
        if (sp.u_res >= 0) glUniform2f(sp.u_res, (float)st.width, (float)st.height);
        if (sp.u_bass >= 0) glUniform1f(sp.u_bass, is_silent ? 0.0f : bass_val);
        if (sp.u_mid >= 0) glUniform1f(sp.u_mid, is_silent ? 0.0f : atomic_load_explicit(&g_mid, memory_order_relaxed));
        if (sp.u_high >= 0) glUniform1f(sp.u_high, is_silent ? 0.0f : atomic_load_explicit(&g_high, memory_order_relaxed));
        if (sp.u_energy >= 0) glUniform1f(sp.u_energy, is_silent ? 0.0f : energy);
        if (sp.u_col1 >= 0) glUniform3fv(sp.u_col1, 1, g_col1);
        if (sp.u_col2 >= 0) glUniform3fv(sp.u_col2, 1, g_col2);
        if (sp.u_bg >= 0) glUniform3fv(sp.u_bg, 1, g_bg);
        if (sp.u_tex >= 0) {
            glActiveTexture(GL_TEXTURE0);
            glBindTexture(GL_TEXTURE_2D, g_tex);
            glUniform1i(sp.u_tex, 0);
        }
        if (sp.u_has_tex >= 0) glUniform1f(sp.u_has_tex, g_has_tex);

        glDrawArrays(GL_TRIANGLE_STRIP, 0, 4);
        eglSwapBuffers(st.egl_display, st.egl_surface);

        struct timespec ts = {0, frame_ns};
        nanosleep(&ts, NULL);
    }

    pthread_join(tid, NULL);
    pthread_join(sway_tid, NULL);
    if (sp.prog) glDeleteProgram(sp.prog);
    if (g_tex) glDeleteTextures(1, &g_tex);
    eglDestroySurface(st.egl_display, st.egl_surface);
    wl_egl_window_destroy(st.egl_window);
    eglDestroyContext(st.egl_display, st.egl_context);
    eglTerminate(st.egl_display);
    zwlr_layer_surface_v1_destroy(st.layer_surface);
    wl_surface_destroy(st.surface);
    wl_display_disconnect(st.display);
    return 0;
}
