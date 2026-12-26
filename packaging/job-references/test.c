/* Compile only for QA. The production binary has no configurable proc root. */
#define main probe_main
#include "check.c"
#undef main
#include <assert.h>

int main(void) {
    n = 2;
    memcpy(ids[0], "run-abcdefgh", 12);
    memcpy(ids[1], "run-12345678", 12);
    int dir = open(".", O_DIRECTORY | O_RDONLY);
    assert(dir >= 0);
    assert(!scan(dir));
    assert(!mkdir("fd", 0700));
    assert(!symlink("/tmp/run-abcdefgh/general", "cwd"));
    int fd = open("stat", O_CREAT | O_WRONLY, 0600);
    const char fields[] = "123 (worker ) name) S 100 101 102 0";
    assert(write(fd, fields, sizeof fields) == sizeof fields);
    close(fd);
    fd = open("maps", O_CREAT | O_WRONLY, 0600);
    close(fd);
    fd = open("environ", O_CREAT | O_WRONLY, 0600);
    const char other[] = "OTHER=run-12345678";
    assert(write(fd, other, sizeof other) == sizeof other);
    assert(scan(dir) && busy[0] && !busy[1]);
    const char marker[] = "FOLEGO_RUN_ID=run-12345678";
    assert(write(fd, marker, sizeof marker) == sizeof marker);
    close(fd);
    assert(scan(dir) && busy[1]);
    assert(!unlink("environ"));
    fd = open("environ", O_CREAT | O_WRONLY, 0600);
    close(fd);
    busy[1] = 0;
    sessions[1] = 102;
    assert(scan(dir) && busy[1]);
    sessions[1] = 0;
    busy[1] = 0;
    assert(!symlink("/tmp/run-12345678/run.json", "fd/4"));
    assert(scan(dir) && busy[1]);
    assert(!unlink("maps"));
    assert(!scan(dir));
    close(dir);
    return 0;
}
