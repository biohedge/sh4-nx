/* Автономная проверка декодирования .pac без SDL и Switch. */
#include "../src/game/movie.h"
#include <math.h>
#include <stdio.h>

static int samples;
void ds_track_clear(void) { samples = 0; }
void ds_track_write(const float *lr, int n) {
    for (int i = 0; i < 2 * n; i++)
        if (!isfinite(lr[i])) samples = -1000000000;
    samples += n;
}

int main(int argc, char **argv) {
    int errors = 0;
    for (int i = 1; i < argc; i++) {
        int ticks = 0;
        double lag = 0;
        if (movie_open(argv[i])) {
            while (movie_update(ticks / 30.0)) {
                lag = fmax(lag, ticks / 30.0 - samples / 44100.0);
                ticks++;
            }
        }
        printf("%s: видео %.3f с, звук %.3f с, нехватка звука %.3f с\n",
               argv[i], ticks / 30.0, samples / 44100.0, lag);
        if (!ticks || lag > 0.15 || fabs(ticks / 30.0 - samples / 44100.0) > 0.5) errors++;
        movie_close();
    }
    return errors || argc < 2;
}
