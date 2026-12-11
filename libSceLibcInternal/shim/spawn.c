/* SPDX-License-Identifier: GPL-3.0-or-later */

#include <errno.h>
#include <spawn.h>
#include <stdlib.h>
#include <string.h>

struct spawn_action {
	struct spawn_action *next;
	int descriptor;
	int target;
	int flags;
	mode_t mode;
	char *path;
};

struct __posix_spawn_file_actions {
	struct spawn_action *head;
	struct spawn_action **tail;
};

static int
append_action(posix_spawn_file_actions_t *actions, int descriptor, int target, const char *path, int flags, mode_t mode)
{
	if (descriptor < 0 || target < -1)
		return (EBADF);
	struct spawn_action *action = calloc(1, sizeof(*action));
	if (action == NULL)
		return (ENOMEM);
	if (path != NULL && (action->path = strdup(path)) == NULL) {
		free(action);
		return (ENOMEM);
	}
	action->descriptor = descriptor;
	action->target = target;
	action->flags = flags;
	action->mode = mode;
	*(*actions)->tail = action;
	(*actions)->tail = &action->next;
	return (0);
}

int
posix_spawn_file_actions_init(posix_spawn_file_actions_t *actions)
{
	struct __posix_spawn_file_actions *list = calloc(1, sizeof(*list));
	if (list == NULL)
		return (ENOMEM);
	list->tail = &list->head;
	*actions = list;
	return (0);
}

int
posix_spawn_file_actions_destroy(posix_spawn_file_actions_t *actions)
{
	struct spawn_action *action = (*actions)->head;
	while (action != NULL) {
		struct spawn_action *next = action->next;
		free(action->path);
		free(action);
		action = next;
	}
	free(*actions);
	return (0);
}

int
posix_spawn_file_actions_addopen(posix_spawn_file_actions_t *__restrict actions, int descriptor,
    const char *__restrict path, int flags, mode_t mode)
{
	return (append_action(actions, descriptor, -1, path, flags, mode));
}

int
posix_spawn_file_actions_adddup2(posix_spawn_file_actions_t *actions, int descriptor, int target)
{
	if (target < 0)
		return (EBADF);
	return (append_action(actions, descriptor, target, NULL, 0, 0));
}

int
posix_spawn_file_actions_addclose(posix_spawn_file_actions_t *actions, int descriptor)
{
	return (append_action(actions, descriptor, -1, NULL, 0, 0));
}

int
posix_spawn(pid_t *__restrict pid, const char *__restrict path, const posix_spawn_file_actions_t *actions,
    const posix_spawnattr_t *__restrict attributes, char *const argv[__restrict], char *const environment[__restrict])
{
	(void)pid;
	(void)path;
	(void)actions;
	(void)attributes;
	(void)argv;
	(void)environment;
	return (ENOSYS);
}

int
posix_spawnp(pid_t *__restrict pid, const char *__restrict file, const posix_spawn_file_actions_t *actions,
    const posix_spawnattr_t *__restrict attributes, char *const argv[__restrict], char *const environment[__restrict])
{
	return (posix_spawn(pid, file, actions, attributes, argv, environment));
}
