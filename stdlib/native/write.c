/* This adapter is compiled with the generated declaration, not an independently
 * reconstructed struct. item0=count, item1=normalized error category. */
#include "lyric_native.h"
#include <errno.h>
#include <limits.h>
#include <stdint.h>
#include <unistd.h>

_Static_assert(sizeof(size_t) <= sizeof(uint64_t), "size_t envelope");
_Static_assert(sizeof(ssize_t) <= sizeof(int64_t), "ssize_t envelope");

ly_native_std_2eio__NativeWrite lyric_posix_write(
    int32_t fd, const uint8_t *bytes, uint64_t count)
{
    ly_native_std_2eio__NativeWrite outcome = {0, 0};
    if (fd < INT_MIN || fd > INT_MAX) {
        outcome.item1 = 1;
        return outcome;
    }
    if (count > (uint64_t)SSIZE_MAX || count > (uint64_t)SIZE_MAX) {
        outcome.item1 = 2;
        return outcome;
    }
    /* Supply a valid address for an empty request without promising anything
     * about the compiler's empty-buffer pointer representation. */
    static const uint8_t empty = 0;
    ssize_t written = write((int)fd, count == 0 ? &empty : bytes, (size_t)count);
    int saved_errno = errno;
    if (written >= 0) {
        outcome.item0 = (uint64_t)written;
        return outcome;
    }
    /* errno is interpreted only after failure. No retry: the caller owns policy. */
    switch (saved_errno) {
        case EBADF:
        case EINVAL:
            outcome.item1 = 1;
            break;
        case EINTR:
        case EAGAIN:
#if EWOULDBLOCK != EAGAIN
        case EWOULDBLOCK:
#endif
            outcome.item1 = 3;
            break;
        case EPIPE:
            outcome.item1 = 4;
            break;
        case ENOSPC:
            outcome.item1 = 5;
            break;
        default:
            outcome.item1 = 6;
            break;
    }
    return outcome;
}
