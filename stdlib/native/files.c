#include "lyric_native.h"
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

/* Capture errno at the call site; cleanup may change it. These categories are
   deliberately small, not a claim to preserve every platform-specific error. */
static int32_t file_error_category(int error)
{
    if (error == EBADF || error == EINVAL) { return 1; }
    if (error == EOVERFLOW) { return 2; }
    if (error == EINTR || error == EAGAIN || error == EWOULDBLOCK) { return 3; }
    if (error == ENOENT || error == ENOTDIR) { return 4; }
    if (error == EACCES || error == EPERM) { return 5; }
    if (error == ENOMEM || error == EMFILE || error == ENFILE || error == ENOSPC) { return 6; }
    if (error == EPIPE) { return 9; }
    if (error == EEXIST) { return 8; }
    return 7;
}

ly_native_std_2eio__NativeOpen lyric_file_open(const uint8_t *path, uint64_t count, int32_t mode)
{
    ly_native_std_2eio__NativeOpen result = { -1, 0 };
    if (mode != 0 && mode != 1) {
        result.item1 = 1;
        return result;
    }
    if (count >= SIZE_MAX) {
        result.item1 = 2;
        return result;
    }
    if (count != 0 && memchr(path, 0, (size_t)count) != NULL) {
        result.item1 = 1;
        return result;
    }
    char *terminated = malloc((size_t)count + 1);
    if (terminated == NULL) {
        result.item1 = 6;
        return result;
    }
    if (count != 0) { memcpy(terminated, path, (size_t)count); }
    terminated[count] = '\0';
    /* O_EXCL makes existence checking and creation one native operation.
       Permissions are owner-only, further restricted by the caller's umask. */
    int descriptor;
    if (mode == 0) {
        descriptor = open(terminated, O_RDONLY);
    } else {
        descriptor = open(terminated, O_WRONLY | O_CREAT | O_EXCL, 0600);
    }
    int error = descriptor < 0 ? errno : 0;
    free(terminated);
    if (descriptor < 0) {
        result.item1 = file_error_category(error);
        return result;
    }
    /* The public descriptor representation is fixed-width, not assumed C int. */
    if ((uintmax_t)descriptor > INT32_MAX) {
        (void)close(descriptor);
        result.item1 = 2;
        return result;
    }
    result.item0 = (int32_t)descriptor;
    return result;
}

ly_native_std_2eio__NativeRead lyric_file_read(int32_t descriptor, uint8_t *bytes, uint64_t count)
{
    ly_native_std_2eio__NativeRead result = { 0, 0 };
    if (descriptor < 0 || (uintmax_t)descriptor > INT_MAX) {
        result.item1 = 1;
        return result;
    }
    if (count > SIZE_MAX || count > (uintmax_t)SSIZE_MAX) {
        result.item1 = 2;
        return result;
    }
    ssize_t actual = read((int)descriptor, bytes, (size_t)count);
    int error = actual < 0 ? errno : 0;
    if (actual < 0) {
        result.item1 = file_error_category(error);
        return result;
    }
    result.item0 = (uint64_t)actual;
    return result;
}

ly_native_std_2eio__NativeWrite lyric_file_write(
    int32_t descriptor, const uint8_t *bytes, uint64_t count, uint64_t offset)
{
    ly_native_std_2eio__NativeWrite result = { 0, 0 };
    if (descriptor < 0 || (uintmax_t)descriptor > INT_MAX) {
        result.item1 = 1;
        return result;
    }
    if (count > SIZE_MAX || count > (uintmax_t)SSIZE_MAX) {
        result.item1 = 2;
        return result;
    }
    if (offset > count) {
        result.item1 = 2;
        return result;
    }
    uint64_t remaining = count - offset;
    /* Validate before pointer arithmetic, including the empty-array case.
       The caller lends the complete live buffer for this synchronous attempt. */
    static const uint8_t empty = 0;
    const uint8_t *start = remaining == 0 ? &empty : bytes + (size_t)offset;
    ssize_t actual = write((int)descriptor, start, (size_t)remaining);
    int error = actual < 0 ? errno : 0;
    if (actual < 0) {
        result.item1 = file_error_category(error);
        return result;
    }
    result.item0 = (uint64_t)actual;
    return result;
}

int32_t lyric_file_close(int32_t descriptor)
{
    if (descriptor < 0 || (uintmax_t)descriptor > INT_MAX) { return 1; }
    int outcome = close((int)descriptor);
    int error = outcome < 0 ? errno : 0;
    /* Never retry EINTR: the descriptor may already have been reused. */
    return outcome < 0 ? file_error_category(error) : 0;
}
