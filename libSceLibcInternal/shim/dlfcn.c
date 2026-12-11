/* SPDX-License-Identifier: GPL-3.0-or-later */

#include <dlfcn.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>

int sceKernelLoadStartModule(const char *path, size_t argc, const void *argv, unsigned int flags, void *option, int *result);
int sceKernelDlsym(int handle, const char *symbol, void **address);
int sceKernelStopUnloadModule(int handle, size_t argc, const void *argv, unsigned int flags, void *option, int *result);

static _Thread_local char dl_message[512];
static _Thread_local int dl_pending;

static void *
encode_handle(int handle)
{
	return ((void *)(intptr_t)(handle + 1));
}

static int
decode_handle(void *handle)
{
	if (handle == RTLD_DEFAULT || handle == RTLD_NEXT || handle == RTLD_SELF)
		return (0);
	return ((int)((intptr_t)handle - 1));
}

void *
dlopen(const char *path, int mode)
{
	(void)mode;
	if (path == NULL)
		return (encode_handle(0));
	int handle = sceKernelLoadStartModule(path, 0, NULL, 0, NULL, NULL);
	if (handle < 0) {
		snprintf(dl_message, sizeof(dl_message), "%s: the module could not be loaded (0x%08x)", path, (unsigned int)handle);
		dl_pending = 1;
		return (NULL);
	}
	return (encode_handle(handle));
}

void *
dlsym(void *__restrict handle, const char *__restrict name)
{
	void *address = NULL;
	if (name == NULL || sceKernelDlsym(decode_handle(handle), name, &address) != 0 || address == NULL) {
		snprintf(dl_message, sizeof(dl_message), "%s: symbol not found", name != NULL ? name : "(null)");
		dl_pending = 1;
		return (NULL);
	}
	return (address);
}

int
dlclose(void *handle)
{
	int module = decode_handle(handle);
	if (module <= 0)
		return (0);
	int error = sceKernelStopUnloadModule(module, 0, NULL, 0, NULL, NULL);
	if (error < 0) {
		snprintf(dl_message, sizeof(dl_message), "the module could not be unloaded (0x%08x)", (unsigned int)error);
		dl_pending = 1;
		return (-1);
	}
	return (0);
}

char *
dlerror(void)
{
	if (!dl_pending)
		return (NULL);
	dl_pending = 0;
	return (dl_message);
}
