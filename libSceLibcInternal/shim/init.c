/* SPDX-License-Identifier: GPL-3.0-or-later */

#include <stddef.h>

extern int __isthreaded;
extern void (*__init_array_start[])(void) __attribute__((weak));
extern void (*__init_array_end[])(void) __attribute__((weak));

int _thread_autoinit_dummy_decl;

int
_init(void)
{
	__isthreaded = 1;
	for (void (**entry)(void) = __init_array_start; entry != NULL && entry < __init_array_end; entry++)
		(*entry)();
	return 0;
}
