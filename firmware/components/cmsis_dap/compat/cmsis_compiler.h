/*
 * Minimal cmsis_compiler.h replacement for building the ARM CMSIS-DAP
 * firmware sources with the Xtensa GCC toolchain (ESP32-S3).
 * SPDX-License-Identifier: Apache-2.0
 */
#pragma once

#ifndef __ASM
#define __ASM                   __asm
#endif
#ifndef __INLINE
#define __INLINE                inline
#endif
#ifndef __STATIC_INLINE
#define __STATIC_INLINE         static inline
#endif
#ifndef __STATIC_FORCEINLINE
#define __STATIC_FORCEINLINE    __attribute__((always_inline)) static inline
#endif
#ifndef __WEAK
#define __WEAK                  __attribute__((weak))
#endif
#ifndef __PACKED
#define __PACKED                __attribute__((packed, aligned(1)))
#endif
#ifndef __NOP
#define __NOP()                 __asm volatile ("nop")
#endif
