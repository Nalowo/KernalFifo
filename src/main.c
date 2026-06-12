#include <linux/init.h>
#include <linux/kernel.h>
#include <linux/module.h>
#include <linux/moduleparam.h>

#include "fifo.h"

static int max_size = 100;
module_param(max_size, int, 0444);
MODULE_PARM_DESC(max_size, "FIFO capacity in elements (default 100)");

static int __init kernel_fifo_init(void) {
  int ret = fifo_init(max_size);
  if (ret) {
    pr_err("%s: не удалось инициализировать FIFO: %d\n", KERNEL_FIFO_NAME, ret);
    return -ENOMEM;
  }

  pr_info("%s: модуль загружен (ёмкость %d элементов)\n", KERNEL_FIFO_NAME,
          max_size);
  return 0;
}

static void __exit kernel_fifo_exit(void) {
  fifo_destroy();
  pr_info("%s: модуль выгружен\n", KERNEL_FIFO_NAME);
}

module_init(kernel_fifo_init);
module_exit(kernel_fifo_exit);

MODULE_LICENSE("GPL");
MODULE_AUTHOR("Vlad");
MODULE_DESCRIPTION("FIFO на kfifo с управлением через module_param_cb");
MODULE_VERSION("1.0");
