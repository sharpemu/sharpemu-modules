/* SPDX-License-Identifier: GPL-3.0-or-later */

#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>

int __use_xprintf = -1;

int
__xvprintf(FILE *fp, const char *fmt, va_list ap)
{
	(void)fp;
	(void)fmt;
	(void)ap;
	abort();
}
