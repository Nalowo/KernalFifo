KDIR ?= /lib/modules/$(shell uname -r)/build
PWD  := $(shell pwd)
BUILD := $(abspath build)

all:
	$(MAKE) -C $(KDIR) M=$(PWD) MO=$(BUILD) modules

clean:
	$(MAKE) -C $(KDIR) M=$(PWD) MO=$(BUILD) clean

load: all
	sudo insmod $(BUILD)/kernel_fifo.ko max_size=100

unload:
	sudo rmmod kernel_fifo

format:
	clang-format -i $(PWD)/src/*

check:
	sudo python3 check.py --ko ./build/kernel_fifo.ko

.PHONY: all clean load unload format
