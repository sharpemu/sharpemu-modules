/* SPDX-License-Identifier: GPL-3.0-or-later */

#include <sys/socket.h>
#include <netinet/in.h>
#include <netdb.h>
#include <stddef.h>
#include <string.h>

int sceNetResolverCreate(const char *name, int pool, int flags);
int sceNetResolverStartNtoa(int resolver, const char *hostname, struct in_addr *address, int timeout, int retries, int flags);
int sceNetResolverDestroy(int resolver);

static _Thread_local int host_error;
static _Thread_local struct hostent host_entry;
static _Thread_local char host_name[256];
static _Thread_local struct in_addr host_address;
static _Thread_local char *host_addresses[2];
static _Thread_local char *host_aliases[1];

int *
__h_errno(void)
{
	return (&host_error);
}

struct hostent *
gethostbyname(const char *name)
{
	if (name == NULL || name[0] == '\0') {
		host_error = HOST_NOT_FOUND;
		return (NULL);
	}

	int resolver = sceNetResolverCreate("gethostbyname", 0, 0);
	if (resolver < 0) {
		host_error = NO_RECOVERY;
		return (NULL);
	}

	struct in_addr address;
	int error = sceNetResolverStartNtoa(resolver, name, &address, 0, 0, 0);
	(void)sceNetResolverDestroy(resolver);
	if (error < 0) {
		host_error = HOST_NOT_FOUND;
		return (NULL);
	}

	strlcpy(host_name, name, sizeof(host_name));
	host_address = address;
	host_addresses[0] = (char *)&host_address;
	host_addresses[1] = NULL;
	host_aliases[0] = NULL;
	host_entry.h_name = host_name;
	host_entry.h_aliases = host_aliases;
	host_entry.h_addrtype = AF_INET;
	host_entry.h_length = sizeof(struct in_addr);
	host_entry.h_addr_list = host_addresses;
	host_error = 0;
	return (&host_entry);
}
