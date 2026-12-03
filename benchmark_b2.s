.text
.globl bench_ptr 

.p2align 6
bench_ptr:

.p2align 6
.Lloop:
    .rept 64
        mov (%rsi), %rsi
    .endr

    sub $1, %rdi
    jne .Lloop

    mov %rsi, %rax
    ret

.section .note.GNU-stack,"",@progbits
