/* SPDX-License-Identifier: GPL-3.0-or-later */

#include <errno.h>
#include <stddef.h>
#include <stdint.h>

typedef void *mspace;

mspace create_mspace(size_t capacity, int locked);
mspace create_mspace_with_base(void *base, size_t capacity, int locked);
size_t destroy_mspace(mspace msp);
void *mspace_malloc(mspace msp, size_t bytes);
void mspace_free(mspace msp, void *mem);
void *mspace_calloc(mspace msp, size_t count, size_t size);
void *mspace_realloc(mspace msp, void *mem, size_t size);
void *mspace_memalign(mspace msp, size_t alignment, size_t bytes);
size_t mspace_usable_size(const void *mem);
size_t mspace_set_footprint_limit(mspace msp, size_t bytes);

void *
sceLibcMspaceCreate(const char *name, void *base, size_t capacity, unsigned int flags)
{
	(void)name;
	(void)flags;
	mspace msp = base != NULL ? create_mspace_with_base(base, capacity, 1) : create_mspace(capacity, 1);
	if (msp != NULL)
		mspace_set_footprint_limit(msp, capacity);
	return (msp);
}

int
sceLibcMspaceDestroy(void *msp)
{
	if (msp == NULL)
		return (EINVAL);
	destroy_mspace(msp);
	return (0);
}

void *
sceLibcMspaceMalloc(void *msp, size_t size)
{
	return (msp == NULL ? NULL : mspace_malloc(msp, size));
}

int
sceLibcMspaceFree(void *msp, void *pointer)
{
	if (msp == NULL)
		return (EINVAL);
	mspace_free(msp, pointer);
	return (0);
}

void *
sceLibcMspaceCalloc(void *msp, size_t count, size_t size)
{
	return (msp == NULL ? NULL : mspace_calloc(msp, count, size));
}

void *
sceLibcMspaceRealloc(void *msp, void *pointer, size_t size)
{
	return (msp == NULL ? NULL : mspace_realloc(msp, pointer, size));
}

void *
sceLibcMspaceMemalign(void *msp, size_t alignment, size_t size)
{
	return (msp == NULL ? NULL : mspace_memalign(msp, alignment, size));
}

int
sceLibcMspacePosixMemalign(void *msp, void **pointer, size_t alignment, size_t size)
{
	if (msp == NULL || pointer == NULL || alignment < sizeof(void *) || (alignment & (alignment - 1)) != 0)
		return (EINVAL);
	void *memory = mspace_memalign(msp, alignment, size);
	if (memory == NULL)
		return (ENOMEM);
	*pointer = memory;
	return (0);
}

size_t
sceLibcMspaceMallocUsableSize(void *pointer)
{
	return (pointer == NULL ? 0 : mspace_usable_size(pointer));
}
