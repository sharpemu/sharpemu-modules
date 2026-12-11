/* SPDX-License-Identifier: GPL-3.0-or-later */

#include <errno.h>
#include <signal.h>
#include <time.h>
#include <unistd.h>

sig_t
signal(int number, sig_t handler)
{
	struct sigaction action;
	struct sigaction previous;
	action.sa_handler = handler;
	sigemptyset(&action.sa_mask);
	action.sa_flags = SA_RESTART;
	if (sigaction(number, &action, &previous) < 0)
		return (SIG_ERR);
	return (previous.sa_handler);
}

unsigned int
sleep(unsigned int seconds)
{
	struct timespec request = { (time_t)seconds, 0 };
	struct timespec remaining = { 0, 0 };
	if (nanosleep(&request, &remaining) == -1 && errno == EINTR)
		return ((unsigned int)remaining.tv_sec + (remaining.tv_nsec != 0));
	return (0);
}

int
pause(void)
{
	for (;;) {
		struct timespec request = { 3600, 0 };
		(void)nanosleep(&request, NULL);
	}
}
