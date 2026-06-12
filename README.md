# FIFO-очередь на встроенном `kfifo` с управлением через `module_param_cb`

## Структура

    KernalFifo/
    ├── Makefile          # запуск сборки
    ├── Kbuild            # состав модуля
    ├── Build             # файлы сборки и собранный модуль kernel_fifo.ko
    ├── check.py          # скрипт тестирования модуля
    └── src/
        ├── main.c        # module_init/exit, параметр max_size
        ├── params.c      # module_param_cb: set/get всех параметров (готово)
        ├── fifo_ops.c    # обёртки над kfifo (ТУТ твои TODO)
        └── fifo.h        # структуры, коды возврата, прототипы

## Цели make
    make                 # сборка в -> build/kernel_stack.ko
    make clean           # очистка файлов сборки
    make load            # загрузка модуля в ядро
    make unload          # выгрузка модуля из ядра
    make check           # запуск скрипта тестирования модуля
    make format          # запуск форматирования иходного кода

## Сборка и проверка

    make
    sudo insmod kernel_fifo.ko max_size=100

    echo 10 > /sys/module/kernel_fifo/parameters/enqueue
    echo 20 > /sys/module/kernel_fifo/parameters/enqueue
    cat /sys/module/kernel_fifo/parameters/size       # 2
    cat /sys/module/kernel_fifo/parameters/peek       # 10
    cat /sys/module/kernel_fifo/parameters/dequeue    # 10
    cat /sys/module/kernel_fifo/parameters/available  # свободные ячейки
    cat /sys/module/kernel_fifo/parameters/is_empty   # 0
    echo 1 > /sys/module/kernel_fifo/parameters/clear
    sudo rmmod kernel_fifo
    dmesg | tail
