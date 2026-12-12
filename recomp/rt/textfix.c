/* textfix.c — --fix-text: the Spanish texts the European disc left in English,
 * German or Italian, translated. The table (textfix_es.h) is written by
 * recomp/tools/textfix_es.py; each entry replaces one string or talk table in
 * place, only where the disc still holds the original bytes. */
#include "iop.h"

typedef struct { const char *path; u32 offset, size, hash; const char *data; u32 len; } TextFix;
static const TextFix fixes_es[] = {
#include "textfix_es.h"
};
static int enabled;

void textfix_enable(int on) { enabled = on; }

void textfix_apply(void) {
    if (!enabled || ror_game.ntsc) return;
    unsigned done = 0, n = sizeof fixes_es / sizeof *fixes_es;
    for (unsigned i = 0; i < n; i++) {
        const TextFix *f = &fixes_es[i];
        if (iso_patch(f->path, f->offset, f->size, f->hash, f->data, f->len)) done++;
        else rt_log("[textfix] %s +0x%x: not the expected bytes, left alone\n", f->path, f->offset);
    }
    rt_log("[textfix] Spanish texts: %u of %u replaced\n", done, n);
}
