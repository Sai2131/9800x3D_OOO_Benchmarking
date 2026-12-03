.text
.globl bench_loop

.p2align 6
bench_loop:
    xor %eax, %eax
    xor %ecx, %ecx
    xor %edx, %edx
    xor %esi, %esi
    xor %r8d, %r8d
    xor %r9d, %r9d
    xor %r10d, %r10d
    xor %r11d, %r11d

.p2align 6
.Lloop:
    .rept 64
        add $1, %rax
        add $1, %rcx
        add $1, %rdx
        add $1, %rsi
        add $1, %r8
        add $1, %r9
        add $1, %r10
        add $1, %r11
    .endr

    sub $1, %rdi
    jne .Lloop

    ret

.section .note.GNU-stack,"",@progbits
