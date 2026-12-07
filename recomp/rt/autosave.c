#include "autosave.h"
#include "rt.h"
#include "plat.h"

static const AutosaveAdapter *disc;
static Ctx *owner;
static u64 latest, pending;
static int writing;

void autosave_configure(int enabled, const AutosaveAdapter *adapter) {
    if (writing) return;
    disc = NULL;
    owner = NULL;
    latest = pending = 0;
    if (!enabled) return;
    if (adapter && adapter->guest_entry && adapter->slot_state && adapter->backup && adapter->save)
        disc = adapter;
    else
        rt_log("[autosave] no verified adapter for %s\n", ror_game.serial);
}

void autosave_guest_entry(Ctx *ctx, int entering) {
    if (disc && !writing) disc->guest_entry(ctx, entering);
}

void autosave_enter(u64 entry, Ctx *control_ctx) {
    if (!disc || writing || entry <= latest || !control_ctx) return;
    latest = pending = entry;
    owner = control_ctx;
}

void autosave_cancel(u64 entry) {
    if (pending == entry) pending = 0;
}

static int dedicated_slot(void) {
    AutosaveSlotState state = disc->slot_state(disc->slot);
    return state == AUTOSAVE_SLOT_EMPTY || state == AUTOSAVE_SLOT_OWNED;
}

void autosave_control(u64 entry, Ctx *ctx) {
    if (!disc || writing || !pending || pending != entry || ctx != owner) return;
    pending = 0;
    if (plat_getenv("ROR_NO_MC")) return;
    writing = 1;
    if (!dedicated_slot())
        rt_log("[autosave] skipped entry %llu: dedicated slot unavailable\n", (unsigned long long)entry);
    else if (!disc->backup())
        rt_log("[autosave] skipped entry %llu: backup failed\n", (unsigned long long)entry);
    else if (dedicated_slot())
        rt_log("[autosave] entry %llu slot %u: %s\n", (unsigned long long)entry, disc->slot,
               disc->save(ctx, disc->slot) ? "saved" : "save failed");
    else
        rt_log("[autosave] skipped entry %llu: slot changed during backup\n", (unsigned long long)entry);
    writing = 0;
}
