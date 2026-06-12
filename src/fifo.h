#ifndef FIFO_H
#define FIFO_H

#include <linux/kfifo.h>

#define KERNEL_FIFO_NAME "kernel_fifo"

#define FIFO_OK 0       /* Операция успешна   */
#define FIFO_EMPTY -1   /* Очередь пуста      */
#define FIFO_FULL -2    /* Очередь полна      */
#define FIFO_NOMEM -3   /* Нет памяти         */
#define FIFO_INVALID -4 /* Неверный параметр  */

struct fifo_device {
  struct kfifo queue; /* встроенный байтовый kfifo */
  int max_size;       /* запрошенное число элементов */
};

struct fifo_entry {
  int data;
};

extern struct fifo_device g_fifo;

int fifo_init(int size);     /* kfifo_alloc; 0 | FIFO_NOMEM | FIFO_INVALID */
int fifo_enqueue(int value); /* 0 | FIFO_FULL                             */
int fifo_dequeue(int *out);  /* 0 | FIFO_EMPTY | FIFO_INVALID             */
int fifo_peek(int *out);     /* 0 | FIFO_EMPTY | FIFO_INVALID             */
int fifo_is_empty(void);     /* 1 пусто / 0 нет                           */
int fifo_is_full(void);      /* 1 полна / 0 нет                           */
int fifo_size(void);         /* число элементов                          */
int fifo_available(void);    /* число свободных ячеек                     */
void fifo_clear(void);       /* kfifo_reset                               */
void fifo_destroy(void);     /* kfifo_free — звать в module_exit          */

#endif /* FIFO_H */
