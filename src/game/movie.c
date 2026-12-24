/* Ролики GOG: MPEG-PS, 640×480, звук MPEG Layer I, 48 кГц, стерео. */
#include "movie.h"
#include <stdio.h>
#include <string.h>
#define PL_MPEG_IMPLEMENTATION
#include "../../third_party/decoders/pl_mpeg.h"
#define MINIMP3_IMPLEMENTATION
#define MINIMP3_FLOAT_OUTPUT
#include "../../third_party/decoders/minimp3.h"

static plm_demux_t *demux;
static plm_buffer_t *stream;
static plm_video_t *video;
static mp3dec_t audio;
static uint8_t packet[192];  /* 192 кбит/с, 384 отсчёта на кадр */
static int used, phase, failed, audio_frames, ended;
static uint8_t *pixels;

/* Границы пакетов MPEG-PS могут проходить внутри звукового кадра. */
static void decode_audio(const uint8_t *p, size_t n) {
    while (n) {
        size_t len = sizeof packet - used;
        if (len > n) len = n;
        memcpy(packet + used, p, len);
        used += len;
        p += len;
        n -= len;
        if (used < sizeof packet) continue;
        used = 0;
        mp3dec_frame_info_t info;
        float pcm[MINIMP3_MAX_SAMPLES_PER_FRAME], out[384 * 2];
        int samples = mp3dec_decode_frame(&audio, packet, sizeof packet, pcm, &info);
        if (samples != 384 || info.channels != 2 || info.hz != 48000 || info.layer != 1) {
            failed = 1;
            return;
        }
        /* 48000 → 44100. Сохраняем дробную часть между кадрами. */
        int frames = 0;
        for (; phase < samples * 147; phase += 160) {
            int i = phase / 147, j = i + (i + 1 < samples);
            float t = (phase % 147) / 147.0f;
            for (int c = 0; c < 2; c++)
                out[2 * frames + c] = pcm[2 * i + c] * (1 - t) + pcm[2 * j + c] * t;
            frames++;
        }
        phase -= samples * 147;
        ds_track_write(out, frames);
        audio_frames += frames;
    }
}

static void feed_video(plm_buffer_t *buffer, void *unused) {
    (void)unused;
    if (ended) return;
    plm_packet_t *p;
    while (!failed && (p = plm_demux_decode(demux))) {
        if (p->type == PLM_DEMUX_PACKET_VIDEO_1) {
            plm_buffer_write(buffer, p->data, p->length);
            return;
        }
        if (p->type == PLM_DEMUX_PACKET_AUDIO_1) decode_audio(p->data, p->length);
    }
    ended = 1;
    plm_buffer_signal_end(buffer);
}

void movie_close(void) {
    if (video) plm_video_destroy(video);
    if (demux) plm_demux_destroy(demux);
    video = NULL;
    demux = NULL;
    free(pixels);
    pixels = NULL;
    ds_track_clear();
}

int movie_open(const char *path) {
    movie_close();
    plm_buffer_t *source = plm_buffer_create_with_filename(path);
    if (!source) return 0;
    demux = plm_demux_create(source, 1);
    used = phase = failed = audio_frames = ended = 0;
    mp3dec_init(&audio);
    stream = plm_buffer_create_with_capacity(256 * 1024);
    plm_buffer_set_load_callback(stream, feed_video, NULL);
    video = plm_video_create_with_buffer(stream, 1);
    if (plm_video_get_width(video) == 640 && plm_video_get_height(video) == 480) {
        pixels = malloc(640 * 480 * 4);
        if (pixels) memset(pixels, 255, 640 * 480 * 4);
        if (pixels && movie_update(0)) return 1;
    }
    movie_close();
    return 0;
}

int movie_update(double seconds) {
    if (!video) return 0;
    /* В некоторых роликах пакеты звука отстают от видео более чем на секунду. */
    while (!ended && audio_frames < (seconds + 0.25) * 44100 &&
           plm_buffer_get_remaining(stream) < 2 * 1024 * 1024)
        feed_video(stream, NULL);
    plm_frame_t *frame = NULL;
    while (plm_video_get_time(video) <= seconds) {
        frame = plm_video_decode(video);
        if (!frame || failed) return 0;
    }
    if (frame) plm_frame_to_rgba(frame, pixels, 640 * 4);
    return 1;
}

const uint8_t *movie_pixels(void) { return pixels; }
