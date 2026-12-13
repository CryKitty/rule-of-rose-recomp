/* iso.c — read-only access to the game disc image (ISO9660, 2048-byte
 * sectors). */
#include <ctype.h>
#include <pthread.h>
#include "iop.h"
#include "plat.h"

static FILE *iso;
static int stall_trace;
u64 iso_stall_read_ns;
static u32 root_lba, root_size;

/* Two bounded windows with a separate file cursor. The worker publishes
 * only completed host reads. EE memory and RPC state belong to the game
 * thread, which falls back to the original read on a cache miss. */
#define SECTOR_BYTES 2048u
#define AHEAD_SECTORS 4096u
#define DEMAND_SECTORS 2048u
static int want_ahead = 1;
static FILE *ahead_file;
static pthread_t ahead_thread;
static pthread_mutex_t ahead_lock = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t ahead_work = PTHREAD_COND_INITIALIZER;
static struct {
    u8 *data;
    u64 first, count;
} ahead_window[2];
static u64 ahead_next, ahead_inflight;
static int ahead_pending, ahead_busy, ahead_stop, ahead_slot;
static u64 ahead_hits, ahead_misses, ahead_saved, demand_saved, seek_hints;
static u8 *demand_data;              /* game-thread only, most recent fallback tail */
static u64 demand_first, demand_count;

void iso_read_ahead(int enabled) { want_ahead = enabled; }

static void *ahead_run(void *unused) {
    (void)unused;
    pthread_mutex_lock(&ahead_lock);
    while (!ahead_stop) {
        if (!ahead_pending) {
            pthread_cond_wait(&ahead_work, &ahead_lock);
            continue;
        }
        u64 first = ahead_next;
        int slot = ahead_slot;
        ahead_slot ^= 1;
        ahead_pending = 0;
        ahead_busy = 1;
        ahead_inflight = first;
        ahead_window[slot].count = 0;
        pthread_mutex_unlock(&ahead_lock);

        size_t got = 0;
        if (plat_fseek64(ahead_file, first * SECTOR_BYTES) == 0)
            got = fread(ahead_window[slot].data, SECTOR_BYTES, AHEAD_SECTORS, ahead_file);

        pthread_mutex_lock(&ahead_lock);
        ahead_window[slot].first = first;
        ahead_window[slot].count = got;
        ahead_busy = 0;
    }
    pthread_mutex_unlock(&ahead_lock);
    return NULL;
}

static void ahead_close(void) {
    if (!ahead_file) return;
    pthread_mutex_lock(&ahead_lock);
    ahead_stop = 1;
    pthread_cond_signal(&ahead_work);
    pthread_mutex_unlock(&ahead_lock);
    pthread_join(ahead_thread, NULL);
    fclose(ahead_file);
    ahead_file = NULL;
    free(demand_data);
    demand_data = NULL;
    demand_count = 0;
    for (int i = 0; i < 2; i++) {
        free(ahead_window[i].data);
        ahead_window[i].data = NULL;
        ahead_window[i].count = 0;
    }
}

static void ahead_open(const char *path) {
    static int cleanup_registered;
    if (!want_ahead) return;
    ahead_file = plat_fopen(path, "rb");
    if (!ahead_file) return;
    for (int i = 0; i < 2; i++)
        ahead_window[i].data = malloc((size_t)AHEAD_SECTORS * SECTOR_BYTES);
    ahead_stop = ahead_pending = ahead_busy = ahead_slot = 0;
    ahead_hits = ahead_misses = ahead_saved = demand_saved = seek_hints = 0;
    if (!ahead_window[0].data || !ahead_window[1].data ||
        pthread_create(&ahead_thread, NULL, ahead_run, NULL) != 0) {
        fclose(ahead_file);
        ahead_file = NULL;
        free(ahead_window[0].data);
        free(ahead_window[1].data);
        return;
    }
    demand_data = malloc((size_t)DEMAND_SECTORS * SECTOR_BYTES);
    if (!cleanup_registered && atexit(ahead_close) == 0) cleanup_registered = 1;
}

/* Called with the worker lock held. A seek replaces an older queued hint
 * when the requested start is outside both ready and in-flight windows. */
static void ahead_schedule(u64 next) {
    if (ahead_busy && ahead_inflight <= next && next < ahead_inflight + AHEAD_SECTORS) return;
    ahead_next = next;
    ahead_pending = 1;
    pthread_cond_signal(&ahead_work);
}

void iso_read_ahead_seek(u32 lsn) {
    if (!ahead_file) return;
    pthread_mutex_lock(&ahead_lock);
    int ready = 0;
    for (int i = 0; i < 2; i++)
        if (lsn >= ahead_window[i].first && lsn < ahead_window[i].first + ahead_window[i].count)
            ready = 1;
    if (!ready) ahead_schedule(lsn);
    seek_hints++;
    pthread_mutex_unlock(&ahead_lock);
}

/* Copy any cached prefix and ask for a window beyond this request. Keep
 * the current window when possible and avoid submitting duplicate work. */
static u32 ahead_read(u32 lsn, u32 count, u8 *dst) {
    if (!ahead_file || !count) return 0;
    u64 end = (u64)lsn + count;
    u64 next = end;
    u32 cached = 0;
    pthread_mutex_lock(&ahead_lock);
    for (int i = 0; i < 3 && cached < count; i++) {
        u64 at = (u64)lsn + cached;
        if (at >= demand_first && at < demand_first + demand_count) {
            u64 limit = demand_first + demand_count;
            u64 n = (limit < end ? limit : end) - at;
            memcpy(dst + (size_t)cached * SECTOR_BYTES,
                   demand_data + (size_t)(at - demand_first) * SECTOR_BYTES,
                   (size_t)n * SECTOR_BYTES);
            cached += (u32)n;
            demand_saved += n;
            continue;
        }
        for (int slot = 0; slot < 2; slot++) {
            u64 first = ahead_window[slot].first;
            u64 limit = first + ahead_window[slot].count;
            if (at < first || at >= limit) continue;
            u64 n = (limit < end ? limit : end) - at;
            memcpy(dst + (size_t)cached * SECTOR_BYTES,
                   ahead_window[slot].data + (size_t)(at - first) * SECTOR_BYTES,
                   (size_t)n * SECTOR_BYTES);
            cached += (u32)n;
            break;
        }
    }
    for (int i = 0; i < 2; i++) {
        for (int slot = 0; slot < 2; slot++) {
            u64 first = ahead_window[slot].first;
            u64 limit = first + ahead_window[slot].count;
            if (next >= first && next < limit) next = limit;
        }
    }
    if (next - end < AHEAD_SECTORS / 2) ahead_schedule(next);
    pthread_mutex_unlock(&ahead_lock);
    ahead_hits += cached == count;
    ahead_misses += cached != count;
    ahead_saved += cached;
    if (stall_trace && ((ahead_hits + ahead_misses) % 128 == 0 || (count >= 256 && cached))) {
        rt_log("[cdvd-ahead] tick=%llu lsn=%u sectors=%u cached=%u | hits=%llu fallback=%llu cached-sectors=%llu demand-sectors=%llu seek-hints=%llu\n",
               (unsigned long long)g_now, lsn, count, cached, (unsigned long long)ahead_hits,
               (unsigned long long)ahead_misses, (unsigned long long)ahead_saved,
               (unsigned long long)demand_saved, (unsigned long long)seek_hints);
    }
    return cached;
}

int iso_open(const char *path) {
    const char *trace = getenv("ROR_STALLTRACE");
    stall_trace = trace && atoi(trace) > 0;
    ahead_close();
    if (iso) { fclose(iso); iso = 0; }
    iso = plat_fopen(path, "rb");
    if (!iso) return 0;
    u8 pvd[2048];
    if (!iso_read(16, 1, pvd, ISO_READ_BOOT) || memcmp(pvd + 1, "CD001", 5) != 0) { fclose(iso); iso = 0; return 0; }
    root_lba = rd32(pvd + 156 + 2);
    root_size = rd32(pvd + 156 + 10);
    ahead_open(path);
    return 1;
}

/* Sectors with changed contents (iso_patch), laid over every read. */
static struct { u32 lsn; u8 *data; } *overlay;
static u32 n_overlay;

static int iso_read_disc(u32 lsn, u32 count, void *dst, IsoReadSource source);

int iso_read(u32 lsn, u32 count, void *dst, IsoReadSource source) {
    int ok = iso_read_disc(lsn, count, dst, source);
    if (ok)
        for (u32 i = 0; i < n_overlay; i++)
            if (overlay[i].lsn - lsn < count) memcpy((u8 *)dst + (size_t)(overlay[i].lsn - lsn) * SECTOR_BYTES, overlay[i].data, SECTOR_BYTES);
    return ok;
}

static u8 *overlay_sector(u32 lsn) {
    for (u32 i = 0; i < n_overlay; i++) if (overlay[i].lsn == lsn) return overlay[i].data;
    u8 *d = malloc(SECTOR_BYTES);
    if (!d || !iso_read_disc(lsn, 1, d, ISO_READ_BOOT)) { free(d); return 0; }
    void *grown = realloc(overlay, (n_overlay + 1) * sizeof *overlay);
    if (!grown) { free(d); return 0; }
    overlay = grown;
    overlay[n_overlay].lsn = lsn; overlay[n_overlay].data = d;
    return overlay[n_overlay++].data;
}

/* Replace `size` bytes at `offset` of a disc file with `len` bytes of `data`
 * and zeros, if the bytes there still hash (FNV-1a) to `hash`. 1 = done. */
int iso_patch(const char *path, u32 offset, u32 size, u32 hash, const void *data, u32 len) {
    u32 lsn, fsize;
    if (len > size || !iso_find(path, &lsn, &fsize) || offset > fsize || size > fsize - offset) return 0;
    u32 first = offset / SECTOR_BYTES, last = (offset + size - 1) / SECTOR_BYTES;
    u8 *buf = malloc((size_t)(last - first + 1) * SECTOR_BYTES);
    if (!buf) return 0;
    for (u32 s = first; s <= last; s++) {
        const u8 *d = overlay_sector(lsn + s);
        if (!d) { free(buf); return 0; }
        memcpy(buf + (size_t)(s - first) * SECTOR_BYTES, d, SECTOR_BYTES);
    }
    u8 *at = buf + offset % SECTOR_BYTES;
    u32 h = 0x811C9DC5u;
    for (u32 i = 0; i < size; i++) h = (h ^ at[i]) * 0x01000193u;
    int ok = h == hash;
    if (ok) {
        memcpy(at, data, len);
        memset(at + len, 0, size - len);
        for (u32 s = first; s <= last; s++) memcpy(overlay_sector(lsn + s), buf + (size_t)(s - first) * SECTOR_BYTES, SECTOR_BYTES);
    }
    free(buf);
    return ok;
}

static int iso_read_disc(u32 lsn, u32 count, void *dst, IsoReadSource source) {
    if (!iso) return 0;
    if (source == ISO_READ_CDVD && count) {
        u32 cached = ahead_read(lsn, count, dst);
        if (cached == count) return 1;
        /* A short cache window leaves the remaining sectors to the normal read. */
        if (cached) {
            dst = (u8 *)dst + (size_t)cached * SECTOR_BYTES;
            lsn += cached;
            count -= cached;
        }
    }
    u64 started = stall_trace ? plat_time_ns() : 0;
    u64 cpu_start = started ? plat_thread_cpu_ns() : 0;
    int seek = plat_fseek64(iso, (u64)lsn * 2048);
    u64 sought = started ? plat_time_ns() : 0;
    size_t got = seek == 0 ? fread(dst, 2048, count, iso) : 0;
    if (started) {
        u64 done = plat_time_ns();
        iso_stall_read_ns += done - started;
        if (done - started >= 8000000ull) {
            static const char *const names[] = {
                [ISO_READ_BOOT] = "boot", [ISO_READ_DIRECTORY] = "directory",
                [ISO_READ_CDVD] = "cdvd", [ISO_READ_FILEIO] = "fileio"
            };
            u64 cpu = plat_thread_cpu_ns() - cpu_start;
            rt_log("[iso-stall] tick=%llu source=%s lsn=%u sectors=%u read=%zu seek-result=%d"
                   " | seek %.2f read %.2f thread-cpu %.2f ms\n",
                   (unsigned long long)g_now, names[source], lsn, count, got, seek,
                   (sought - started) / 1e6, (done - sought) / 1e6, cpu / 1e6);
        }
    }
    if (seek != 0) return 0;
    if (source == ISO_READ_CDVD && demand_data && got) {
        size_t keep = got < DEMAND_SECTORS ? got : DEMAND_SECTORS;
        size_t offset = got - keep;
        memcpy(demand_data, (const u8 *)dst + offset * SECTOR_BYTES, keep * SECTOR_BYTES);
        demand_first = (u64)lsn + offset;
        demand_count = keep;
    }
    if (got < count) memset((u8 *)dst + got * 2048, 0, (count - got) * 2048);   /* past end: zeros */
    return 1;
}

/* Compare a path component with a directory entry name, ignoring case and
 * the ";1" version suffix on either side. */
static int name_eq(const char *want, size_t wn, const u8 *have, size_t hn) {
    while (wn && (want[wn - 1] == '1' || want[wn - 1] == ';') && memchr(want, ';', wn)) { if (want[wn - 1] == ';') { wn--; break; } wn--; }
    const u8 *semi = memchr(have, ';', hn);
    if (semi) hn = (size_t)(semi - have);
    if (hn && have[hn - 1] == '.') hn--;
    if (wn && want[wn - 1] == '.') wn--;
    if (wn != hn) return 0;
    for (size_t i = 0; i < wn; i++) if (toupper((u8)want[i]) != toupper(have[i])) return 0;
    return 1;
}

/* Look up a file by path ("\DIR\FILE.EXT;1", '/' also accepted). */
int iso_find(const char *path, u32 *lsn, u32 *size) {
    if (!iso) return 0;
    u32 dir_lba = root_lba, dir_size = root_size;
    const char *p = path;
    for (;;) {
        while (*p == '\\' || *p == '/') p++;
        if (!*p) return 0;
        const char *e = p;
        while (*e && *e != '\\' && *e != '/') e++;
        int last = (*e == 0);
        u8 *dir = malloc(dir_size + 2048);
        iso_read(dir_lba, (dir_size + 2047) / 2048, dir, ISO_READ_DIRECTORY);
        int found = 0;
        for (u32 off = 0; off < dir_size;) {
            u8 len = dir[off];
            if (len == 0) { off = (off + 2048) & ~2047u; continue; }   /* next sector */
            const u8 *r = dir + off;
            int is_dir = (r[25] & 2) != 0;
            if (r[32] && !(r[32] == 1 && r[33] <= 1) && name_eq(p, (size_t)(e - p), r + 33, r[32]) && is_dir == !last) {
                if (last) { *lsn = rd32(r + 2); *size = rd32(r + 10); free(dir); return 1; }
                dir_lba = rd32(r + 2); dir_size = rd32(r + 10);
                found = 1;
                break;
            }
            off += len;
        }
        free(dir);
        if (!found) return 0;
        p = e;
    }
}
