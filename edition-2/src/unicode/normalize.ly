package compiler;
import "common";

// Immutable range lookup. These arrays are borrowed, never copied per query.
func xid_contains(ranges: const ref [XidRange], scalar: u32) -> bool {
    var first = 0u64;
    var limit = len(ranges);
    while first < limit {
        let middle = first + (limit - first) / 2;
        if scalar < ranges[middle].first {
            limit = middle;
        } else if scalar > ranges[middle].last {
            first = middle + 1;
        } else {
            return true;
        }
    }
    return false;
}

func xid_start(scalar: u32) -> bool {
    return xid_contains(ref xid_start_ranges, scalar);
}

func xid_continue(scalar: u32) -> bool {
    return xid_contains(ref xid_continue_ranges, scalar);
}

func combining_class(scalar: u32) -> u32 {
    var first = 0u64;
    var limit = len(combining_entries);
    while first < limit {
        let middle = first + (limit - first) / 2;
        let key = combining_entries[middle].scalar;
        if scalar < key {
            limit = middle;
        } else if scalar > key {
            first = middle + 1;
        } else {
            return combining_entries[middle].value;
        }
    }
    return 0;
}

// Stable insertion retains equal-class order and cannot cross a starter.
func append_ordered(output: ref [u32], scalar: u32) {
    output.push(scalar);
    let order = combining_class(scalar);
    if order == 0 {
        return;
    }
    var position = len(output) - 1;
    while position > 0 {
        let previous = output[position - 1];
        if combining_class(previous) <= order {
            break;
        }
        output[position] = previous;
        position -= 1;
    }
    output[position] = scalar;
}

// Recursively expand canonical mappings; Hangul uses Unicode arithmetic.
func decompose_scalar(output: ref [u32], scalar: u32) {
    if scalar >= 44032u32 && scalar < 55204u32 {
        let syllable = scalar - 44032u32;
        append_ordered(ref output, 4352u32 + syllable / 588u32);
        append_ordered(ref output, 4449u32 + (syllable % 588u32) / 28u32);
        let trailing = syllable % 28u32;
        if trailing != 0 {
            append_ordered(ref output, 4519u32 + trailing);
        }
        return;
    }
    var first = 0u64;
    var limit = len(decomposition_entries);
    while first < limit {
        let middle = first + (limit - first) / 2;
        let key = decomposition_entries[middle].scalar;
        if scalar < key {
            limit = middle;
        } else if scalar > key {
            first = middle + 1;
        } else {
            decompose_scalar(ref output, decomposition_entries[middle].first);
            if decomposition_entries[middle].length == 2 {
                decompose_scalar(ref output, decomposition_entries[middle].second);
            }
            return;
        }
    }
    append_ordered(ref output, scalar);
}

// Zero means no composition (U+0000 is never a composition result).
func compose_pair(first: u32, second: u32) -> u32 {
    if (first >= 4352u32 && first < 4371u32 &&
        second >= 4449u32 && second < 4470u32) {
        return 44032u32 + ((first - 4352u32) * 21u32 + second - 4449u32) * 28u32;
    }
    if (first >= 44032u32 && first < 55204u32 &&
        (first - 44032u32) % 28u32 == 0 && second > 4519u32 && second < 4547u32) {
        return first + second - 4519u32;
    }
    var low = 0u64;
    var limit = len(composition_entries);
    while low < limit {
        let middle = low + (limit - low) / 2;
        let left = composition_entries[middle].first;
        let right = composition_entries[middle].second;
        if first < left || (first == left && second < right) {
            limit = middle;
        } else if first > left || (first == left && second > right) {
            low = middle + 1;
        } else {
            return composition_entries[middle].scalar;
        }
    }
    return 0;
}

func normalize_nfc(input: const ref [u32], decomposed: ref [u32], normalized: ref [u32]) {
    decomposed.truncate(0);
    normalized.truncate(0);
    var index = 0u64;
    while index < len(input) {
        decompose_scalar(ref decomposed, input[index]);
        index += 1;
    }
    if len(decomposed) == 0 {
        return;
    }
    normalized.push(decomposed[0]);
    var starter_position = 0u64;
    var starter = decomposed[0];
    var previous_class = combining_class(starter);
    index = 1;
    while index < len(decomposed) {
        let scalar = decomposed[index];
        let order = combining_class(scalar);
        let composite = compose_pair(starter, scalar);
        // Absorbed marks do not block later composition. Only retained
        // scalars update the preceding combining class.
        if composite != 0 && (previous_class == 0 || previous_class < order) {
            normalized[starter_position] = composite;
            starter = composite;
        } else {
            if order == 0 {
                starter_position = len(normalized);
                starter = scalar;
            }
            normalized.push(scalar);
            previous_class = order;
        }
        index += 1;
    }
}
