/* SPDX-License-Identifier: GPL-3.0-or-later */

	.text

	.globl	getcontext
	.type	getcontext,@function
getcontext:
	movq	%rbx, 80(%rdi)
	movq	%rbp, 88(%rdi)
	movq	%r12, 112(%rdi)
	movq	%r13, 120(%rdi)
	movq	%r14, 128(%rdi)
	movq	%r15, 136(%rdi)
	movq	$0, 72(%rdi)
	movq	(%rsp), %rax
	movq	%rax, 176(%rdi)
	leaq	8(%rsp), %rax
	movq	%rax, 200(%rdi)
	movq	$800, 216(%rdi)
	movq	$0x10002, 224(%rdi)
	movq	$0x20001, 232(%rdi)
	fxsave	240(%rdi)
	jmp	__sharpemu_save_signal_mask
	.size	getcontext, .-getcontext

	.globl	swapcontext
	.type	swapcontext,@function
swapcontext:
	movq	%rbx, 80(%rdi)
	movq	%rbp, 88(%rdi)
	movq	%r12, 112(%rdi)
	movq	%r13, 120(%rdi)
	movq	%r14, 128(%rdi)
	movq	%r15, 136(%rdi)
	movq	$0, 72(%rdi)
	movq	(%rsp), %rax
	movq	%rax, 176(%rdi)
	leaq	8(%rsp), %rax
	movq	%rax, 200(%rdi)
	movq	$800, 216(%rdi)
	movq	$0x10002, 224(%rdi)
	movq	$0x20001, 232(%rdi)
	fxsave	240(%rdi)
	pushq	%rsi
	call	__sharpemu_save_signal_mask
	popq	%rdi
	jmp	setcontext
	.size	swapcontext, .-swapcontext

	.globl	__sharpemu_load_context
	.hidden	__sharpemu_load_context
	.type	__sharpemu_load_context,@function
__sharpemu_load_context:
	movq	%rdi, %r11
	fxrstor	240(%r11)
	movq	32(%r11), %rsi
	movq	40(%r11), %rdx
	movq	48(%r11), %rcx
	movq	56(%r11), %r8
	movq	64(%r11), %r9
	movq	72(%r11), %rax
	movq	80(%r11), %rbx
	movq	88(%r11), %rbp
	movq	96(%r11), %r10
	movq	112(%r11), %r12
	movq	120(%r11), %r13
	movq	128(%r11), %r14
	movq	136(%r11), %r15
	movq	200(%r11), %rsp
	pushq	176(%r11)
	movq	24(%r11), %rdi
	movq	104(%r11), %r11
	ret
	.size	__sharpemu_load_context, .-__sharpemu_load_context

	.section .note.GNU-stack,"",@progbits
