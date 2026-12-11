/* SPDX-License-Identifier: GPL-3.0-or-later */

#include <errno.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <syslog.h>
#include <unistd.h>

static const char *log_ident;
static int log_options;
static int log_mask = 0xFF;

void
openlog(const char *ident, int options, int facility)
{
	(void)facility;
	log_ident = ident;
	log_options = options;
}

void
closelog(void)
{
	log_ident = NULL;
	log_options = 0;
}

int
setlogmask(int mask)
{
	int previous = log_mask;
	if (mask != 0)
		log_mask = mask;
	return (previous);
}

void
vsyslog(int priority, const char *format, va_list arguments)
{
	if ((LOG_MASK(LOG_PRI(priority)) & log_mask) == 0)
		return;

	int saved = errno;
	char expanded[1024];
	size_t length = 0;
	for (const char *cursor = format; *cursor != '\0' && length + 1 < sizeof(expanded); cursor++) {
		if (cursor[0] == '%' && cursor[1] == 'm') {
			length += strlcpy(expanded + length, strerror(saved), sizeof(expanded) - length);
			if (length >= sizeof(expanded))
				length = sizeof(expanded) - 1;
			cursor++;
		} else {
			expanded[length++] = *cursor;
		}
	}
	expanded[length] = '\0';

	char message[2048];
	const char *ident = log_ident != NULL ? log_ident : getprogname();
	int prefix = (log_options & LOG_PID) != 0
	    ? snprintf(message, sizeof(message), "%s[%d]: ", ident, getpid())
	    : snprintf(message, sizeof(message), "%s: ", ident);
	if (prefix < 0 || (size_t)prefix >= sizeof(message))
		prefix = 0;
	int body = vsnprintf(message + prefix, sizeof(message) - (size_t)prefix - 1, expanded, arguments);
	size_t total = (size_t)prefix + (body < 0 ? 0 : (size_t)body);
	if (total > sizeof(message) - 2)
		total = sizeof(message) - 2;
	if (total == 0 || message[total - 1] != '\n')
		message[total++] = '\n';
	(void)write(STDERR_FILENO, message, total);
	errno = saved;
}

void
syslog(int priority, const char *format, ...)
{
	va_list arguments;
	va_start(arguments, format);
	vsyslog(priority, format, arguments);
	va_end(arguments);
}
