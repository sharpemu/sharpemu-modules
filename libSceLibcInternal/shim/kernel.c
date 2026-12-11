/* SPDX-License-Identifier: GPL-3.0-or-later */

#include <sys/types.h>
#include <link.h>
#include <signal.h>

int _sigaction(int, const struct sigaction *, struct sigaction *);
int _sigprocmask(int, const sigset_t *, sigset_t *);

int
__sys_sigaction(int signal, const struct sigaction *action, struct sigaction *previous)
{
	return _sigaction(signal, action, previous);
}

int
__sys_sigprocmask(int how, const sigset_t *set, sigset_t *previous)
{
	return _sigprocmask(how, set, previous);
}

int
_rtld_addr_phdr(const void *address, struct dl_phdr_info *info)
{
	(void)address;
	(void)info;
	return 0;
}

void
__cxa_thread_call_dtors(void)
{
}

__attribute__((visibility("hidden"))) int
__libc_sigaction(int signal, const struct sigaction *action, struct sigaction *previous)
{
	return _sigaction(signal, action, previous);
}

__attribute__((visibility("hidden"))) int
__libc_sigprocmask(int how, const sigset_t *set, sigset_t *previous)
{
	return _sigprocmask(how, set, previous);
}
