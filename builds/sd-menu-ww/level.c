/* SPDX-License-Identifier: GPL-3.0-or-later */
#include "z50_text.h"

/* A static display check. Draw grey steps and primary ramps in the OSD. */
int level_main(const app_api_t *api, uint32_t argc, const char *argv) {
    (void)argc; (void)argv;
    z50_osd_save_t k; k.copy=0;
    int32_t ids[UI_TASK_COUNT];
    api->tk_dly_tsk(100);
    ui_suspend(ids);
    int rc = -1;
    if (z50_osd(api, &k.s) && k.s.w >= 720 && k.s.h >= 480) {
        z50_osd_save(api, &k);
        if (k.copy) {
            for (unsigned y=0; y<480; ++y) {
                uint32_t *p = (void *)(k.s.color+y*k.s.color_stride);
                unsigned band = y / 120;
                for (unsigned x=0; x<360; ++x) {
                    uint8_t v = (x/24)*255/14;
                    p[x] = z50_yuv_pair(band<2?v:0, !band||band==2?v:0, !band||band==3?v:0);
                    k.s.alpha[y*k.s.alpha_stride+2*x]=k.s.alpha[y*k.s.alpha_stride+2*x+1]=255;
                }
            }
            text_line(&k.s, 1, 13, "RGB LEVELS     MENU / BACK", 27,
                      z50_yuv_pair(255,255,255), z50_yuv_pair(15,15,15));
            z50_osd_flush(api,&k.s);
            for (unsigned i=0; i<1500 && !*api->stop_request && !(z50_keys(api)&Z50_MENU); ++i)
                api->tk_dly_tsk(20);
            z50_osd_restore(api,&k);
            rc=0;
        }
    }
    ui_resume(ids);
    return rc;
}
