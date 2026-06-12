#include <linux/kernel.h>
#include <linux/module.h>
#include <linux/moduleparam.h>
#include <linux/sysfs.h>

#include "fifo.h"

static int param_set_enqueue(const char *val, const struct kernel_param *kp) {
  int value, ret;

  if (kstrtoint(val, 10, &value))
    return -EINVAL;

  ret = fifo_enqueue(value);
  if (ret == FIFO_FULL)
    return -ENOSPC;
  return 0;
}

static int param_get_dequeue(char *buf, const struct kernel_param *kp) {
  int value;

  if (fifo_dequeue(&value) == FIFO_EMPTY)
    return sysfs_emit(buf, "queue is empty\n");
  return sysfs_emit(buf, "%d\n", value);
}

static int param_get_peek(char *buf, const struct kernel_param *kp) {
  int value;

  if (fifo_peek(&value) == FIFO_EMPTY)
    return sysfs_emit(buf, "queue is empty\n");
  return sysfs_emit(buf, "%d\n", value);
}

static int param_get_size(char *buf, const struct kernel_param *kp) {
  return sysfs_emit(buf, "%d\n", fifo_size());
}

static int param_get_available(char *buf, const struct kernel_param *kp) {
  return sysfs_emit(buf, "%d\n", fifo_available());
}

static int param_get_is_empty(char *buf, const struct kernel_param *kp) {
  return sysfs_emit(buf, "%d\n", fifo_is_empty());
}

static int param_get_is_full(char *buf, const struct kernel_param *kp) {
  return sysfs_emit(buf, "%d\n", fifo_is_full());
}

static int param_set_clear(const char *val, const struct kernel_param *kp) {
  fifo_clear();
  return 0;
}

static const struct kernel_param_ops enqueue_ops = {.set = param_set_enqueue};
static const struct kernel_param_ops dequeue_ops = {.get = param_get_dequeue};
static const struct kernel_param_ops peek_ops = {.get = param_get_peek};
static const struct kernel_param_ops size_ops = {.get = param_get_size};
static const struct kernel_param_ops available_ops = {.get =
                                                          param_get_available};
static const struct kernel_param_ops is_empty_ops = {.get = param_get_is_empty};
static const struct kernel_param_ops is_full_ops = {.get = param_get_is_full};
static const struct kernel_param_ops clear_ops = {.set = param_set_clear};

module_param_cb(enqueue, &enqueue_ops, NULL, 0200);
MODULE_PARM_DESC(enqueue, "Add an element to the queue");
module_param_cb(dequeue, &dequeue_ops, NULL, 0400);
MODULE_PARM_DESC(dequeue, "Remove and return front element");
module_param_cb(peek, &peek_ops, NULL, 0400);
MODULE_PARM_DESC(peek, "Return front element without removing");
module_param_cb(size, &size_ops, NULL, 0400);
MODULE_PARM_DESC(size, "Current number of elements");
module_param_cb(available, &available_ops, NULL, 0400);
MODULE_PARM_DESC(available, "Free slots in the queue");
module_param_cb(is_empty, &is_empty_ops, NULL, 0400);
MODULE_PARM_DESC(is_empty, "1 if empty, 0 otherwise");
module_param_cb(is_full, &is_full_ops, NULL, 0400);
MODULE_PARM_DESC(is_full, "1 if full, 0 otherwise");
module_param_cb(clear, &clear_ops, NULL, 0200);
MODULE_PARM_DESC(clear, "Write any value to clear the queue");
