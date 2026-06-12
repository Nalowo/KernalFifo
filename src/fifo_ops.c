#include <linux/kfifo.h>
#include <linux/slab.h>

#include "fifo.h"

struct fifo_device g_fifo;

int fifo_init(int size) {
  if (size <= 0)
    return FIFO_INVALID;

  int ret = kfifo_alloc(&g_fifo.queue, size * sizeof(int), GFP_KERNEL);
  if (ret)
    return FIFO_NOMEM;
  g_fifo.max_size = size;
  return FIFO_OK;
}

void fifo_destroy(void) { kfifo_free(&g_fifo.queue); }

int fifo_enqueue(int value) {
  if (kfifo_is_full(&g_fifo.queue))
    return FIFO_FULL;
  if (kfifo_in(&g_fifo.queue, &value, sizeof(value)) != sizeof(value))
    return FIFO_FULL;
  return FIFO_OK;
}

int fifo_dequeue(int *out) {
  if (!out)
    return FIFO_INVALID;

  if (kfifo_is_empty(&g_fifo.queue))
    return FIFO_EMPTY;
  if (kfifo_out(&g_fifo.queue, out, sizeof(*out)) != sizeof(*out))
    return FIFO_EMPTY;
  return FIFO_OK;
}

int fifo_peek(int *out) {
  if (!out)
    return FIFO_INVALID;

  if (kfifo_is_empty(&g_fifo.queue))
    return FIFO_EMPTY;
  if (kfifo_out_peek(&g_fifo.queue, out, sizeof(*out)) != sizeof(*out))
    return FIFO_EMPTY;
  return FIFO_OK;
}

int fifo_is_empty(void) { return kfifo_is_empty(&g_fifo.queue) ? 1 : 0; }

int fifo_is_full(void) { return kfifo_is_full(&g_fifo.queue) ? 1 : 0; }

int fifo_size(void) { return kfifo_len(&g_fifo.queue) / sizeof(int); }

int fifo_available(void) { return kfifo_avail(&g_fifo.queue) / sizeof(int); }

void fifo_clear(void) { kfifo_reset(&g_fifo.queue); }
