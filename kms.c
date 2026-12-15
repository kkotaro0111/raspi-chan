// Display a private RGB565 buffer on the already active HDMI output.
#include <xf86drm.h>
#include <xf86drmMode.h>
#include <sys/mman.h>
#include <stdio.h>
#include <string.h>

static drmModeCrtcPtr saved;
static uint32_t connector, handle, pitch, frame;
static uint64_t size;
static unsigned char *pixels;
static int active;

int prepare(int fd, uint32_t id) {
    if (!drmIsMaster(fd)) return -1;
    connector = id;
    drmModeConnectorPtr out = drmModeGetConnectorCurrent(fd,id);
    if (!out) return -2;
    drmModeEncoderPtr enc = drmModeGetEncoder(fd,out->encoder_id);
    drmModeFreeConnector(out);
    if (!enc) return -3;
    saved = drmModeGetCrtc(fd,enc->crtc_id);
    drmModeFreeEncoder(enc);
    if (!saved || !saved->mode_valid || !saved->buffer_id ||
        saved->width != 1280 || saved->height != 720) return -4;
    if (drmModeCreateDumbBuffer(fd,1280,720,16,0,&handle,&pitch,&size)) return -5;
    if (pitch < 2560 || size < 720ULL*pitch) return -6;
    if (drmModeAddFB(fd,1280,720,16,16,pitch,handle,&frame)) return -7;
    uint64_t offset;
    if (drmModeMapDumbBuffer(fd,handle,&offset)) return -8;
    pixels = mmap(NULL,size,PROT_READ|PROT_WRITE,MAP_SHARED,fd,offset);
    return pixels == MAP_FAILED ? -9 : 0;
}

int present(int fd, const char *data) {
    for (int y=0; y<720; ++y) memcpy(pixels+y*pitch,data+y*2560,2560);
    if (!active) {
        if (drmModeSetCrtc(fd,saved->crtc_id,frame,0,0,&connector,1,&saved->mode)) return -1;
        active = 1;
    }
    drmModeCrtcPtr current = drmModeGetCrtc(fd,saved->crtc_id);
    int ok = current && current->buffer_id == frame;
    if (current) drmModeFreeCrtc(current);
    return ok ? 0 : -2;
}

int restore(int fd) {
    int result = 0;
    if (active) {
        result = drmModeSetCrtc(fd,saved->crtc_id,saved->buffer_id,saved->x,saved->y,
                                &connector,1,&saved->mode);
        active = 0;
    }
    if (pixels && pixels != MAP_FAILED) munmap(pixels,size);
    if (frame) drmModeRmFB(fd,frame);
    if (handle) drmModeDestroyDumbBuffer(fd,handle);
    if (saved) drmModeFreeCrtc(saved);
    pixels = NULL; saved = NULL; frame = handle = 0;
    return result;
}
