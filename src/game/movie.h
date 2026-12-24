#pragma once
#include <stdint.h>

int movie_open(const char *path);
int movie_update(double seconds);
void movie_close(void);
const uint8_t *movie_pixels(void);

void ds_track_write(const float *lr, int frames);
void ds_track_clear(void);
void ds_track_pause(int on);
void ds_track_volume(int hundredths);
