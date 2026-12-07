#ifndef ROR_AUTOSAVE_H
#define ROR_AUTOSAVE_H
#include "cpu.h"

typedef enum {
    AUTOSAVE_SLOT_UNAVAILABLE,
    AUTOSAVE_SLOT_EMPTY,
    AUTOSAVE_SLOT_OWNED
} AutosaveSlotState;

/* A disc adapter must reserve a dedicated slot, distinguish it from manual
 * saves using the game's format and confine all writes to that slot. Its
 * backup must finish before save() is called. save() returns after completion. */
typedef struct {
    u32 slot;
    void (*guest_entry)(Ctx *ctx, int entering);
    AutosaveSlotState (*slot_state)(u32 slot);
    int (*backup)(void);
    int (*save)(Ctx *ctx, u32 slot);
} AutosaveAdapter;

void autosave_configure(int enabled, const AutosaveAdapter *adapter);
/* Nonzero monotonically increasing entry IDs come from the disc adapter,
 * which calls control only from verified gameplay on the supplied context. */
void autosave_enter(u64 entry, Ctx *control_ctx);
void autosave_cancel(u64 entry);
void autosave_control(u64 entry, Ctx *ctx);
#endif
