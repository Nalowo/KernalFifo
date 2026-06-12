#include <linux/kfifo.h>
#include <linux/slab.h>

#include "fifo.h"

struct fifo_device g_fifo;

int fifo_init(int size) {
  if (size <= 0)
    return FIFO_INVALID;

  return FIFO_NOMEM;
}

void fifo_destroy(void) {
  kfifo_free(&g_fifo.queue);
}

int fifo_enqueue(int value) {
  (void)value;
  return FIFO_FULL;
}

int fifo_dequeue(int *out) {
  if (!out)
    return FIFO_INVALID;
  return FIFO_EMPTY;
}

int fifo_peek(int *out) {
  if (!out)
    return FIFO_INVALID;
  return FIFO_EMPTY;
}

int fifo_is_empty(void) { return kfifo_is_empty(&g_fifo.queue) ? 1 : 0; }

int fifo_is_full(void) { return kfifo_is_full(&g_fifo.queue) ? 1 : 0; }

int fifo_size(void) {
  return 0;
}

int fifo_available(void) {
  return 0;
}

void fifo_clear(void) { kfifo_reset(&g_fifo.queue); }
