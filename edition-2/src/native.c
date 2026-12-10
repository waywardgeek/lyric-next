/* OS boundary only. Source decoding and all output formatting belong to Lyric.
 * Compile generated C with -Dmain=lyric_entry, not this translation unit. */
#include <errno.h>
#include <stdint.h>
#include <string.h>
#include <unistd.h>

static int argument_count;
static char **arguments;
static int requested_status;
extern int lyric_entry(void);

uint64_t host_arg_count(void)
{
    return (uint64_t)argument_count;
}

uint64_t host_arg_size(uint64_t index)
{
    if (index >= (uint64_t)argument_count)
    {
        return 0;
    }
    return (uint64_t)strlen(arguments[index]);
}

int32_t host_arg_copy(uint64_t index, uint8_t *target, uint64_t length)
{
    if (index >= (uint64_t)argument_count || length != strlen(arguments[index]))
    {
        return -1;
    }
    if (length != 0)
    {
        memcpy(target, arguments[index], (size_t)length);
    }
    return 0;
}

int32_t host_write(uint32_t channel, const uint8_t *bytes, uint64_t length)
{
    if (channel != 1 && channel != 2)
    {
        return -1;
    }
    uint64_t offset = 0;
    while (offset < length)
    {
        uint64_t remaining = length - offset;
        size_t count = remaining > 1048576 ? 1048576 : (size_t)remaining;
        ssize_t written = write((int)channel, bytes + offset, count);
        if (written < 0 && errno == EINTR)
        {
            continue;
        }
        if (written <= 0)
        {
            return -1;
        }
        offset += (uint64_t)written;
    }
    return 0;
}

int32_t host_status(int32_t status)
{
    requested_status = status;
    return 0;
}

int main(int argc, char **argv)
{
    argument_count = argc;
    arguments = argv;
    int runtime_status = lyric_entry();
    if (runtime_status != 0)
    {
        return runtime_status;
    }
    return requested_status;
}
