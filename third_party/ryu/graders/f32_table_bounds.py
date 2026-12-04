#!/usr/bin/env python3
"""Exact-integer check of binary32's potentially out-of-range extra power lookup.

This checks the algorithm's domain, not a candidate implementation. The candidate
interval/conversion grader must separately exercise its actual branch decisions.
"""


def main():
    boundary_fields = []
    for exponent_field in range(255):
        effective_exponent = max(1, exponent_field)
        binary_exponent = effective_exponent - 127 - 23 - 2
        if binary_exponent >= 0:
            continue
        decimal_exponent = len(str(5 ** (-binary_exponent))) - 1
        index = -binary_exponent - decimal_exponent
        assert 0 <= index < 47
        if decimal_exponent == 0 or index + 1 < 47:
            continue

        boundary_fields.append(exponent_field)
        power = 5 ** index
        bit_count = power.bit_length()
        if bit_count <= 61:
            factor = power << (61 - bit_count)
        else:
            factor = power >> (bit_count - 61)
        shift = decimal_exponent - (bit_count - 61)

        # vp=4*m+2, vm=4*m-1-mmShift. For exponent fields 0/1,
        # mmShift is always one; elsewhere its minimum is zero.
        minimum_width = 4 if exponent_field <= 1 else 3
        minimum_gap = (minimum_width * factor) >> shift

        # floor(a*x)-floor(b*x) >= floor((a-b)*x). A gap >=11
        # makes floor((vp-1)/10) > floor(vm/10), disabling the
        # optional index+1 lookup for every significand in this field.
        assert minimum_gap >= 11
        print(f"field {exponent_field}: endpoint gap >= {minimum_gap}")

    assert boundary_fields == [0, 1, 2]
    print("PASS: extra power-table index 47 is unreachable")


if __name__ == "__main__":
    main()
