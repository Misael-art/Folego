/* One systemd socket connection, one immutable set of up to 16 job IDs.
 * No paths, PIDs or commands supplied by clients. Never emit process data. */
#define _GNU_SOURCE
#include <arpa/inet.h>
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <unistd.h>

static char ids[16][12];
static uint32_t sessions[16];
static unsigned char n, busy[16];
static int descriptors;
static char buffer[1048577];

static int numeric(const char *s) {
    return *s && s[strspn(s, "0123456789")] == 0;
}

static void check(const char *data, size_t size) {
    for (unsigned i = 0; i < n; ++i)
        if (memmem(data, size, ids[i], sizeof ids[i])) busy[i] = 1;
}

static int link_check(int dir, const char *name) {
    char path[PATH_MAX];
    ssize_t len = readlinkat(dir, name, path, sizeof path);
    if (len < 0) return errno == ENOENT && numeric(name);
    if ((size_t)len == sizeof path) return 0;
    check(path, (size_t)len);
    return 1;
}

static int file_check(int dir, const char *name, size_t bound) {
    int fd = openat(dir, name, O_RDONLY | O_NOFOLLOW | O_CLOEXEC);
    if (fd < 0) return 0;
    size_t used = 0;
    ssize_t len;
    while ((len = read(fd, buffer + used, bound + 1 - used)) > 0)
        used += (size_t)len;
    close(fd);
    int ok = len == 0 && used <= bound;
    if (ok && !strcmp(name, "environ")) {
        /* Only the existing Fôlego marker can affect a verdict. */
        for (size_t i = 0; i < used; ) {
            size_t len = strnlen(buffer + i, used - i);
            if (len == used - i) { ok = 0; break; }
            if (len == 26 && !memcmp(buffer + i, "FOLEGO_RUN_ID=", 14))
                check(buffer + i + 14, 12);
            i += len + 1;
        }
    } else if (ok) check(buffer, used);
    explicit_bzero(buffer, used);
    return ok;
}

static int scan(int dir) {
    char statbuf[4096];
    int statfd = openat(dir, "stat", O_RDONLY | O_NOFOLLOW);
    if (statfd < 0) return 0;
    ssize_t length = read(statfd, statbuf, sizeof statbuf - 1);
    close(statfd);
    if (length <= 0 || length >= (ssize_t)sizeof statbuf - 1) return 0;
    statbuf[length] = 0;
    char *tail = strrchr(statbuf, ')');
    if (!tail || strlen(tail) < 5 || tail[1] != ' ' || tail[3] != ' ') return 0;
    if (tail[2] == 'Z') return 1;
    tail += 4;
    long sid = 0;
    for (int i = 0; i < 3; ++i) {
        char *end;
        sid = strtol(tail, &end, 10);
        if (end == tail || *end != ' ' || sid < 0 || sid > INT_MAX) return 0;
        tail = end + 1;
    }
    for (unsigned i = 0; i < n; ++i)
        if (sessions[i] == (uint32_t)sid) busy[i] = 1;
    if (!link_check(dir, "cwd") || !file_check(dir, "maps", 1048576) ||
        !file_check(dir, "environ", 131072)) return 0;
    int fd = openat(dir, "fd", O_RDONLY | O_DIRECTORY | O_NOFOLLOW);
    if (fd < 0) return 0;
    DIR *fds = fdopendir(fd);
    if (!fds) { close(fd); return 0; }
    int ok = 1;
    struct dirent *entry;
    while (errno = 0, (entry = readdir(fds))) {
        if (!numeric(entry->d_name)) continue;
        if (++descriptors > 16384 || !link_check(fd, entry->d_name)) { ok = 0; break; }
    }
    if (errno) ok = 0;
    closedir(fds);
    return ok;
}

static int inventory(struct ucred peer) {
    DIR *proc = opendir("/proc");
    if (!proc) return 0;
    int seen = 0, count = 0, ok = 1;
    struct dirent *entry;
    while (errno = 0, (entry = readdir(proc))) {
        if (!numeric(entry->d_name)) continue;
        if (++count > 8192) { ok = 0; break; }
        int dir = openat(dirfd(proc), entry->d_name, O_RDONLY | O_DIRECTORY | O_NOFOLLOW);
        if (dir < 0) {
            if (errno == ENOENT) continue;
            ok = 0; break;
        }
        struct stat st;
        if (fstat(dir, &st)) ok = 0;
        else if (st.st_uid == peer.uid) {
            if (atoi(entry->d_name) == peer.pid) seen = 1;
            if (!scan(dir)) {
                struct stat now;
                if (!fstatat(dirfd(proc), entry->d_name, &now, AT_SYMLINK_NOFOLLOW) ||
                    errno != ENOENT) ok = 0;
            }
        }
        close(dir);
        if (!ok) break;
    }
    if (errno) ok = 0;
    closedir(proc);
    return ok && seen;
}

int main(void) {
    struct ucred peer;
    socklen_t size = sizeof peer;
    if (getsockopt(0, SOL_SOCKET, SO_PEERCRED, &peer, &size) ||
        size != sizeof peer || peer.uid == 0 || peer.pid <= 1) return 1;
    if (read(0, &n, 1) != 1 || !n || n > 16) return 1;
    for (unsigned i = 0; i < n; ++i) {
        uint32_t sid;
        if (read(0, &sid, sizeof sid) != sizeof sid) return 1;
        sessions[i] = ntohl(sid);
        if (sessions[i] <= 1 || sessions[i] > INT_MAX) return 1;
        size_t used = 0;
        while (used < sizeof ids[i]) {
            ssize_t got = read(0, ids[i] + used, sizeof ids[i] - used);
            if (got <= 0) return 1;
            used += (size_t)got;
        }
        if (memcmp(ids[i], "run-", 4)) return 1;
        for (unsigned k = 4; k < 12; ++k)
            if (!ids[i][k] || !strchr("abcdefghijklmnopqrstuvwxyz0123456789_", ids[i][k])) return 1;
    }
    if (!inventory(peer)) return 1;
    return write(1, busy, n) == n ? 0 : 1;
}
