// POSIX enumeration adapter. Recursion and public ownership stay in Lyric.
#define _POSIX_C_SOURCE 200809L
#include "lyric_native.h"
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>

struct ly_native_std_2eio__NativeDirectory {
    DIR *stream;
    int32_t error;
    const char *name;
    uint64_t length;
};

static int32_t directory_category(int error) {
    switch (error) {
        case EINVAL: case EBADF: case ENOTDIR: case ENAMETOOLONG: return 1;
        case ENOENT: return 2;
        case EACCES: case EPERM: return 3;
        case ENOMEM: case EMFILE: case ENFILE: return 4;
        default: return 5;
    }
}

ly_native_std_2eio__NativeDirectory *lyric_directory_open(const uint8_t *path, uint64_t length) {
    ly_native_std_2eio__NativeDirectory *state = calloc(1, sizeof(*state));
    if (state == NULL) {
        return NULL;
    }
    if (length >= SIZE_MAX || (length != 0 && memchr(path, 0, (size_t)length) != NULL)) {
        state->error = 1;
        return state;
    }
    char *terminated = malloc((size_t)length + 1);
    if (terminated == NULL) {
        state->error = 4;
        return state;
    }
    if (length != 0) {
        memcpy(terminated, path, (size_t)length);
    }
    terminated[length] = 0;
    state->stream = opendir(terminated);
    int saved_error = errno;
    free(terminated);
    if (state->stream == NULL) {
        state->error = directory_category(saved_error);
    }
    return state;
}

int32_t lyric_directory_error(ly_native_std_2eio__NativeDirectory *state) {
    return state->error;
}

ly_native_std_2eio__NativeDirectoryStep lyric_directory_next(ly_native_std_2eio__NativeDirectory *state) {
    ly_native_std_2eio__NativeDirectoryStep result = {0, 0, 0, 0};
    state->name = NULL;
    state->length = 0;
    if (state->stream == NULL) {
        result.item1 = 1;
        return result;
    }
    for (;;) {
        errno = 0;
        struct dirent *entry = readdir(state->stream);
        if (entry == NULL) {
            int saved_error = errno;
            if (saved_error != 0) {
                result.item1 = directory_category(saved_error);
            }
            return result;
        }
        if (strcmp(entry->d_name, ".") == 0 || strcmp(entry->d_name, "..") == 0) {
            continue;
        }
        // d_type is not portable or sufficient. Do not follow a symlink target.
        struct stat metadata;
        if (fstatat(dirfd(state->stream), entry->d_name, &metadata, AT_SYMLINK_NOFOLLOW) != 0) {
            int saved_error = errno;
            result.item1 = directory_category(saved_error);
            return result;
        }
        state->name = entry->d_name;
        state->length = (uint64_t)strlen(entry->d_name);
        result.item0 = 1;
        result.item2 = state->length;
        if (S_ISDIR(metadata.st_mode)) {
            result.item3 = 1;
        } else if (S_ISLNK(metadata.st_mode)) {
            result.item3 = 2;
        }
        return result;
    }
}

int32_t lyric_directory_copy(ly_native_std_2eio__NativeDirectory *state, uint8_t *bytes, uint64_t length) {
    if (state->name == NULL || length != state->length) {
        return 1;
    }
    if (length != 0) {
        memcpy(bytes, state->name, (size_t)length);
    }
    return 0;
}

int32_t lyric_directory_close(ly_native_std_2eio__NativeDirectory *state) {
    int32_t category = 0;
    if (state->stream != NULL) {
        int result = closedir(state->stream);
        int saved_error = errno;
        if (result != 0) {
            category = directory_category(saved_error);
        }
    }
    free(state);
    return category;
}
