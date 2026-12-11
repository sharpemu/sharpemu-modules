/* SPDX-License-Identifier: GPL-3.0-or-later */

#include <errno.h>
#include <pthread.h>
#include <time.h>

int
pthread_mutex_timedlock(pthread_mutex_t *__restrict mutex, const struct timespec *__restrict deadline)
{
	for (;;) {
		int error = pthread_mutex_trylock(mutex);
		if (error != EBUSY)
			return (error);
		if (deadline == NULL || deadline->tv_nsec < 0 || deadline->tv_nsec >= 1000000000)
			return (EINVAL);
		struct timespec now;
		if (clock_gettime(CLOCK_REALTIME, &now) != 0)
			return (errno);
		if (now.tv_sec > deadline->tv_sec || (now.tv_sec == deadline->tv_sec && now.tv_nsec >= deadline->tv_nsec))
			return (ETIMEDOUT);
		struct timespec interval = { 0, 1000000 };
		(void)nanosleep(&interval, NULL);
	}
}
