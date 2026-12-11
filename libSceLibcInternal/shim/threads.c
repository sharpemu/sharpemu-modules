/* SPDX-License-Identifier: GPL-3.0-or-later */

#include <pthread.h>
#include <sched.h>
#include <stdatomic.h>

struct _pthread_cleanup_info;

struct cleanup_frame {
	void (*routine)(void *);
	void *argument;
	struct cleanup_frame *previous;
};

static _Thread_local struct cleanup_frame *cleanup_top;

typedef struct {
	volatile long access_lock;
	volatile long lock_owner;
	volatile char *fname;
	volatile int lineno;
} spinlock_t;

void *
_pthread_getspecific(pthread_key_t key)
{
	return pthread_getspecific(key);
}

int
_pthread_setspecific(pthread_key_t key, const void *value)
{
	return pthread_setspecific(key, value);
}

int
_pthread_key_create(pthread_key_t *key, void (*destructor)(void *))
{
	return pthread_key_create(key, destructor);
}

int
_pthread_once(pthread_once_t *once, void (*routine)(void))
{
	return pthread_once(once, routine);
}

pthread_t
_pthread_self(void)
{
	return pthread_self();
}

int
_pthread_mutex_lock(pthread_mutex_t *mutex)
{
	return pthread_mutex_lock(mutex);
}

int
_pthread_mutex_trylock(pthread_mutex_t *mutex)
{
	return pthread_mutex_trylock(mutex);
}

int
_pthread_mutex_unlock(pthread_mutex_t *mutex)
{
	return pthread_mutex_unlock(mutex);
}

int
_pthread_mutex_destroy(pthread_mutex_t *mutex)
{
	return pthread_mutex_destroy(mutex);
}

int
_pthread_rwlock_rdlock(pthread_rwlock_t *lock)
{
	return pthread_rwlock_rdlock(lock);
}

int
_pthread_rwlock_wrlock(pthread_rwlock_t *lock)
{
	return pthread_rwlock_wrlock(lock);
}

int
_pthread_rwlock_unlock(pthread_rwlock_t *lock)
{
	return pthread_rwlock_unlock(lock);
}

void
___pthread_cleanup_push_imp(void (*routine)(void *), void *argument, struct _pthread_cleanup_info *info)
{
	struct cleanup_frame *frame = (struct cleanup_frame *)info;
	frame->routine = routine;
	frame->argument = argument;
	frame->previous = cleanup_top;
	cleanup_top = frame;
}

void
___pthread_cleanup_pop_imp(int execute)
{
	struct cleanup_frame *frame = cleanup_top;
	if (frame == NULL)
		return;
	cleanup_top = frame->previous;
	if (execute && frame->routine != NULL)
		frame->routine(frame->argument);
}

void
_spinlock(spinlock_t *lock)
{
	while (__atomic_exchange_n(&lock->access_lock, 1, __ATOMIC_ACQUIRE) != 0)
		sched_yield();
}

void
_spinunlock(spinlock_t *lock)
{
	__atomic_store_n(&lock->access_lock, 0, __ATOMIC_RELEASE);
}
