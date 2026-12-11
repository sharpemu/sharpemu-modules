/* SPDX-License-Identifier: GPL-3.0-or-later */

#include <errno.h>
#include <signal.h>
#include <stddef.h>
#include <ucontext.h>

_Static_assert(offsetof(ucontext_t, uc_mcontext) == 16, "uc_mcontext offset");
_Static_assert(offsetof(mcontext_t, mc_rip) == 160, "mc_rip offset");
_Static_assert(offsetof(mcontext_t, mc_rsp) == 184, "mc_rsp offset");
_Static_assert(offsetof(mcontext_t, mc_fpstate) == 224, "mc_fpstate offset");

__attribute__((noreturn)) void __sharpemu_load_context(const ucontext_t *);

__attribute__((visibility("hidden"))) int
__sharpemu_save_signal_mask(ucontext_t *context)
{
	(void)sigprocmask(SIG_BLOCK, NULL, &context->uc_sigmask);
	return (0);
}

int
setcontext(const ucontext_t *context)
{
	if (context == NULL || context->uc_mcontext.mc_len != sizeof(mcontext_t)) {
		errno = EINVAL;
		return (-1);
	}
	(void)sigprocmask(SIG_SETMASK, &context->uc_sigmask, NULL);
	__sharpemu_load_context(context);
}
