/* SPDX-License-Identifier: GPL-3.0-or-later */

#include <math.h>
#include <stdint.h>
#include <string.h>

enum {
	SCE_FP_ZERO = 0,
	SCE_FP_INFINITE = 1,
	SCE_FP_NAN = 2,
	SCE_FP_NORMAL = -1,
	SCE_FP_SUBNORMAL = -2,
};

static int
to_sce(int freebsd)
{
	switch (freebsd) {
	case FP_ZERO:
		return SCE_FP_ZERO;
	case FP_INFINITE:
		return SCE_FP_INFINITE;
	case FP_NAN:
		return SCE_FP_NAN;
	case FP_SUBNORMAL:
		return SCE_FP_SUBNORMAL;
	default:
		return SCE_FP_NORMAL;
	}
}

int
__libc_fpclassifyd(double value)
{
	uint64_t bits;
	memcpy(&bits, &value, sizeof(bits));
	uint64_t exponent = (bits >> 52) & 0x7FF;
	uint64_t mantissa = bits & 0xFFFFFFFFFFFFFULL;
	if (exponent == 0x7FF)
		return mantissa != 0 ? FP_NAN : FP_INFINITE;
	if (exponent == 0)
		return mantissa != 0 ? FP_SUBNORMAL : FP_ZERO;
	return FP_NORMAL;
}

int
__libc_fpclassifyf(float value)
{
	uint32_t bits;
	memcpy(&bits, &value, sizeof(bits));
	uint32_t exponent = (bits >> 23) & 0xFF;
	uint32_t mantissa = bits & 0x7FFFFF;
	if (exponent == 0xFF)
		return mantissa != 0 ? FP_NAN : FP_INFINITE;
	if (exponent == 0)
		return mantissa != 0 ? FP_SUBNORMAL : FP_ZERO;
	return FP_NORMAL;
}

int
__libc_fpclassifyl(long double value)
{
	unsigned char bytes[sizeof(long double)];
	memcpy(bytes, &value, sizeof(bytes));
	uint64_t mantissa;
	memcpy(&mantissa, bytes, sizeof(mantissa));
	unsigned int exponent = (bytes[8] | (bytes[9] << 8)) & 0x7FFF;
	if (exponent == 0x7FFF)
		return (mantissa & 0x7FFFFFFFFFFFFFFFULL) != 0 ? FP_NAN : FP_INFINITE;
	if (exponent == 0)
		return mantissa != 0 ? FP_SUBNORMAL : FP_ZERO;
	return (mantissa & 0x8000000000000000ULL) != 0 ? FP_NORMAL : FP_NAN;
}

int
__fpclassifyd(double value)
{
	return to_sce(__libc_fpclassifyd(value));
}

int
__fpclassifyf(float value)
{
	return to_sce(__libc_fpclassifyf(value));
}

int
__fpclassifyl(long double value)
{
	return to_sce(__libc_fpclassifyl(value));
}
